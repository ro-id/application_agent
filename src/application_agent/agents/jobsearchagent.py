from langgraph.graph import START, StateGraph
from langgraph.prebuilt import tools_condition
from langgraph.prebuilt import ToolNode
from langgraph.graph import MessagesState
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient

import os
import getpass
import toml
import asyncio
import pandas as pd
import json

from typing import (
    Annotated,
    Any,
    Callable,
    Literal,
    Union,
    cast,
)

from langchain_core.messages import (
    AnyMessage,
    BaseMessage,
    BaseMessageChunk,
    MessageLikeRepresentation,
    RemoveMessage,
    convert_to_messages,
    message_chunk_to_message,
    ToolMessage
)
from typing_extensions import TypedDict
from pydantic import BaseModel, Field

from application_agent.utils.readme_writer import replace_all_mermaids_in_readme
from application_agent.agents.prompts import JobSearchAgentPrompts as prompts
from application_agent.agents.utils import json_response_parser, token_usage_parser

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, True, 'debug')



class JobSearchAgentState(TypedDict):
    """
    State for the JobSearchAgent workflow.
    """
    input_message: str
    is_valid: bool
    reason: str | None
    messages: list[AnyMessage]
    search_results: pd.DataFrame | None
    response_metadata: list = []



with open('config.toml', 'r') as f:
    config = toml.load(f)
if config['llm_job_search']['provider'] == "openai":
            llm = ChatOpenAI(
                openai_api_key=os.getenv('OPENAI_API_KEY'), model=config['llm_job_search']['model'],
                temperature=config['llm_job_search']['temperature'],
                max_tokens=config['llm_job_search']['max_tokens']
                )
else:
    log_this("LLM provider not supported. Please use 'openai'.", 'critical')
if "APPLICATION_AGENT_DOCKERIZED" in os.environ and os.environ["APPLICATION_AGENT_DOCKERIZED"] == "1":
    log_this("Running in dockerized mode.", 'info')
    from application_agent.afa_tool.afa_server import job_search_agentur_fuer_arbeit
    tools = [job_search_agentur_fuer_arbeit]
else:
    mpc_tools = {
        "job_search": {
            "command": "docker",
            "args": [
                "run",
                "-i",
                "--rm",
                "ro6in/afa-mcp"
            ],

            "transport": "stdio"
        }
    #     "job_search": {
    #             "url": "http://127.0.0.1:8200/mcp",
    #             "transport": "streamable_http"
    #         },
    }
    client = MultiServerMCPClient(mpc_tools)
    # tools = await client.get_tools()
    tools = asyncio.run(client.get_tools())
llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)

# Node check for violation of the assistants purpose
def input_validation(state: JobSearchAgentState):
    """
    Validate the input message for the job search agent.
    Args:
        state (JobSearchAgentState): The current state.
    Returns:
        JobSearchAgentState: Updated state with validation result.
    """
    prompt = prompts.job_search_input_prompt_validation.format_messages(input_message=state["input_message"])
    response = llm.invoke(prompt)
    if not "response_metadata" in state:
        state["response_metadata"] = []
    state["response_metadata"].append(response.response_metadata)
    json_dict = json_response_parser(response, {"is_valid": False, "reason": ""})
    if "is_valid" not in json_dict:
        json_dict["is_valid"] = False
        log_this(f"Key 'is_valid' not found in JSON response: {json_dict}", 'error')
        state["reason"] = json_dict.get("reason", "No reason provided.")
        state["is_valid"] = False
    else:
        if json_dict["is_valid"]:
            state["messages"] = [HumanMessage(content=state["input_message"])]
            state["is_valid"] = True
            state["reason"] = None
    
        else:
            log_this(f"Input message is not valid: {json_dict}", 'error')
            state["reason"] = json_dict.get("reason", "No reason provided.")
            state["is_valid"] = False
    return state

# conditional edge function
def valid_message_condition(state: JobSearchAgentState) -> Literal["Job search assistant", "__end__"]:
    """
    Determine the next node based on input validation.
    Args:
        state (JobSearchAgentState): The current state.
    Returns:
        Literal: Next node name.
    """
    if state["is_valid"]:
        return "Job search assistant"
    else:
        log_this(f"Input message is not valid: {state['reason']}. Ending the process.", 'warning')
        return "__end__"
    
# Node
async def assistant(state: JobSearchAgentState):
    """
    Run the assistant node with tools for job search.
    Args:
        state (JobSearchAgentState): The current state.
    Returns:
        dict: Updated messages in state.
    """
    messages_respond = await llm_with_tools.ainvoke([prompts.job_search_prompt] + state["messages"])
    log_this(f"Assistant response: {messages_respond}", 'debug')
    state["response_metadata"].append(messages_respond.response_metadata)
    return {"messages": [messages_respond]}

# Node
def process_results(state: JobSearchAgentState):
    """
    Process the results from the job search tool or assistant.
    Args:
        state (JobSearchAgentState): The current state.
    Returns:
        JobSearchAgentState: Updated state with search results.
    """
    log_this(f"Processing job search results. {state}", 'info')
    last_message = state["messages"][-1]
    if isinstance(last_message, ToolMessage) and last_message.name == "arbeitsagentur_job_search":
        try:
            results = last_message.content
            data_dict = json.loads(results)
            df = pd.json_normalize(data_dict)
            df.to_csv('temp.csv', sep='\t')
            state["search_results"] = df
            log_this(f"Job search results processed: {df.shape[0]} entries found.", 'info')
        except Exception as e:
            log_this(f"Error processing job search results: {e}", 'error')
            state["search_results"] = None
    else:
        log_this(f"Last message not a tool message. Last message: {last_message}", 'warning')
        try:
            results = last_message.content
            data_dict = json.loads(results)
            df = pd.json_normalize(data_dict)
            df.to_csv('temp.csv', sep='\t')
            state["search_results"] = df
            log_this(f"Job search results processed: {df.shape[0]} entries found.", 'info')
        except Exception as e:
            log_this(f"Error processing job search results: {e}", 'error')
            state["search_results"] = None
    return state


class JobSearchAgent:
    """
    Agent for performing job search using LLM and external tools.
    """
    def __init__(self):
        """
        Initialize the JobSearchAgent and build the workflow graph.
        """
        builder = StateGraph(JobSearchAgentState)
        builder.add_node("input validation", input_validation)
        builder.add_node("Job search assistant", assistant)
        builder.add_node("tools", ToolNode(tools))
        builder.add_node("process results", process_results)
        builder.add_edge(START, "input validation")
        builder.add_conditional_edges(
            "input validation",
            valid_message_condition,
        )
        builder.add_conditional_edges(
            "Job search assistant",
            tools_condition,
        )
        builder.add_edge("tools", "process results")
        self.react_graph = builder.compile()
        mermaid = self.react_graph.get_graph().draw_mermaid()
        with open('docu/job_search_agent_graph.mmd', 'w') as f:
            f.write(mermaid)
        replace_all_mermaids_in_readme()

    def __call__(self, message):
        """
        Run the JobSearchAgent workflow with the provided message.
        Args:
            message (str): The job search input message.
        Returns:
            dict: Final state including results and token usage.
        """
        last_state = asyncio.run(self.react_graph.ainvoke({"input_message": message}))
        if "response_metadata" in last_state:
            response_metadata = last_state["response_metadata"]
            token_usage = token_usage_parser(response_metadata)
            last_state['token_df'] = token_usage
        log_this(f"Agents last state: {last_state}", 'debug')
        return last_state