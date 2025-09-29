from pyexpat.errors import messages
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from langchain_openai import ChatOpenAI

from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Union, Dict, Callable, Any

import bs4
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
import json
import uuid
import chromadb

from datetime import datetime


import toml
with open('config.toml', 'r') as f:
    config = toml.load(f)

import os 
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

from application_agent.agents.prompts import LetterAgentPrompts as prompts
from application_agent.agents.utils import json_response_parser, token_usage_parser
from application_agent.cv_data_handler.cv_data_handler import CvData
from application_agent.tex_generator.my_doc import MyDocument
from application_agent.utils.readme_writer import replace_all_mermaids_in_readme

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__,True, 'debug')


if config['llm_letter_writing']['provider'] == "openai":
            llm = ChatOpenAI(
                openai_api_key=os.getenv('OPENAI_API_KEY'), model=config['llm_letter_writing']['model'],
                temperature=config['llm_letter_writing']['temperature'],
                max_tokens=config['llm_letter_writing']['max_tokens']
                )
else:
    log_this("LLM provider not supported. Please use 'openai'.", 'critical')




class LetterAgentState(BaseModel):
    """
    State of the letter agent graph.
    Attributes:
        title (str): The title of the letter.
        ad_summary (dict): The summary of the letter.
        language (str): The language of the letter.
        letter_recipient (dict): The recipient of the letter.
        cv_data (dict): The CV data of the user.
        advanced_paragraphs (bool): Flag to indicate if advanced paragraphs should be generated.
        query_cv_data (list): The queried CV data for the cover letter.
        query_results (dict): The results of the CV data queries.
        letter_paragraphs (list): The paragraphs of the letter to be written.
        letter_extensions (dict): The extensions for the cover letter.
        messages (list): The chat history.
        user_preferences (str): User preferences for the cover letter.
        end_feedback (bool): Flag to indicate if feedback loop should end.
        response_metadata (list): Metadata about the responses.
    """
    title: str = Field(default="", description="The title of the letter")
    ad_summary: Dict[str, str] = Field(default={"tasks": None, "requirements_qualifications": None}, description="The summary of the letter")
    language: str = Field(default="", description="The language of the letter")
    letter_recipient: Dict[str, Union[str, List[str]]] = Field(default={"company_name": None, "contact_person_name": None, "address": []}, description="The recipient of the letter")
    cv_data: Dict = Field(default=None, description="The CV data of the user")
    advanced_paragraphs: bool = Field(default=True, description="Flag to indicate if advanced paragraphs should be generated")
    query_cv_data: Optional[List[str]] = Field(default=None, description="The queried CV data for the cover letter")
    query_results: Optional[Dict[str, Any]] = Field(default=None, description="The results of the CV data queries")
    letter_paragraphs: Optional[List[str]] = Field(default=None, description="The paragraphs of the letter to be written")
    letter_extensions: Optional[Dict[str, str]] = Field(default={}, description="The extensions for the cover letter, including `subject_line`, `opening_phrase`, and `closing_phrase`" )
    messages: Optional[List[Union[HumanMessage, AIMessage, SystemMessage]]] = Field(default=[AIMessage(content="Here is the generated cover letter. Please provide your feedback.")], description="The chat history")
    user_preferences: Optional[str] = Field(default=None, description="User preferences for the cover letter")
    end_feedback: bool = Field(default=False, description="Flag to indicate if feedback loop should end")
    response_metadata: List[dict] = Field(default_factory=list, description="Metadata about the responses")

def condition_normal_advanced_paragraphs(state: LetterAgentState) -> Literal["write_cover_letter_paragraphs", "query_cv_data"]:
    """
    Conditionally add an edge to the advanced paragraph generation workflow.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        Literal: The next state to transition to.
    """
    if state.advanced_paragraphs:
        return "query_cv_data"
    return "write_cover_letter_paragraphs"

