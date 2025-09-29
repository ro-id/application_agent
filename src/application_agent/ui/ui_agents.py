"""
Agent orchestration: cover letter, job search, LinkedIn extraction.
"""
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer
import streamlit_mermaid as stmd
import json
import os
import pandas as pd
import re
from PIL import Image
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from application_agent.ui.ui_fileops import download_pers_data, del_logs, store_data, download_tex_files

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, clear_log=True)
from application_agent.agents.job_ad_agent import JobAdAgent
from application_agent.agents.letter_agent import LetterAgent
from application_agent.agents.CVlindedin_agent import LinkedInCVagent
from application_agent.agents.jobsearchagent import JobSearchAgent
from application_agent.agents.CVreduce_agent import CVAgent
from application_agent.ui.ui_state import AppState
from application_agent.tex_generator.my_doc import MyDocument


class AgentManager:
    """
    Manages agent orchestration for cover letter generation, job search, and LinkedIn CV extraction in the Streamlit UI.
    """

    def __init__(self, app_state: AppState):
        """
        Initialize the AgentManager with the application state.

        Args:
            app_state (AppState): The application state object.
        """
        self.app_state = app_state

    def get_options(self):
        """
        Get the available agent options for the sidebar menu.

        Returns:
            dict: Mapping of page names to their corresponding functions.
        """
        page_names_to_funcs = {
            "Cover letter agent": self.cover_letter_agent,
            "Job search agent": self.job_search_agent
        }
        if "LINKEDINCOOKIE" in os.environ and os.getenv("LINKEDINCOOKIE") != "":
            page_names_to_funcs["LinkedIn CV extraction"] = self.linkedin_cv_extraction
        return page_names_to_funcs

    def __call__(self):
        """
        Render the sidebar and main UI for agent selection and execution.
        """
        st.sidebar.markdown("Reload cv data from user")
        if st.sidebar.button("Reload CV Data", key="reload_cv_data"):
            cv_file = f"personal_data/{self.app_state.user}/cv.json"
            self.app_state.cv_data.load_from_json(cv_file)
            st.session_state["cv_data"] = self.app_state.cv_data
        options = self.get_options()
        choice = st.sidebar.selectbox("Choose an option", list(options.keys()), key="user_mgmt_options")
        if choice in options:
            return options[choice]()
        else:
            st.warning("Invalid option selected.")
    def job_search_agent(self):
        """Job search agent to find job listings based on user input."""
        st.markdown("## Job search agent")
        with st.expander("Show explanation", expanded=False):
            with open("docu/jobsearch.md", 'r') as f:
                docu = f.read()
            st.markdown(docu)
        job_search_input = st.text_area("Job search input", value="Looking for a data scientist position in Stuttgart Germany with a focus on machine learning and AI.")
        if st.button("Start job search"):
            job_search_agent = JobSearchAgent()
            my_bar = st.progress(0, text="searching ...")
            self.show_current_agents_graph("Job search agent")
            end_state = job_search_agent(job_search_input)
            my_bar.empty()
            if "token_df" in end_state:
                if isinstance(end_state['token_df'], pd.DataFrame):
                    if "jobsearch_token_df" in st.session_state:
                        st.session_state["jobsearch_token_df"] = pd.concat([st.session_state["jobsearch_token_df"], end_state['token_df']], ignore_index=True)
                    else:
                        st.session_state["jobsearch_token_df"] = end_state['token_df']
            if end_state.get("is_valid"):
                st.success("The input was valid.")
            else:
                st.error(f"The input was not valid. Reason: {end_state.get('reason', 'No reason provided')}")  
            if "search_results" in end_state and end_state["search_results"] is not None:
                df = end_state["search_results"]
                try:
                    # df_to_show = df[["beruf", "titel", "refnr", "arbeitsort", "arbeitgeber", "aktuelleVeroeffentlichungsdatum", "modifikationsTimestamp", "eintrittsdatum", "kundennummerHash"]]
                    df_to_show = df[["titel", "arbeitgeber", "arbeitsort.ort", "beruf","aktuelleVeroeffentlichungsdatum", "modifikationsTimestamp"]]
                    st.write(f"### Found {df.shape[0]} job listings:")
                    st.dataframe(df_to_show)
                except Exception as e:
                    st.error(f"Error displaying job listings: {e}")
    def cover_letter_agent(self):
        """Generate a cover letter using the agent and user data."""
        with st.expander("Show explanation", expanded=False):
            which_to_explain = st.selectbox("Which topic do you want to explain?", ["Ad extraction", "Letter generation"], key="explanation_toggle")
            if which_to_explain == "Letter generation":
                with open("docu/letter.md", 'r') as f:
                    docu = f.read()
            else:
                with open("docu/ad.md", 'r') as f:
                    docu = f.read()
            st.markdown(docu)
        if "resume_with_user_input" in st.session_state:
            self.show_cover_letter()
            st.markdown("## Regenerate the paragraphs based on feedback")
            st.markdown("Type `quit` or `exit` to stop the feedback loop.")
            user_prompt = self.feed_back_chat(st.session_state["messages"])
            if user_prompt is not None:
                my_bar = st.progress(0, text="responding ...")
                self.show_current_agents_graph("Cover letter generation")
                response = st.session_state["resume_with_user_input"](user_prompt, progress_bar=my_bar)
                if 'resume_with_user_input' in response:
                    st.session_state["messages"] = response['messages']
                    st.session_state["resume_with_user_input"] = response['resume_with_user_input']
                    st.rerun()
                else:
                    st.session_state.pop("resume_with_user_input")
                    st.session_state.pop("messages")
                    if "token_df" in response:
                        if isinstance(response['token_df'], pd.DataFrame):
                            if "letter_token_df" in st.session_state:
                                st.session_state["letter_token_df"] = pd.concat([st.session_state["letter_token_df"], response['token_df']], ignore_index=True)
                            else:
                                st.session_state["letter_token_df"] = response['token_df']
                    letter_dict = {
                        "recipient": {},
                        "job_title": response["title"],
                        "text_paragraphs": response["letter_paragraphs"],
                        }
                    for key in response["letter_recipient"]:
                        letter_dict["recipient"][key] = response["letter_recipient"][key]
                    for key in response["letter_extensions"]:
                        if response["letter_extensions"][key] is not None:
                            letter_dict[key] = response["letter_extensions"][key]
                    st.session_state["letter_dict"] = letter_dict
                    if "user_preferences" in response:
                        st.session_state["user_preferences"] = response["user_preferences"]
                        with open("personal_data/"+ self.app_state.user + "/preferences.json", 'w') as json_file:
                            json.dump(st.session_state["user_preferences"], json_file, indent=4)
                        st.rerun()
        else:            
            st.markdown("## Cover letter agent")
            agent_options = ["Job ad extraction", "CV modification", "Cover letter generation"]
            job_ad_infos = None
            if "job_ad_infos" in st.session_state:
                job_ad_infos = st.session_state["job_ad_infos"]
            elif os.path.isfile("personal_data/agent_user/job_ad_data.json"):
                with open("personal_data/agent_user/job_ad_data.json", 'r') as json_file:
                    job_ad_infos = json.load(json_file)
                    st.session_state["job_ad_infos"] = job_ad_infos   
            agents = st.pills("Choose the active agents", agent_options, key="active_agents", selection_mode="multi")
            if "Cover letter generation" in agents:
                st.session_state["advanced_par"] = st.toggle("advanced paragraph generation option", key="advanced_par_toggle", value=True)

            if "Cover letter generation" in agents and not "Job ad extraction" in agents and job_ad_infos is None:
                st.warning("You chose cover letter generation without providing job ad information. Job ad extraction agent is automatically added. Please provide a job ad URL.")
                agents.append("Job ad extraction")

            if "Job ad extraction" in agents:

                extraction_options = ["URL", "paste ad as text"]
                if "LINKEDINCOOKIE" in os.environ and os.getenv("LINKEDINCOOKIE") != "":
                    extraction_options.append("LinkedIn Job ID")

                job_ad_source = st.selectbox("Choose job ad source", options=extraction_options, key="job_ad_source")
                if job_ad_source == "paste ad as text": 
                    JobAdAgent_input = {"str_source":   st.text_area("Paste the job ad text here", key="job_ad_text", height=300, placeholder="Paste the job ad text here", disabled=False)}
                elif job_ad_source == "URL":
                    JobAdAgent_input = {"web_source":  st.text_input("Job ad URL", key="job_ad_url")}
                elif job_ad_source == "LinkedIn Job ID":
                    code = st.text_input("LinkedIn Job ID", key="job_ad_linkedin_id", placeholder="Enter LinkedIn Job ID")
                    if '/' in code:
                        if code.endswith('/'):
                            code = code[:-1]
                        code = code.split('/')[-1]
                        code = re.sub("[^0-9]", "", code)
                    JobAdAgent_input = {"linkedin_code": code}
            if job_ad_infos is not None:
                self.manual_job_ad_editing(job_ad_infos)
            job_ad_infos_complete = True
            if "Cover letter generation" in agents or "CV modification" in agents:
                for key in ["title", "summary", "language", "letter_recipient"]:
                    if job_ad_infos is None or key not in job_ad_infos or job_ad_infos[key] in [None, "", "please fill", "please_fill"]:
                        st.error(f"Key '{key}' missing in job ad information. Please check the extracted job ad data. Add infos otherwise the cover letter generation cannot be started.")
                        job_ad_infos_complete = False
            if st.button('Run Agents'):
                if "Job ad extraction" in agents:
                    agents.remove("Job ad extraction")                  
                    my_bar = st.progress(0, text="Extracting job ad...")
                    self.show_current_agents_graph("Job ad extraction")
                    job_agent = JobAdAgent()
                    response = job_agent(JobAdAgent_input, my_bar)
                    if "token_df" in response:
                        if isinstance(response['token_df'], pd.DataFrame):
                            if "ad_token_df" in st.session_state:
                                st.session_state["ad_token_df"] = pd.concat([st.session_state["ad_token_df"], response['token_df']], ignore_index=True)
                            else:
                                st.session_state["ad_token_df"] = response['token_df']
                    my_bar.empty()

                    if response["is_real_job_ad"]:
                        job_ad_infos = response["job_ad"].get_job_ad_as_dict()
                        st.session_state["job_ad_infos"] = job_ad_infos
                        if len(agents) > 0:
                            job_ad_infos_complete = True
                            for key in ["title", "summary", "language", "letter_recipient"]:
                                if key not in job_ad_infos or job_ad_infos[key] in [None, "", "please fill", "please_fill"]:
                                    st.error(f"Key '{key}' missing in job ad information. Please check the extracted job ad data. Add infos otherwise the cover letter generation cannot be started.")
                                    job_ad_infos_complete = False

                            st.session_state["continue_agents"] = True
                        st.rerun()
                    else:
                        st.error("The extracted job ad is not valid.")
                        st.rerun()
                if "CV modification" in agents and job_ad_infos_complete:
                    self.cv_modification_agent_run(job_ad_infos)
                    agents.remove("CV modification")
                    st.rerun()
                if "Cover letter generation" in agents and job_ad_infos_complete:
                    self.cover_letter_agent_run(job_ad_infos)
                    agents.remove("Cover letter generation")
                    st.rerun()
            if "continue_agents" in st.session_state  and st.session_state["continue_agents"]:
                job_ad_infos = st.session_state["job_ad_infos"]
                if "CV modification" in agents:
                    self.cv_modification_agent_run(job_ad_infos)
                    agents.remove("CV modification")
                    if len(agents) > 0:
                        st.session_state["continue_agents"] = True
                    else:
                        st.session_state["continue_agents"] = False
                    st.rerun()
                self.cover_letter_agent_run(job_ad_infos)
                st.session_state["continue_agents"] = False
                st.rerun()
            if "letter_dict" in st.session_state:
                self.manual_letter(st.session_state["letter_dict"])
            self.show_cover_letter()
    def cv_modification_agent_run(self, job_ad_infos):
        my_bar = st.progress(0, text="Starting CV modification agent...")
        self.show_current_agents_graph("CV modification")
        cv_agent = CVAgent()
        response = cv_agent(
            job_ad_infos["title"],
            job_ad_infos["summary"],
            job_ad_infos["language"],
            self.app_state.cv_data.return_as_dict(),
            progress_bar=my_bar
        )
        if "token_df" in response:
            if isinstance(response['token_df'], pd.DataFrame):
                if "cv_token_df" in st.session_state:
                    st.session_state["cv_token_df"] = pd.concat([st.session_state["cv_token_df"], response['token_df']], ignore_index=True)
                else:
                    st.session_state["cv_token_df"] = response['token_df']
        self.app_state.cv_data.new_chrono_from_list(response.get("education_list", []) + response.get("experience_list", []))
        self.app_state.cv_data.load_projects_from_list(response.get("projects", []))
        st.session_state["cv_data"] = self.app_state.cv_data
        from application_agent.ui.ui_cv import CVManager
        cv_manager = CVManager(self.app_state)      
        cv_manager.generate_cv_and_view()
        store_data(self.app_state, False)
    def cover_letter_agent_run(self, job_ad_infos):
        my_bar = st.progress(0, text="Starting cover letter agent...")
        self.show_current_agents_graph("Cover letter generation")
        if st.session_state["advanced_par"]:
            self.app_state.cv_data.convert_to_chromadb()
        if "user_preferences" in st.session_state:
            user_preferences = st.session_state["user_preferences"]
        else:
            user_preferences = None
        letter_agent = LetterAgent()
        response = letter_agent(
            job_ad_infos["title"],
            job_ad_infos["summary"],
            job_ad_infos["language"],
            job_ad_infos["letter_recipient"],
            self.app_state.cv_data,
            st.session_state["advanced_par"],
            user_preferences,
            progress_bar=my_bar
        )
        if 'resume_with_user_input' in response:
            st.session_state["resume_with_user_input"] = response['resume_with_user_input']
            st.session_state["messages"] = response['messages']
    def show_cover_letter(self):
        with st.expander("View cover letter", expanded=True):
            letter_file = r"tex_output/cover_letter.pdf"
            if os.path.isfile(letter_file):
                pdf_viewer(letter_file)
                with open(letter_file, "rb") as pdf_file:
                    PDFbyte = pdf_file.read()
                st.download_button("Download Cover Letter", PDFbyte, file_name="cover_letter.pdf", mime='application/pdf', icon=":material/download:")
            download_tex_files()
    def manual_job_ad_editing(self, job_ad_infos):
        """Allow manual editing of job ad information extracted by the agent.

        Args:
            job_ad_infos (dict): The job ad information to edit.
        """
        with st.expander("Job ad content for reviewing and manual editing", expanded=False):
            job_ad_infos = {
                "title": st.text_input("Title", value=job_ad_infos["title"] if "title" in job_ad_infos else "", key="title"),
                "summary": {
                    "tasks": st.text_area("tasks", value=job_ad_infos["summary"]["tasks"] if "tasks" in job_ad_infos["summary"] else "", key="tasks"),
                    "requirements_qualifications": st.text_area("requirements_qualifications", value=job_ad_infos["summary"]["requirements_qualifications"] if "requirements_qualifications" in job_ad_infos["summary"] else "", key="requirements_qualifications")

                },
                "language" : st.text_input("Language", value=job_ad_infos["language"] if "language" in job_ad_infos else "", key="language"),
                "letter_recipient" : {
                    "contact_person_name": st.text_input("Name Contact person", value=job_ad_infos["letter_recipient"]["contact_person_name"] if "letter_recipient" in job_ad_infos and "contact_person_name" in job_ad_infos["letter_recipient"] else "", key="letter_recipient_name"),
                    "company_name": st.text_input("Company", value=job_ad_infos["letter_recipient"]["company_name"] if "letter_recipient" in job_ad_infos and "company_name" in job_ad_infos["letter_recipient"] else "", key="letter_recipient_company"),
                    "address": st.text_area("Address", value="\n".join(job_ad_infos["letter_recipient"]["address"]) if "letter_recipient" in job_ad_infos and "address" in job_ad_infos["letter_recipient"] else "", key="letter_recipient_address").split('\n'),
                }
            }
            if st.button("Submit manual change", key="submit_job_ad"):
                st.session_state["job_ad_infos"] = job_ad_infos
                with open('personal_data/agent_user/job_ad_data.json', 'w') as json_file:
                    json.dump(job_ad_infos, json_file, indent=4)   
                st.success("Job ad information updated.")
                st.rerun()
            # TODO: Implement submit
    def manual_letter(self, letter_dict):
        """Allow manual editing and regeneration of the cover letter.

        Args:
            letter_dict (dict): The dictionary containing the cover letter information.
        """
        with st.expander("Cover letter content for manual editing", expanded=False):

            with st.expander("Signature for cover letter", expanded=False):
                signature_file = st.file_uploader("(Optional) Upload a jpeg/png file with your signature for the cover letter closing", type=["jpg", "jpeg", "png"], accept_multiple_files=False)
                if signature_file is not None:
                    signature_image = Image.open(signature_file)
                    signature_image.save("tex_output/signature.png")
                if st.button("delete signature"):
                    if os.path.exists("tex_output/signature.png"):
                        os.remove("tex_output/signature.png")
                        st.success("Signature deleted.")
                    else:
                        st.warning("No signature found.")
      
            
            if  "address" in letter_dict["recipient"]:
                address_area = ""
                for i, line in enumerate(letter_dict["recipient"]["address"]):
                    if i>0:
                        address_area += "\n"
                    address_area += line
            else:
                address_area = ""

            if "text_paragraphs" in letter_dict:
                paragraphs_area = ""
                for i, line in enumerate(letter_dict["text_paragraphs"]):
                    if i>0:
                        paragraphs_area += "\n\n"
                    paragraphs_area += line
            else:
                paragraphs_area = ""           

            manuell_letter_dict = {
                "recipient": {
                    "company_name": "",
                    "contact_person_name": "",                    
                    "address": []
                    } if not "recipient" in letter_dict else {
                        "company_name": st.text_input("Company name", value=letter_dict["recipient"]["company_name"] if "company_name" in letter_dict["recipient"] else "", key="company_name"),
                        "contact_person_name": st.text_input("Contact person name", value=letter_dict["recipient"]["contact_person_name"] if "contact_person_name" in letter_dict["recipient"] else "", key="contact_person_name"),
                        "address": st.text_area("address", value= address_area, placeholder=address_area, key="address").split('\n'),
                    },
                "job_title": st.text_input("Job title", value=letter_dict["job_title"] if "job_title" in letter_dict else "", key="job_title"),
                "subject_line": st.text_input("Subject line", value=letter_dict["subject_line"] if "subject_line" in letter_dict else "", key="subject_line"),
                "text_paragraphs": st.text_area("Text paragraphs", value= paragraphs_area, placeholder=paragraphs_area, key="text_paragraphs").split('\n\n'),
                "opening_phrase": st.text_input("Opening phrase", value=letter_dict["opening_phrase"] if "opening_phrase" in letter_dict else "", key="opening_phrase"),
                "closing_phrase": st.text_input("Closing phrase", value=letter_dict["closing_phrase"] if "closing_phrase" in letter_dict else "", key="closing_phrase"),
            }

            st.markdown("## Change document style")
            self.app_state.cv_style = st.selectbox("Select document style", ["classic", "banking", "casual", "oldstyle", "fancy"],key="cv_style_select")
            self.app_state.cv_color = st.selectbox("Select document color", ["blue", "green", "grey", "red"], key="cv_color_select")

            st.session_state["cv_style"] = self.app_state.cv_style
            st.session_state["cv_color"] = self.app_state.cv_color

            attach_CV = st.toggle("Attach CV", key="attach_cv", value=False)

            if st.button("Submit manual change and regenerate cover letter"):

                if manuell_letter_dict["subject_line"] == "":
                    manuell_letter_dict.pop("subject_line")
                with open('personal_data/agent_user/letter.json', 'w') as json_file:
                    json.dump(manuell_letter_dict, json_file, indent=4)   

                # Document
                cv_style = st.session_state["cv_style"]
                cv_color = st.session_state["cv_color"]
                doc = MyDocument(personal_dict=self.app_state.user_info, style=cv_style, color=cv_color)      
                if attach_CV:     
                    CV_dict = {
                        "anit_chrono_lines_edu": self.app_state.cv_data.get_tex_education_anti_chron(),
                        "anit_chrono_lines_expi": self.app_state.cv_data.get_tex_expirience_anti_chron(),
                        "languages": self.app_state.cv_data.languages,
                        "skills": self.app_state.cv_data.skills_df,
                        "projects": self.app_state.cv_data.return_projects_as_tex()
                    }
                    doc.make_multi_doc({"cover_letter": manuell_letter_dict, "CV": CV_dict})
                else:
                    doc.make_cover_letter(manuell_letter_dict)
            return self.app_state
    def feed_back_chat(self, messages):
        """Provide feedback to the chat based on user input.
        Args:
            messages (list): List of messages to send as feedback.
        """
        with st.expander("Feedback to letter chat", expanded=True):
            for message in messages:
                if isinstance(message, AIMessage):
                    with st.chat_message("assistant"):
                        st.markdown(message.content)
                elif isinstance(message, HumanMessage):
                    with st.chat_message("user"):
                        st.markdown(message.content)
            if prompt := st.chat_input("type here"):
                # Add user message to chat history
                with st.chat_message("user"):
                    st.markdown(prompt)
                return prompt
    def linkedin_cv_extraction(self):
        """Extract CV information from LinkedIn."""
        st.markdown("## LinkedIn CV extraction")
        with st.expander("Show explanation", expanded=False):
            with open("docu/linked.md", 'r') as f:
                docu = f.read()
            st.markdown(docu)
        linkedin_profile_url = st.text_input("LinkedIn Profile URL", value="https://www.linkedin.com/in/robin-iding-19a665199/")
        if st.button("Extract CV from LinkedIn"):
            linkedin_agent = LinkedInCVagent()
            my_bar = st.progress(0, text="extracting ...")
            self.show_current_agents_graph("LinkedIn CV extraction")
            end_state = linkedin_agent(linkedin_profile_url, progress_bar=my_bar)
            my_bar.empty()
            if "token_df" in end_state:
                if isinstance(end_state['token_df'], pd.DataFrame):
                    if "linkedin_token_df" in st.session_state:
                        st.session_state["linkedin_token_df"] = pd.concat([st.session_state["linkedin_token_df"], end_state['token_df']], ignore_index=True)
                    else:
                        st.session_state["linkedin_token_df"] = end_state['token_df']
            temp_chrono_list = []
            if "educations" in end_state:
                temp_chrono_list.extend(end_state['educations'])
            if "experiences" in end_state:
                temp_chrono_list.extend(end_state['experiences'])

            if temp_chrono_list:
                self.app_state.cv_data.new_chrono_from_list(temp_chrono_list)
                st.session_state["cv_data"] = self.app_state.cv_data
                store_data(self.app_state, False)
        from application_agent.ui.ui_cv import CVManager
        cv_manager = CVManager(self.app_state)      
        cv_manager.generate_cv_and_view()
        return self.app_state
    def show_current_agents_graph(self, the_agent: str):
        """Display the current agent's workflow graph."""
        st.markdown("### Current agent workflow")
        if the_agent == "Job ad extraction":
            with open('docu/job_ad_agent_graph.mmd', 'r') as f:
                code = f.read()
            stmd.st_mermaid(code, show_controls=False, pan=False, zoom=False)
        elif the_agent == "Cover letter generation":
            with open('docu/letter_agent_graph.mmd', 'r') as f:
                code = f.read()
            stmd.st_mermaid(code, show_controls=False, pan=False, zoom=False)
        elif the_agent == "LinkedIn CV extraction":
            with open('docu/linkedInCV_agent.mmd', 'r') as f:
                code = f.read()
            stmd.st_mermaid(code, show_controls=False, pan=False, zoom=False)
        elif the_agent == "Job search agent":
            with open('docu/job_search_agent_graph.mmd', 'r') as f:
                code = f.read()
            stmd.st_mermaid(code, show_controls=False, pan=False, zoom=False)
