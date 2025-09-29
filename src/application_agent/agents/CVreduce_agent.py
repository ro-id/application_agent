
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Union, Dict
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
    """
    State of the CV agent graph.
    Attributes:
        title (str): The title of the CV.
        ad_summary (str): The summary of the CV.
        language (str): The language of the CV.
        cv_data (CvData): The CV data of the user.
        messages (list): The chat history.
    """
    title: str = Field(default="", description="The title of the CV")
    ad_summary: str = Field(default="", description="The summary of the CV")
    language: str = Field(default="", description="The language of the CV")
    cv_data: CvData = Field(default=None, description="The CV data of the user")
    messages: Optional[List[Union[HumanMessage, AIMessage, SystemMessage]]] = Field(default=None, description="The chat history")
    model_config = {
        "arbitrary_types_allowed": True
    }



# ------------------------------------------------------------
# Node – modify CV to match job ad
# ------------------------------------------------------------
def modify_cv_to_match_job_ad(state: CVAgentState):
    """Modify the CV to match the job ad.
    Args:
        state (CVAgentState): State of the CV agent graph.
    Returns:
        dict: Modified CV.
    """
    cv_file = "personal_data/agent_user/cv.json"
    if os.path.isfile(cv_file):
        cv_data = CvData()
        cv_data.load_from_json(cv_file)
        cv_dict = cv_data.return_as_dict()
    else:
        log_this(f"CV file {cv_file} not found. Please provide a valid CV file.", 'critical')
        return None

    response = llm.invoke(prompts.modify_cv_to_match_job_ad_prompt.format_messages(
        title = state.title,
        tasks = state.ad_summary["tasks"],
        requirements_qualifications = state.ad_summary["requirements_qualifications"],
        experience = {"experience": cv_data.return_cv_chron_as_list(cv_data.chronological_experience)},
        skills = {"skills": cv_dict["skills"]},
        projects = {"projects": cv_dict["projects"]}
    ))

    print("Response from LLM:", response)
    json_response = json_response_parser(response, expected_dict={
        "experience": None,
        "skills": None,
        "projects": None
    })

    if json_response is not None:
        for key in json_response:
            cv_dict[key] = json_response[key]

        cv_dict["chrono_items"] = cv_data.return_cv_chron_as_list(cv_data.chronological_education) + json_response.get("experience", [])
        with open(cv_file, 'w') as file:
            json.dump(cv_dict, file, indent=4)
    else:
        log_this("No modified CV could be generated.", 'critical')
   

    return {"cv_dict": cv_dict}


# ------------------------------------------------------------
# Node – translate CV to job ad language
# ------------------------------------------------------------



class CVAgent:
    def __init__(self):
        """Initialize the CVAgent and build the workflow graph."""

        # Build graph
        builder = StateGraph(CVAgentState)
        builder.add_node("modify_cv_to_match_job_ad", modify_cv_to_match_job_ad)

        # Logic
        builder.add_edge(START, "modify_cv_to_match_job_ad")       
        builder.add_edge("modify_cv_to_match_job_ad", END)
    

        # Add
        graph = builder.compile()

        # View
        # graph.get_graph().draw_mermaid_png(output_file_path="docu/job_ad_agent_graph.png")
        mermaid = graph.get_graph().draw_mermaid()

        with open('job_ad_agent_graph.mmd', 'w') as f:
            f.write(mermaid)

        replace_all_mermaids_in_readme()
        self.graph = graph


    def __call__(self, title:str, ad_summary:str, language:str, cv_data:CvData):
        """Run the CVAgent workflow with the provided job ad.
        Args:
            title (str): The title of the job ad.
            ad_summary (str): The summary of the job ad.
            language (str): The language of the job ad.
            cv_data (CV_DATA): The CV data of the user.
        """
        log_this(f"Starting CVAgent for job ad: {title}", 'debug')
        return self.graph.invoke(
            {
                "title": title,
                "ad_summary": ad_summary,
                "language": language,
                "cv_data": cv_data
            }
        )
        