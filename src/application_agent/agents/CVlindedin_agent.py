from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Union, Dict, Any
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

import os
import getpass
import toml

from application_agent.agents.prompts import ProfileAgentPrompts as prompts
from application_agent.agents.utils import json_response_parser, token_usage_parser
from application_agent.utils.readme_writer import replace_all_mermaids_in_readme

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__,True, 'debug')

# if not os.environ.get("LINKEDINCOOKIE"):
#     os.environ["LINKEDINCOOKIE"] = getpass.getpass("Enter LinkedIn cookie: ")

# linkedin_cookie = os.getenv('LINKEDINCOOKIE')

with open('config.toml', 'r') as f:
    config = toml.load(f)
if config['llm_cv_linkedin']['provider'] == "openai":
            llm = ChatOpenAI(
                openai_api_key=os.getenv('OPENAI_API_KEY'), model=config['llm_cv_linkedin']['model'],
                temperature=config['llm_cv_linkedin']['temperature'],
                max_tokens=config['llm_cv_linkedin']['max_tokens']
                )
else:
    log_this("LLM provider not supported. Please use 'openai'.", 'critical')



class CVLinkedInAgentState(BaseModel):
    """
    State model for the LinkedIn CV agent graph.
    """
    linkedin_profile_url: str = Field(default=None, description="The LinkedIn profile URL for extraction, should be from the user.")
    raw_profile_data: Optional[Dict[str, Any]] = Field(default=None, description="The raw profile data scraped from LinkedIn.")
    experiences: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="List of professional experiences cleaned from the raw LinkedIn profile data.")
    educations: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="List of educational background cleaned from the raw LinkedIn profile data.")
    response_metadata: List = Field(default_factory=list, description="List to store response metadata from LLM calls")


# ------------------------------------------------------------
# Node – scrape LinkedIn profile data
# ------------------------------------------------------------
def scrape_profile(state: CVLinkedInAgentState):
    """
    Scrape LinkedIn profile data using the LinkedInScraper.
    Args:
        state (CVLinkedInAgentState): The current agent state.
    Returns:
        dict: Updated state with raw_profile_data.
    """
    from application_agent.linkedinscraper.linkedinscraper import LinkedInScraper
    try:
        if not os.environ.get("LINKEDINCOOKIE"):
            os.environ["LINKEDINCOOKIE"] = getpass.getpass("Enter LinkedIn cookie: ")

        linkedin_cookie = os.getenv('LINKEDINCOOKIE')
        linkedin_scraper = LinkedInScraper(cookie=linkedin_cookie)
        profile_data = linkedin_scraper.get_person_info(str(state.linkedin_profile_url))
    except Exception as e:
        log_this(f"Error occurred while scraping LinkedIn profile: {e}", 'error')
        profile_data = None

    if profile_data is not None:
        state.raw_profile_data = profile_data   

    return {
        "raw_profile_data": state.raw_profile_data,
    }


# ------------------------------------------------------------
# Node – clean experience item from raw profile data
# ------------------------------------------------------------
def clean_experience_item(state: CVLinkedInAgentState):
    """
    Clean and structure experience items from raw LinkedIn profile data.
    Args:
        state (CVLinkedInAgentState): The current agent state.
    Returns:
        dict: Cleaned experiences and response metadata.
    """
    experiences_list = []
    if state.raw_profile_data is not None and "experiences" in state.raw_profile_data and state.raw_profile_data["experiences"] is not None:
        for experience in state.raw_profile_data["experiences"]:
            response = llm.invoke(prompts.clean_experience_item_prompt_tpl.format_messages(raw_experience_item=experience))
            state.response_metadata.append(response.response_metadata)
            json_response = json_response_parser(response, expected_dict={
                        "years": None,
                        "degree_or_job_title": None,
                        "institution_or_employer": None,
                        "city": None,
                        "grade": None
                    }, might_be_list=True)
            
            if isinstance(json_response, dict):
                json_response = [json_response]
            
            new_experiences_list = []
            for item in json_response:
                new_experiences = {"type": "experience"}
                for key, value in item.items():
                    new_experiences[key] = value
                new_experiences_list.append(new_experiences)
            if len(new_experiences_list) > 1:
                experiences_list.extend(new_experiences_list)

            if "description" in experience and experience["description"] is not None and not experience["description"] == "":
                description = experience["description"]
                response = llm.invoke(prompts.clean_experience_item_description_tpl.format_messages(description=description))
                state.response_metadata.append(response.response_metadata)
                json_response = json_response_parser(response, expected_dict={"description": None})
                if json_response["description"] is not None:
                    new_experiences["description"] = prep_describtion_for_dict(json_response.get("description", ""))

                    log_this(f"Cleaned experience item description: {new_experiences['description']}", 'info')

            experiences_list.append(new_experiences)

    return {
        "experiences": experiences_list,
        "response_metadata": state.response_metadata
    }