# ------------------------------------------------------------
# Node – Query CV data
# ------------------------------------------------------------
def query_cv_data(state: LetterAgentState):
    """
    Query the CV data to get relevant information for the cover letter.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Updated state with queried CV data and results.
    """

    prompt = prompts.cv_query_prompt.format_messages(
         tasks = state.ad_summary["tasks"],
         requirements_qualifications = state.ad_summary["requirements_qualifications"]
    )
    response = llm.invoke(prompt)
    state.response_metadata.append(response.response_metadata)
    json_response = json_response_parser(response, expected_dict={"queries": None})

    log_this(f"CV query response: {json_response}", 'debug')
    if "queries" in json_response and json_response["queries"] is not None:
        queries = json_response["queries"]
        chroma_client = chromadb.PersistentClient(path="personal_data/agent_user/chromadb")
        collection = chroma_client.get_collection(name="cv_data")
        results = {}
        for query in queries:
            result = collection.query(query_texts=[query], n_results=2)
            for i, distance in enumerate(result['distances'][0]):
                if distance < 1.5:  # Adjust the threshold as needed
                    if query not in results:
                        results[query] = []
                    results[query].append(result['documents'][0][i])
                    log_this(f"CV query results for '{query}': {results[query]}", 'debug')
            # Process the results as needed
        for query in queries:
            if query not in results:
                results[query] = "No relevant information found in CV."
        log_this(f"CV query results: {results}", 'debug')
    else:
        log_this("No queries could be generated for the CV data.", 'critical')
        queries = []
        results = {}
        
    return {"query_cv_data": queries, "query_results": results, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – write cover letter paragraphs with retrieved CV data
# ------------------------------------------------------------
def write_cover_letter_paragraphs_with_cv(state: LetterAgentState):
    """
    Write the cover letter paragraphs based on the job ad and the queried CV data.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Updated state with written cover letter paragraphs.
    """
    cv_data = CvData()
    cv_data.load_from_dict(state.cv_data)
    edu_list, exp_list = cv_data.return_chrono_seperate_lists()
    prompt = prompts.letter_write_with_retrieved_cv_data_prompt.format_messages(
        title = state.title,
        language_code = state.language,
        query_results = state.query_results,
        edu_list = edu_list,
        current_date = datetime.today().strftime('Day:%d Month:%m Year:%Y')
    )

    if state.user_preferences is not None:
        prompt += [HumanMessage(content=f"The user has the following preferences for the cover letter: {state.user_preferences}. Please consider these preferences when writing the letter.")]

    if state.letter_paragraphs is not None:
        prompt.extend(prompts.provide_previous_letter_promt.format_messages(
            previous_letter=state.letter_paragraphs
        ))
        prompt += state.messages

    response = llm.invoke(prompt)
    state.response_metadata.append(response.response_metadata)
    json_response = json_response_parser(response, expected_dict={"paragraphs": None})

    if "paragraphs" in json_response and json_response["paragraphs"] is not None:
        letter_paragraphs = json_response["paragraphs"]
    else:
        log_this("No paragraphs could be generated for the cover letter.", 'critical')
        letter_paragraphs = []

    return {"letter_paragraphs": letter_paragraphs, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – write cover letter paragraphs
# ------------------------------------------------------------
def write_cover_letter_paragraphs(state: LetterAgentState):
    """
    Write the cover letter paragraphs based on the job ad and the CV.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Paragraphs and job ad language code.
    """

    cv_data = CvData()
    cv_data.load_from_dict(state.cv_data)
    edu_list, exp_list = cv_data.return_chrono_seperate_lists()

    prompt = prompts.write_letter_paragrahps_prompt.format_messages(
        title = state.title,
        language_code = state.language,
        # job_ad = state.job_ad.job_ad_page_content,
        tasks = state.ad_summary["tasks"],
        requirements_qualifications = state.ad_summary["requirements_qualifications"],
        exp = exp_list,
        edu = edu_list,
        current_date = datetime.today().strftime('Day:%d Month:%m Year:%Y')
           )
    
    if state.user_preferences is not None:
        prompt += [HumanMessage(content=f"The user has the following preferences for the cover letter: {state.user_preferences}. Please consider these preferences when writing the letter.")]

    if state.letter_paragraphs is not None:
        prompt.extend(prompts.provide_previous_letter_promt.format_messages(
            previous_letter=state.letter_paragraphs
        ))
        prompt += state.messages


    response = llm.invoke(prompt)
    state.response_metadata.append(response.response_metadata)
    json_response = json_response_parser(response, expected_dict={"paragraphs": None})

    if "paragraphs" in json_response and json_response["paragraphs"] is not None:
        letter_paragraphs = json_response["paragraphs"]
    else:
        log_this("No paragraphs could be generated for the cover letter.", 'critical')
        letter_paragraphs = []

    return {"letter_paragraphs": letter_paragraphs, "response_metadata": state.response_metadata}

# # ------------------------------------------------------------
# # Node – write cover letter extensions
# # ------------------------------------------------------------
def write_cover_letter_extensions(state: LetterAgentState):
    """
    Write cover letter extensions (subject, opening, closing phrases).
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Cover letter extensions.
    """

    if not state.title is None:

        response = llm.invoke(prompts.write_letter_extension_promt.format_messages(
            title = state.title,
            language_code = state.language,
            contact_person = state.letter_recipient.get("contact_person_name", "none")
        ))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"subject_line": None, "opening_phrase": None, "closing_phrase": None})

        if "subject_line" in json_response and json_response["subject_line"] is not None:
            state.letter_extensions["subject_line"] = json_response["subject_line"]
        if "opening_phrase" in json_response and json_response["opening_phrase"] is not None:
            state.letter_extensions["opening_phrase"] = json_response["opening_phrase"]
        if "closing_phrase" in json_response and json_response["closing_phrase"] is not None:
            state.letter_extensions["closing_phrase"] = json_response["closing_phrase"]
    return {"letter_extensions": state.letter_extensions}

