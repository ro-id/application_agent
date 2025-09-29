
from langchain_community.document_loaders import WebBaseLoader
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Union, Dict
import bs4
from langgraph.graph import StateGraph, START, END
import json
import toml
import os
from application_agent.agents.prompts import AdAgentPrompts as prompts
from application_agent.agents.utils import json_response_parser, token_usage_parser
from application_agent.linkedinscraper.linkedinscraper import LinkedInScraper
from application_agent.utils.readme_writer import replace_all_mermaids_in_readme
import getpass

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, True, 'debug')

with open('config.toml', 'r') as f:
    config = toml.load(f)
if config['llm_ad_agent']['provider'] == "openai":
            llm = ChatOpenAI(
                openai_api_key=os.getenv('OPENAI_API_KEY'), model=config['llm_ad_agent']['model'],
                temperature=config['llm_ad_agent']['temperature'],
                max_tokens=config['llm_ad_agent']['max_tokens']
                )
else:
    log_this("LLM provider not supported. Please use 'openai'.", 'critical')



class TheJobAd:
    """
    Represents a job advertisement, including metadata, content, and methods to load from LinkedIn or the web.
    """
    def __init__(self):
        """
        Initialize TheJobAd with default metadata and content attributes.
        """
        self.job_ad_meta_source: str = None
        self.job_ad_meta_title: str = None
        self.job_ad_meta_description: str = None
        self.job_ad_meta_language: str = None
        self.job_ad_page_content: str = None
        self.summery: dict = {"tasks": None, "requirements_qualifications": None}
        self.title: str = None
        self.language: str = None
        self.language_code: str = None
        self.letter_recipient: dict = {"company_name": None, "contact_person_name": None, "address": []}

    def linkedin_job_ad_loader(self, job_id: str):
        """
        Load job ad content and metadata from a LinkedIn job posting.
        Args:
            job_id (str): LinkedIn job ID.
        """
        if not os.environ.get("LINKEDINCOOKIE"):
            os.environ["LINKEDINCOOKIE"] = getpass.getpass("Enter LinkedIn cookie: ")

        linkedin_cookie = os.getenv('LINKEDINCOOKIE')
        linkedin_scraper = LinkedInScraper(cookie=linkedin_cookie)
        job_data = linkedin_scraper.get_job_details(job_id)

        if job_data:
            self.job_ad_meta_source = job_data.get("linkedin_url")
            self.job_ad_meta_title = job_data.get("job_title")
            self.title = job_data.get("job_title")
            self.letter_recipient["company_name"] = job_data.get("company")
            # self.letter_recipient["address"] = job_data.get("location", []).split(", ")
            # self.job_ad_meta_description = job_data.get("description")
            self.job_ad_page_content = str({key: value for key, value in job_data.items() if key not in ["linkedin_url", "company_linkedin_url", "posted_date", "applicants_count"]})
            log_this(f"Job ad loaded from LinkedIn: {self.job_ad_page_content[:100]}...", 'info')
        else:
            log_this("Failed to load job ad from LinkedIn.", 'error')

    def web_job_ad_loader(self, web_path: str):
        """
        Load job ad content and metadata from a web path.
        Args:
            web_path (str): URL of the job ad page.
        """
        # Load and chunk contents of the blog
        doc = None
        try:
            loader = WebBaseLoader(
                web_paths=(web_path,),
                bs_kwargs=dict(
                    parse_only=bs4.SoupStrainer(
                        class_=("post-content", "post-title", "post-header")
                    )
                ),
            )
            doc = loader.load()[0]
        except Exception as exc:
            log_this(exc, level='error')

        if not doc is None and len(doc.page_content) > 0:
            pass
        else:
            try:
                loader = WebBaseLoader(
                    web_paths=(web_path,),
                    bs_kwargs=dict(
                        parse_only=bs4.SoupStrainer(
                            # class_=("post-content", "post-title", "post-header")
                        )
                    ),
                )
                doc = loader.load()[0]
            except Exception as exc:
                log_this(exc, level='error')

        if not doc is None:
            if "source" in doc.metadata:
                self.job_ad_meta_source = doc.metadata["source"]
            if "title" in doc.metadata:
                self.job_ad_meta_title = doc.metadata["title"]
            if "description" in doc.metadata:
                self.job_ad_meta_description = doc.metadata["description"]
            if "language" in doc.metadata:
                self.job_ad_meta_language = doc.metadata["language"]
            self.job_ad_page_content = doc.page_content

            log_this(f"job ad content: {self.job_ad_page_content}")

    def get_job_ad_as_dict(self) -> dict:
        """
        Get the job ad as a dictionary.
        Returns:
            dict: The job ad as a dictionary.
        """
        return {
            "source": self.job_ad_meta_source,
            "title": self.job_ad_meta_title,
            "description": self.job_ad_meta_description,
            "language_meta": self.job_ad_meta_language,
            "content": self.job_ad_page_content,
            "summary": self.summery,
            "title_meta": self.title,
            "language": self.language,
            "letter_recipient": self.letter_recipient
        }
    
    def store_as_json(self, file_path: str):
        """
        Store the job ad as a JSON file.
        Args:
            file_path (str): Path to the JSON file.
        """
        with open(file_path, 'w') as f:
            json.dump(self.get_job_ad_as_dict(), f, indent=4)



