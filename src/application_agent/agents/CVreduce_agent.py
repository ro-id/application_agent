
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Union, Dict, Any
import bs4
from langgraph.graph import StateGraph, START, END
import json
from streamlit import title
import toml
import os
from application_agent.agents.prompts import CVAgentPrompts as prompts
from application_agent.agents.utils import json_response_parser
from application_agent.cv_data_handler.cv_data_handler import CvData
from application_agent.tex_generator.my_doc import MyDocument
from application_agent.utils.readme_writer import replace_all_mermaids_in_readme
from application_agent.logger.my_logger import MY_LOGGER
from application_agent.agents.utils import token_usage_parser   

log_this = MY_LOGGER(__name__, True, 'debug')

# Load config and initialize LLM
with open('config.toml', 'r') as f:
    config = toml.load(f)
if config['llm_letter_writing']['provider'] == "openai":
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    llm = ChatOpenAI(
        openai_api_key=OPENAI_API_KEY,
        model=config['llm_letter_writing']['model'],
        temperature=config['llm_letter_writing']['temperature'],
        max_tokens=config['llm_letter_writing']['max_tokens']
    )
else:
    log_this("LLM provider not supported. Please use 'openai'.", 'critical')




class CVAgentState(BaseModel):
    title: str = Field(default="", description="The title of job")
    ad_summary: Dict[str, str] = Field(default={"tasks": None, "requirements_qualifications": None}, description="The summary of the job ad")
    language: str = Field(default="", description="The language of the letter")
    cv_data: Dict = Field(default=None, description="The CV data of the user")
    experience_list: List[Dict] = Field(default_factory=list, description="List of experience items in the CV")
    education_list: List[Dict] = Field(default_factory=list, description="List of education items in the CV")
    projects: List[Dict] = Field(default_factory=list, description="List of project items in the CV")
    response_metadata: List[dict] = Field(default_factory=list, description="Metadata about the responses")
    model_config = {
        "arbitrary_types_allowed": True
    }

# ------------------------------------------------------------
# Node – modify CV to match job ad
# ------------------------------------------------------------
def modify_experience_items_to_match_job_ad(state: CVAgentState):
    """Modify the experience items in the CV to match the job ad.
    Args:
        state (CVAgentState): State of the CV agent graph.
    Returns:
        CVAgentState: Updated state with modified experience items.
    """
    chrono_list = state.cv_data.get("chrono_items", [])
    experience_list = []
    education_list = []
    for item in chrono_list:
        if item.get("type") == "education":
            education_list.append(item)            
        elif item.get("type") == "experience":
            experience_item = item.copy()
            description = experience_item.get("description", "")
            prompt = prompts.modify_experience_item_description.format_messages(
                title = state.title,
                tasks = state.ad_summary.get("description", ""),
                requirements_qualifications = state.ad_summary.get("requirements_qualifications", ""),
                experience = description                
            )
            response = llm.invoke(prompt)
            state.response_metadata.append(response.response_metadata)
            json_response = json_response_parser(response, expected_dict={"main_points": None})
            if json_response is not None and "main_points" in json_response:
                experience_item["description"] = json_response["main_points"]
            else:
                log_this(f"No modified description could be generated for experience item: {item}", 'warning')
            experience_list.append(experience_item)
        else:
            log_this(f"Unknown item type: {item.get('type')}", 'warning')

    return {
        "experience_list": experience_list,
        "education_list": education_list
    }
# ------------------------------------------------------------
# Node – modify CV to match job ad
# ------------------------------------------------------------
def modify_project_items_to_match_job_ad(state: CVAgentState):
    """Modify the project items in the CV to match the job ad.
    Args:
        state (CVAgentState): State of the CV agent graph.
    Returns:
        CVAgentState: Updated state with modified project items.
    """
    projects = state.cv_data.get("projects", [])
    modified_projects = []
    for project in projects:
        project_item = project.copy()
        short_description = project_item.get("short_description", "")
        long_description = project_item.get("long_description", "")
        prompt = prompts.modify_project_item_description.format_messages(
            title = state.title,
            tasks = state.ad_summary.get("tasks", ""),
            requirements_qualifications = state.ad_summary.get("requirements_qualifications", ""),
            long_description = long_description,
            short_description = short_description
        )
        response = llm.invoke(prompt)
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"long_description": None, "short_description": None, "keep_project": False})

        if json_response is not None and "keep_project" in json_response and json_response["keep_project"]:
            if "long_description" in json_response:
                project_item["long_description"] = json_response["long_description"]
            if "short_description" in json_response:
                project_item["short_description"] = json_response["short_description"]
            modified_projects.append(project_item)
    state.projects = modified_projects
    return state
# # ------------------------------------------------------------
# # Node – store CV data
# # ------------------------------------------------------------
# def store_cv_data(state: CVAgentState):
#     """Store the CV data in the state.
#     Args:
#         state (CVAgentState): State of the CV agent graph.
#     Returns:
#         CVAgentState: Updated state with stored CV data.
#     """

#     return state

# ------------------------------------------------------------
# Node – translate CV to job ad language
# ------------------------------------------------------------



class CVAgent:
    def __init__(self):
        """Initialize the CVAgent and build the workflow graph."""

        # Build graph
        builder = StateGraph(CVAgentState)
        builder.add_node("modify_experience_items_to_match_job_ad", modify_experience_items_to_match_job_ad)
        builder.add_node("modify_project_items_to_match_job_ad", modify_project_items_to_match_job_ad)

        # Logic
        builder.add_edge(START, "modify_experience_items_to_match_job_ad")
        builder.add_edge("modify_experience_items_to_match_job_ad", "modify_project_items_to_match_job_ad")
        builder.add_edge("modify_project_items_to_match_job_ad", END)


        # Add
        graph = builder.compile()

        # View
        # graph.get_graph().draw_mermaid_png(output_file_path="docu/job_ad_agent_graph.png")
        mermaid = graph.get_graph().draw_mermaid()

        with open('CVreduceagent.mmd', 'w') as f:
            f.write(mermaid)

        replace_all_mermaids_in_readme()
        self.graph = graph


    def __call__(self, title:str, ad_summary:str, language:str, cv_data:CvData, progress_bar=None) -> Dict[str, Any]:
        """Run the CVAgent workflow with the provided job ad.
        Args:
            title (str): The title of the job ad.
            ad_summary (str): The summary of the job ad.
            language (str): The language of the job ad.
            cv_data (CV_DATA): The CV data of the user.
        """
        i = 0
        for chunk in self.graph.stream({
            "title": title,
            "ad_summary": ad_summary,
            "language": language,
            "cv_data": cv_data
        }):
            if progress_bar is not None:
                progress_bar.progress(i / len(self.graph.nodes), text=f"Processing {list(chunk.keys())[0]}...")
            i += 1
        log_this(f"CV Agent finished processing job ad '{title}', {chunk}", 'info')
        response_metadata = chunk[list(chunk.keys())[0]]["response_metadata"]
        token_usage = token_usage_parser(response_metadata)
        return_dict = chunk[list(chunk.keys())[0]]
        return_dict['token_df'] = token_usage
        return return_dict
        