# ------------------------------------------------------------
# Node – generate cover letter
# ------------------------------------------------------------
def generate_cover_letter(state: LetterAgentState):
    """
    Generate the final cover letter document and save as JSON and PDF.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    """
    cv_file = r"personal_data/agent_user/info.json"
    if os.path.isfile(cv_file):
        with open("personal_data/agent_user/info.json", 'r') as file:
            user_info = json.load(file)

        letter_dict ={
        "recipient": {},
        "job_title": state.title,
        "text_paragraphs": state.letter_paragraphs
        }
        for key in state.letter_recipient:
            letter_dict["recipient"][key] = state.letter_recipient[key]
        for key in state.letter_extensions:
            if state.letter_extensions[key] is not None:
                letter_dict[key] = state.letter_extensions[key]

        with open('personal_data/agent_user/letter.json', 'w') as json_file:
                    json.dump(letter_dict, json_file, indent=4)
        

        # Document
        doc = MyDocument(personal_dict=user_info)
        try :
            doc.make_cover_letter(letter_dict)
        except Exception as e:
            log_this(f"Error during cover letter generation: {e}", 'error')
            return

# ------------------------------------------------------------
# Node – feedback loop
# ------------------------------------------------------------
def feedback_loop(state: LetterAgentState):
    """
    Implement the feedback loop for the letter agent.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        LetterAgentState: Updated state after feedback.
    """
    if not state.end_feedback:
        feedback_prompt = interrupt(state.messages)   

    if feedback_prompt is not None:
        if "exit" in feedback_prompt or "quit" in feedback_prompt:
            state.end_feedback = True

            prompt = prompts.extract_user_preferences_prompt.format_messages()    
            prompt += state.messages


            response = llm.invoke(prompt)
            state.response_metadata.append(response.response_metadata)
            json_response = json_response_parser(response, expected_dict={"user_preferences": None})

            if "user_preferences" in json_response and json_response["user_preferences"] is not None:
                if json_response["user_preferences"] != "":
                    state.user_preferences = json_response["user_preferences"]
                else:
                    state.user_preferences = None

        else:
            state.messages.append(HumanMessage(content=feedback_prompt))

    return state

def conditionall_edge_to_end(state: LetterAgentState) -> Literal["write_cover_letter_paragraphs", "write_cover_letter_paragraphs_with_cv","__end__"]:
    """
    Conditionally add an edge to the end of the workflow.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        Literal: The next state to transition to.
    """
    if state.end_feedback:
        return "__end__"
    elif state.advanced_paragraphs:
        return "write_cover_letter_paragraphs_with_cv"
    else:
        return "write_cover_letter_paragraphs"
  