class JobAdAgentState(BaseModel):
    """
    State for the JobAdAgent workflow.
    """
    job_ad_source: Dict = Field(default=None, description="For a web job add hand over source URL in dict key:`web_source`: `THE_URL`, as alternative to the web source the job ad as a string in dict key:`str_source`: `THE_JOB_AD_AS_STRING`")
    job_ad: TheJobAd = Field(default=TheJobAd(), description="The job ad")
    is_real_job_ad: bool = Field(default=False, description="Indicates if the job ad is real or fake")
    model_config = {"arbitrary_types_allowed": True}
    response_metadata: List = Field(default_factory=list, description="List to store response metadata from LLM calls")

def conditional_edge_for_jobloading(state: JobAdAgentState) -> Literal['load_job_ad_web', 'load_job_ad_plain_text', 'load_job_ad_linkedin', '__end__']:
    """
    Determine next node for job ad loading based on the source provided.
    Args:
        state (JobAdAgentState): State containing job ad source.
    Returns:
        Literal: Next node name.
    """
    if state.job_ad_source is None:
        log_this("No job ad source provided. Please provide a valid job ad source.", 'critical')
        node = '__end__'  # Exit if no source provided
    elif "web_source" in state.job_ad_source:
        node = 'load_job_ad_web'
    elif "str_source" in state.job_ad_source:
        node = 'load_job_ad_plain_text'
    elif "linkedin_code" in state.job_ad_source:
        node = 'load_job_ad_linkedin'
    else:
        log_this("Invalid job ad source provided. Please provide a valid job ad source.", 'critical')
        node = '__end__'  # Exit if invalid source provided
    return node
                                                                       

# ------------------------------------------------------------
# Node – load job ad from the web
# ------------------------------------------------------------
def load_job_ad_web(state: JobAdAgentState):
    """Load job ad from the provided source (web).
    Args:
        state (LetterAgentState): State containing job ad source.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad_source is None:
        log_this("No job ad source provided. Please provide a valid job ad source.", 'critical')
    elif "web_source" in state.job_ad_source:
        state.job_ad.web_job_ad_loader(web_path=state.job_ad_source["web_source"])
        log_this(f"Job ad loaded from web source: {state.job_ad.job_ad_meta_source}", 'info')
    else:
        log_this("Invalid job ad source provided. Please provide a valid job ad source.", 'critical')

    return {"job_ad": state.job_ad}

# ------------------------------------------------------------
# Node – load job ad from plain text
# ------------------------------------------------------------
def load_job_ad_plain_text(state: JobAdAgentState):
    """Load job ad from the provided source (string).
    Args:
        state (LetterAgentState): State containing job ad source.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad_source is None:
        log_this("No job ad source provided. Please provide a valid job ad source.", 'critical')
    elif "str_source" in state.job_ad_source:
        state.job_ad.job_ad_page_content = state.job_ad_source["str_source"]
        log_this(f"Job ad loaded from string source: {state.job_ad.job_ad_page_content[:100]}...", 'info')
    else:
        log_this("Invalid job ad source provided. Please provide a valid job ad source.", 'critical')

    return {"job_ad": state.job_ad}