# ------------------------------------------------------------
# Node – clean education item from raw profile data
# ------------------------------------------------------------
def clean_education_item(state: CVLinkedInAgentState):
    """
    Clean and structure education items from raw LinkedIn profile data.
    Args:
        state (CVLinkedInAgentState): The current agent state.
    Returns:
        dict: Cleaned educations, response metadata, and experiences.
    """
    education_list = []
    if state.raw_profile_data is not None and "educations" in state.raw_profile_data and state.raw_profile_data["educations"] is not None:
        for education in state.raw_profile_data["educations"]:
            response = llm.invoke(prompts.clean_education_item_prompt_tpl.format_messages(raw_education_item=education))
            state.response_metadata.append(response.response_metadata)
            json_response = json_response_parser(response, expected_dict={
                        "years": None,
                        "degree_or_job_title": None,
                        "institution_or_employer": None,
                        "city": None,
                        "grade": None
                    }, might_be_list=True)
            
            if isinstance(json_response, dict):
                json_response = [json_response]
            
            new_education_list = []
            for item in json_response:
                new_education = {"type": "education"}
                for key, value in item.items():
                    new_education[key] = value
                new_education_list.append(new_education)
            if len(new_education_list) > 1:
                education_list.extend(new_education_list)

            if "description" in education and education["description"] is not None and not education["description"] == "":
                description = education["description"]
                response = llm.invoke(prompts.clean_education_item_description_tpl.format_messages(description=description))
                state.response_metadata.append(response.response_metadata)
                json_response = json_response_parser(response, expected_dict={"description": None})
                if json_response["description"] is not None:
                    new_education["description"] = prep_describtion_for_dict(json_response.get("description", ""))

                    log_this(f"Cleaned education item description: {new_education['description']}", 'info')

            education_list.append(new_education)

    return {
        "educations": education_list,
        "response_metadata": state.response_metadata,
        "experiences": state.experiences
    }

def prep_describtion_for_dict(describtion:str):
    """
    Prepare description for dictionary format, handling bullet points and sub-items.
    Args:
        describtion (str): Description text from user input.
    Returns:
        list: List of description items and sub-items.
    """
    describtion_list = []
    describtion = describtion.split('\n')
    for i, line in enumerate(describtion):
        if i + 1 < len(describtion) and describtion[i + 1].startswith("item_intend") and not line.startswith("item_intend"):
            sub_key = line.replace("item_intend", "")
            sub_list = []
        elif line.startswith("item_intend"):
            sub_list.append(line.replace("item_intend", ""))
            if not i + 1 < len(describtion) or not describtion[i + 1].startswith("item_intend"):
                describtion_list.append({sub_key: sub_list})
        else:
            describtion_list.append(line.replace("item_intend", ""))
    return describtion_list


class LinkedInCVagent:
    """
    Agent for extracting and cleaning LinkedIn CV data using a graph-based workflow.
    """
    def __init__(self, linkedincookie=None):
        """
        Initialize the LinkedInCVagent and build the processing graph.
        Args:
            linkedincookie (str, optional): LinkedIn session cookie for scraping.
        """
        if linkedincookie is not None:
            os.environ["LINKEDINCOOKIE"] = linkedincookie
        # Build graph
        builder = StateGraph(CVLinkedInAgentState)
        builder.add_node("Scrape LinkedIn Profile", scrape_profile)
        builder.add_node("Clean Experience Item", clean_experience_item)
        builder.add_node("Clean Education Item", clean_education_item)
        # Logic
        builder.add_edge(START, "Scrape LinkedIn Profile")
        builder.add_edge("Scrape LinkedIn Profile", "Clean Experience Item")
        builder.add_edge("Clean Experience Item", "Clean Education Item")
        builder.add_edge("Clean Education Item", END)
        # Compile
        graph = builder.compile()
        # View
        try:
            mermaid = graph.get_graph().draw_mermaid()
            with open('docu/linkedInCV_agent.mmd', 'w') as f:
                f.write(mermaid)
            replace_all_mermaids_in_readme()
        except Exception as e:
            log_this(f"Error occurred while drawing graph: {e}", 'error')
        self.graph = graph

    def __call__(self, linkedin_profile_url, progress_bar=None):
        """
        Run the agent graph to process a LinkedIn profile URL.
        Args:
            linkedin_profile_url (str): The LinkedIn profile URL to process.
            progress_bar (optional): Progress bar object for UI feedback.
        Returns:
            dict: Final processed data including token usage.
        """
        i = 0
        for chunk in self.graph.stream({"linkedin_profile_url": linkedin_profile_url}):
            if progress_bar is not None:
                progress_bar.progress(i / len(self.graph.nodes), text=f"Finished {list(chunk.keys())[0]}")
            i += 1
            log_this(f"Graph chunk: {chunk}", 'debug')
        response_metadata = chunk[list(chunk.keys())[0]]["response_metadata"]
        token_usage = token_usage_parser(response_metadata)
        return_dict = chunk[list(chunk.keys())[0]]
        return_dict['token_df'] = token_usage
        return return_dict