class LetterAgent:
    """
    Agent for generating cover letters using LLM and user CV data.
    """
    def __init__(self):
        """
        Initialize the LetterAgent and build the workflow graph.
        """

        # Bulid graph
        builder = StateGraph(LetterAgentState)

        builder.add_node("write_cover_letter_paragraphs", write_cover_letter_paragraphs)
        builder.add_node("query_cv_data", query_cv_data)
        builder.add_node("write_cover_letter_paragraphs_with_cv", write_cover_letter_paragraphs_with_cv)
        builder.add_node("write_cover_letter_extensions", write_cover_letter_extensions)
        builder.add_node("generate_cover_letter", generate_cover_letter)
        builder.add_node("feedback_loop", feedback_loop)

        # Logic
        builder.add_edge(START, "write_cover_letter_extensions")
        builder.add_conditional_edges("write_cover_letter_extensions", condition_normal_advanced_paragraphs)
        builder.add_edge("query_cv_data", "write_cover_letter_paragraphs_with_cv")
        builder.add_edge("write_cover_letter_paragraphs_with_cv", "generate_cover_letter")
        # builder.add_edge("write_cover_letter_extensions", "write_cover_letter_paragraphs")
        builder.add_edge("write_cover_letter_paragraphs", "generate_cover_letter")
        builder.add_edge("generate_cover_letter", "feedback_loop")
        builder.add_conditional_edges("feedback_loop", conditionall_edge_to_end)

        # A checkpointer must be enabled for interrupts to work!
        checkpointer = InMemorySaver()
        
        graph = builder.compile(checkpointer=checkpointer)
        self.config = {
            "configurable": {
                "thread_id": uuid.uuid4(),
            }
        }
        # View
        # graph.get_graph().draw_mermaid_png(output_file_path="docu/letter_agent_graph.png")
        mermaid = graph.get_graph().draw_mermaid()

        with open('docu/letter_agent_graph.mmd', 'w') as f:
            f.write(mermaid)
        replace_all_mermaids_in_readme()

        self.graph = graph


    def __call__(self, title: str, summary: dict, language: str, letter_recipient: dict, cv_data: CvData, advanced_paragraphs: bool, user_preferences: str = None, progress_bar = None):
        """
        Run the LetterAgent workflow with the provided job ad source.
        Args:
            title (str): The title of the job ad.
            summary (dict): The summary of the job ad.
            language (str): The language of the job ad.
            letter_recipient (dict): The recipient of the letter.
            cv_data (CvData): The CV data of the user.
            advanced_paragraphs (bool): Whether to use advanced paragraph generation.
            user_preferences (str, optional): User preferences for the cover letter.
            progress_bar (optional): Progress bar object for UI feedback.
        Returns:
            dict: Final messages and resume function.
        """
        log_this(f"Starting Letter Agent with job ad: {title}", 'debug')


        i = 0
        for chunk in self.graph.stream({
                "title": title,
                "ad_summary": summary,
                "language": language,
                "letter_recipient": letter_recipient,
                "cv_data": cv_data.return_as_dict(),
                "advanced_paragraphs": advanced_paragraphs,
                "user_preferences": user_preferences
                # "feed_back_chat": self.feed_back_chat
            }, self.config):
            
            if progress_bar is not None:
                progress_bar.progress(i / len(self.graph.nodes), text=f"Processing {list(chunk.keys())[0]}...")
            i += 1

        messages = chunk['__interrupt__'][0].value
        return {
            "messages": messages,
            "resume_with_user_input": self.resume_with_user_input
        }

    def resume_with_user_input(self, user_prompt, progress_bar=None):
        """
        Resume the workflow with user input after an interrupt.
        Args:
            user_prompt (str): The user's input to resume the workflow.
            progress_bar (optional): Progress bar object for UI feedback.
        Returns:
            dict: Final messages or feedback loop results.
        """
        i = 0
        try:
            for chunk in self.graph.stream(Command(resume=user_prompt), self.config):
                if progress_bar is not None:
                    progress_bar.progress(i / len(self.graph.nodes), text=f"Processing {list(chunk.keys())[0]}...")
                i += 1
        except Exception as e:
            log_this(f"Error during resume_with_user_input: {e}", 'error')
            return
        if "__interrupt__" in chunk:
            messages = chunk['__interrupt__'][0].value
            return {
                "messages": messages,
                "resume_with_user_input": self.resume_with_user_input
            }
        else:
            response_metadata = chunk["feedback_loop"]["response_metadata"]
            token_usage = token_usage_parser(response_metadata)
            return_dict = chunk["feedback_loop"]
            return_dict['token_df'] = token_usage
            return return_dict