# ------------------------------------------------------------
# Node – load job ad from linkedin
# ------------------------------------------------------------
def load_job_ad_linkedin(state: JobAdAgentState):
    """Load job ad from the provided source (linkedin code).
    Args:
        state (LetterAgentState): State containing job ad source.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad_source is None:
        log_this("No job ad source provided. Please provide a valid job ad source.", 'critical')
    elif "linkedin_code" in state.job_ad_source:
        state.job_ad.linkedin_job_ad_loader(job_id=state.job_ad_source["linkedin_code"])
        log_this(f"Job ad loaded from linkedin source: {state.job_ad.job_ad_page_content[:100]}...", 'info')
    else:
        log_this("Invalid job ad source provided. Please provide a valid job ad source.", 'critical')

    return {"job_ad": state.job_ad}

# ------------------------------------------------------------
# Node – validate if content is a job ad
# ------------------------------------------------------------

def validate_job_ad_content(state: JobAdAgentState):
    """Validate if the job ad content is valid.
    Args:
        state (JobAdAgentState): State containing job ad content.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad.job_ad_page_content is None or state.job_ad.job_ad_page_content == "":
        log_this("No job ad content available to validate.", 'critical')
        valid = False
    else:
        response = llm.invoke(prompts.validate_content_is_job_ad.format_messages(content=state.job_ad.job_ad_page_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"is_valid": False})

        if json_response["is_valid"]:
            valid = True
            log_this("Job ad content is valid.", 'info')
        else:
            log_this(f"Job ad content is not valid:", 'critical')
            valid = False


    return {"is_real_job_ad": valid, "response_metadata": state.response_metadata}

def conditional_edge_end_after_validation(state: JobAdAgentState) -> Literal['validate_meta_title', 'extract_job_title_from_content', '__end__']:
    """
    Determine next node after validation.
    Args:
        state (JobAdAgentState): State containing job ad validation result.
    Returns:
        Literal: Next node name.
    """
    if not state.is_real_job_ad:
        node = '__end__'
    else:
        node = 'extract_recipient_for_cover_letter'
        if state.job_ad.job_ad_meta_title is None:
            node = 'extract_job_title_from_content'
        else:
            node = 'validate_meta_title'
    return node



# ------------------------------------------------------------
# Node – check if title from metadata is valid job title
# ------------------------------------------------------------
def validate_meta_title(state: JobAdAgentState):
    """Validate if the job ad metadata title is a valid job title.
    Args:
        state (LetterAgentState): State containing job ad metadata.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad.job_ad_meta_title == "":
        log_this("Job ad metadata title is empty. Please check the job ad source.", 'critical')
        state.job_ad.title = None
    else:
        job_title_from_meta_data = state.job_ad.job_ad_meta_title
        job_content = state.job_ad.job_ad_page_content
        log_this(f"Job ad metadata title is: {state.job_ad.title}", 'info')
        
        response = llm.invoke(prompts.meta_title_prompt.format_messages(job_title_from_meta_data= job_title_from_meta_data, job_content=job_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"valid": False, "clean_title": None})

        if json_response["valid"]:
            state.job_ad.title = json_response["clean_title"]
            log_this(f"Job title validated from metadata: {state.job_ad.title}", 'info')
        else:
            log_this("Job title from metadata is not valid.", 'info')
            state.job_ad.title = None
    return {"job_ad": state.job_ad, "response_metadata": state.response_metadata}


# conditional edge
def if_title_could_not_be_extracted(state: JobAdAgentState) -> Literal['extract_job_title_from_content', 'extract_recipient_for_cover_letter']:
    """Determine next node if job title could not be extracted.
    Args:
        state (LetterAgentState): State containing job ad title.
    Returns:
        Literal: Next node name.
    """
    if state.job_ad.title is None:
        log_this("Job title could not be extracted from the job ad. Please check the job ad content.", 'critical')
        node = 'extract_job_title_from_content'
    else:
        log_this(f"Job title extracted: {state.job_ad.title}", 'info')
        node = 'extract_recipient_for_cover_letter'
    return node

# ------------------------------------------------------------
# Node – extract job title from job description
# ------------------------------------------------------------
def extract_job_title_from_content(state: JobAdAgentState):
    """Extract job title from job ad content if not present in metadata.
    Args:
        state (LetterAgentState): State containing job ad content.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad.job_ad_page_content is None or state.job_ad.job_ad_page_content == "":
        log_this("No job ad content available to extract title from.", 'critical')
    else:
        response = llm.invoke(prompts.extract_title_prompt.format_messages(job_ad=state.job_ad.job_ad_page_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"clean_title": None, "raw_title": None})

        if json_response["clean_title"] is not None:
            state.job_ad.title = json_response["clean_title"]
            log_this(f"Job title extracted from content: {state.job_ad.title}", 'info')
        elif json_response["raw_title"] is not None:
            state.job_ad.title = json_response["raw_title"]
            log_this(f"Job title could not be cleaned, using raw title: {state.job_ad.title}", 'warning')
        else:
            log_this("No job title could be extracted from the job ad content.", 'critical')
            state.job_ad.title = None
    return {"job_ad": state.job_ad, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – extract recpient for cover letter
# ------------------------------------------------------------
def extract_recipient_for_cover_letter(state: JobAdAgentState):
    """Extract recipient information for the cover letter from the job ad.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Recipient information for the cover letter.
    """
    if state.job_ad.job_ad_page_content is None or state.job_ad.job_ad_page_content == "":
        log_this("No job ad content available to extract recipient from.", 'critical')
    else:
        response = llm.invoke(prompts.extract_recipient_prompt.format_messages(job_ad=state.job_ad.job_ad_page_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"company_name": None, "contact_person_name": None , "address" :[]})

        if json_response["contact_person_name"] == "none":
            json_response.pop("contact_person_name")

        state.job_ad.letter_recipient = json_response

    return {"job_ad": state.job_ad, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – extract language code from job ad
# ------------------------------------------------------------

def extract_language_from_job_ad(state: JobAdAgentState):
    """Extract language code from job ad content if not present in metadata.
    Args:
        state (LetterAgentState): State containing job ad content.
    Returns:
        dict: Updated job ad in state.
    """
    if state.job_ad.job_ad_page_content is None or state.job_ad.job_ad_page_content == "":
        log_this("No job ad content available to extract language from.", 'critical')
    else:
        response = llm.invoke(prompts.extract_language_prompt.format_messages(job_ad=state.job_ad.job_ad_page_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"language": None, "language_code": None})

        if json_response["language"] is not None:
            state.job_ad.language_code = json_response["language_code"]
            state.job_ad.language = json_response["language"]
            log_this(f"Language extracted from content: {state.job_ad.language}", 'info')
        else:
            log_this("No language could be extracted from the job ad content.", 'critical')
            state.job_ad.language = None
            state.job_ad.language_code = None
    return {"job_ad": state.job_ad, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – summerize the job ad
# ------------------------------------------------------------

def extract_relevant_info_from_job_ad(state: JobAdAgentState):
    """Extract relevant information from the job ad.
    Args:
        state (LetterAgentState): State of the letter agent graph.
    Returns:
        dict: Extracted relevant information.
    """
    if state.job_ad.job_ad_page_content is None or state.job_ad.job_ad_page_content == "":
        log_this("No job ad content available to extract relevant information from.", 'critical')
    else:
        response = llm.invoke(prompts.extract_relevant_info_from_ad_prompt.format_messages(job_ad=state.job_ad.job_ad_page_content))
        state.response_metadata.append(response.response_metadata)
        json_response = json_response_parser(response, expected_dict={"task": None, "requirements_qualifications": None})

        if json_response["task"] is not None:
            if isinstance(json_response["task"], str):
                state.job_ad.summery["tasks"] = json_response["task"]
            elif isinstance(json_response["task"], list):
                state.job_ad.summery["tasks"] = " ".join(json_response["task"])
            else:
                state.job_ad.summery["tasks"] = str(json_response["task"])
            log_this(f"Task extracted from content: {state.job_ad.summery['tasks']}", 'info')
        else:
            log_this("No task could be extracted from the job ad content.", 'critical')
            state.job_ad.summery["tasks"] = None

        if json_response["requirements_qualifications"] is not None:
            if isinstance(json_response["requirements_qualifications"], str):
                state.job_ad.summery["requirements_qualifications"] = json_response["requirements_qualifications"]
            elif isinstance(json_response["requirements_qualifications"], list):
                state.job_ad.summery["requirements_qualifications"] = " ".join(json_response["requirements_qualifications"])
            else:
                state.job_ad.summery["requirements_qualifications"] = str(json_response["requirements_qualifications"])
            log_this(f"Requirements and qualifications extracted from content: {state.job_ad.summery['requirements_qualifications']}", 'info')
        else:
            log_this("No requirements and qualifications could be extracted from the job ad content.", 'critical')
            state.job_ad.summery["requirements_qualifications"] = None

    return {"job_ad": state.job_ad, "response_metadata": state.response_metadata}

# ------------------------------------------------------------
# Node – store job ad information
# ------------------------------------------------------------
def store_job_ad(state: JobAdAgentState):
    """Store the job ad information.
    Args:
        state (JobAdAgentState): State of the job ad agent.
    """
    job_ad_data = state.job_ad.get_job_ad_as_dict()
    log_this(f"Storing job ad information: {job_ad_data}", 'info')
    cv_file = "personal_data/agent_user/job_ad_data.json"
    state.job_ad.store_as_json(cv_file)
    return state


class JobAdAgent:
    def __init__(self):
        """Initialize the JobAdAgent and build the workflow graph."""

        # Build graph
        builder = StateGraph(JobAdAgentState)
        builder.add_node("load_job_ad_web", load_job_ad_web)
        builder.add_node("load_job_ad_plain_text", load_job_ad_plain_text)
        builder.add_node("load_job_ad_linkedin", load_job_ad_linkedin)
        builder.add_node("validate_job_ad_content", validate_job_ad_content)
        builder.add_node("validate_meta_title", validate_meta_title)
        builder.add_node("extract_job_title_from_content", extract_job_title_from_content)
        builder.add_node("extract_recipient_for_cover_letter", extract_recipient_for_cover_letter)
        builder.add_node("extract_language_from_job_ad", extract_language_from_job_ad)
        builder.add_node("extract_relevant_info_from_job_ad", extract_relevant_info_from_job_ad)
        builder.add_node("store job ad", store_job_ad)


        # Logic
        builder.add_conditional_edges(START, conditional_edge_for_jobloading)
        builder.add_edge("load_job_ad_web", "validate_job_ad_content")
        builder.add_edge("load_job_ad_plain_text", "validate_job_ad_content")
        builder.add_edge("load_job_ad_linkedin", "validate_job_ad_content")
        builder.add_conditional_edges("validate_job_ad_content", conditional_edge_end_after_validation)
        builder.add_conditional_edges("validate_meta_title", if_title_could_not_be_extracted)
        builder.add_edge("extract_job_title_from_content", "extract_recipient_for_cover_letter")
        builder.add_edge("extract_recipient_for_cover_letter", "extract_language_from_job_ad")
        builder.add_edge("extract_language_from_job_ad", "extract_relevant_info_from_job_ad")
        builder.add_edge("extract_relevant_info_from_job_ad", "store job ad")
        builder.add_edge("store job ad", END)

        # Add
        graph = builder.compile()

        # View
        # graph.get_graph().draw_mermaid_png(output_file_path="docu/job_ad_agent_graph.png")
        mermaid = graph.get_graph().draw_mermaid()
        with open('docu/job_ad_agent_graph.mmd', 'w') as f:
            f.write(mermaid)
        replace_all_mermaids_in_readme()

        self.graph = graph



    def __call__(self, job_ad_source: dict, progress_bar = None):
        """Run the JobAdAgent workflow with the provided job ad source.
        Args:
            job_ad_source (dict): "For a web job add hand over source URL in dict key:`web_source`: `THE_URL`, as alternative to the web source the job ad as a string in dict key:`str_source`: `THE_JOB_AD_AS_STRING`"
        """
        log_this(f"Starting JobAdAgent with job ad source: {job_ad_source}", 'debug')

        i = 0
        for chunk in self.graph.stream({"job_ad_source": job_ad_source}):
            if progress_bar is not None:
                progress_bar.progress(i / len(self.graph.nodes), text=f"Processing {list(chunk.keys())[0]}...")
            i += 1
        response_metadata = chunk[list(chunk.keys())[0]]["response_metadata"]
        token_usage = token_usage_parser(response_metadata)
        return_dict = chunk[list(chunk.keys())[0]]
        return_dict['token_df'] = token_usage
        return return_dict