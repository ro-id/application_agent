from zipfile import ZipFile
# from io import BytesIO
import base64
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer
import streamlit_mermaid as stmd
import os.path
from os import listdir
from os.path import isfile, join
import json
import datetime
from PIL import Image
import time
import os
import pandas as pd
import toml


from langchain_core.messages import HumanMessage, SystemMessage, AIMessage


from application_agent.cv_data_handler.cv_data_handler import CvData


from application_agent.ui.ui_user import UserManager
from application_agent.ui.ui_agents import AgentManager
from application_agent.ui.ui_cv import CVManager
from application_agent.ui.ui_state import AppState
from application_agent.ui.ui_fileops import download_pers_data, del_logs, store_data, download_tex_files


from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, clear_log=True)




class MY_WEB_APP:
    """
    Main web application class for the Application Agent Streamlit UI.
    Handles authentication, user management, agent orchestration, and UI navigation.
    """

    def __init__(self):
        """
        Initialize the web app and application state.
        """
        self.app_state = AppState()

    def __call__(self):
        """
        Invoke the main menu of the web app.
        """
        self.start_page()

    def start_page(self):
        """
        Display the start page with authentication and option to switch between Intro and Main Menu.
        """
        if "authenticated" not in st.session_state or not st.session_state["authenticated"]:
            try:
                secret_pw = os.getenv('APPLICATION_AGENT_PW')
                password = st.text_input("Enter password to access the application agent:", type="password")
                if password == secret_pw:
                    st.session_state["authenticated"] = True
                    st.success("Authentication successful!")
                    st.rerun()
                else:
                    st.session_state["authenticated"] = False
                    st.error("Authentication failed. Please try again.")
            except Exception as e:
                log_this.error(f"Error retrieving secret password: {e}")
                st.session_state["authenticated"] = False
                st.error("Authentication failed due to server error. Please try again later.")
            self.intro()
        else:
            if st.sidebar.toggle("Intro / Main Menu"):
                self.main_menu()
            else:
                self.intro()

    def main_menu(self):
        """Display the main menu and handle user/tool selection."""
        if not os.path.exists('personal_data'):
            os.makedirs('personal_data')
        if not os.path.exists('personal_data/agent_user'):
            os.makedirs('personal_data/agent_user')
        subdirectories = [item for item in os.listdir('personal_data') if os.path.isdir(os.path.join('personal_data', item))]
        subdirectories.append('add user')
        subdirectories.remove("agent_user")

        user = st.sidebar.selectbox("Choose a User",  subdirectories, key = "user_select")

        if user == "add user" and user != self.app_state.user and user != "agent_user":
            user_manager = UserManager(self.app_state)
            user_manager.add_user()
        else:
            if st.session_state["user"] != self.app_state.user:
                st.session_state["user"] = self.app_state.user
            user_manager = UserManager(self.app_state)
            self.app_state = user_manager.switch_user(user, self.app_state)
            del user_manager

            interface_options = ["Intro"]
            interface_options.append("Manuell CV data editing")
            interface_options.append("Agents")
            interface_options.append("Edit personal data")

            choose_interface = st.sidebar.selectbox("Choose Interface", interface_options, key="interface_select")

            if choose_interface == "Agents":
                subdirectories = [item for item in os.listdir('personal_data') if os.path.isdir(os.path.join('personal_data', item))]
                if not "agent_user" in subdirectories :
                        os.makedirs('personal_data/agent_user')
                with open("personal_data/agent_user/info.json", 'w') as json_file:
                            json.dump(self.app_state.user_info, json_file, indent=4)                    
                cv_file = "personal_data/agent_user/cv.json"
                self.app_state.cv_data.store_as_json(cv_file)
                agent_manager = AgentManager(self.app_state)
                new_state = agent_manager()
                if not new_state is None:
                    self.app_state = new_state
            elif choose_interface == "Manuell CV data editing":
                cv_manager = CVManager(self.app_state)
                new_state = cv_manager()
                if not new_state is None:
                    self.app_state = new_state
            elif choose_interface == "Edit personal data":
                user_manager = UserManager(self.app_state)
                new_state = user_manager()
                if not new_state is None:
                    self.app_state = new_state
            elif choose_interface == "Intro":
                self.intro()

            download_pers_data(self.app_state)    
        token_cost, total_cost = self.calc_token_usage()
        if token_cost:
            st.sidebar.write("### Token Usage")
            for model, costs in token_cost.items():
                st.sidebar.write(f"#### {model}")
                st.sidebar.write(f" - Completion Tokens: {costs['completion_tokens']}")
                st.sidebar.write(f" - Prompt Tokens: {costs['prompt_tokens']}")
                st.sidebar.write(f" - Completion Cost: {costs['completion_cost']:.6f} $")
                st.sidebar.write(f" - Prompt Cost: {costs['prompt_cost']:.6f} $")
            st.sidebar.write(f"### Total Cost: {total_cost:.6f} $")
        self.show_op_badge()

    def calc_token_usage(self):
        token_cost = {}
        total_cost = 0
        for agent in ["ad_token_df", "letter_token_df", "jobsearch_token_df", "linkedin_token_df"]:
            if agent in st.session_state:
                with open('config.toml', 'r') as f:
                    config = toml.load(f)
                completion_tokens = st.session_state[agent]["completion_tokens"].sum()
                prompt_tokens = st.session_state[agent]["prompt_tokens"].sum()
                completion_cost = completion_tokens * config['llm_ad_agent']['output_cost'] / 1e6
                prompt_cost = prompt_tokens * config['llm_ad_agent']['input_cost'] / 1e6
                model = config['llm_ad_agent']['model']
                total_cost += (completion_cost + prompt_cost)
                if model in token_cost:
                    token_cost[model]["completion_tokens"] += completion_tokens
                    token_cost[model]["prompt_tokens"] += prompt_tokens
                    token_cost[model]["completion_cost"] += completion_cost
                    token_cost[model]["prompt_cost"] += prompt_cost
                else:
                    token_cost[model] = {
                        "completion_tokens": completion_tokens,
                        "prompt_tokens": prompt_tokens,
                        "completion_cost": completion_cost,
                        "prompt_cost": prompt_cost
                    }
        return token_cost, total_cost

    def show_op_badge(self):
        if os.path.exists('log_files/critical.log'):
            st.sidebar.badge("Critical caught", icon=":material/dangerous:", color="red")
        elif os.path.exists('log_files/error.log'):
            st.sidebar.badge("Error caught", icon=":material/error:", color="orange")                
        else:
            st.sidebar.badge("no errors", color="green")

        if st.sidebar.button("Delete log files", key="del_log_files"):
            del_logs()
            st.rerun()
            st.success("Log files deleted.")

        if st.sidebar.button("Download log files"):
            """Download the LaTeX source files as a ZIP archive."""
            # Create a BytesIO object to hold the ZIP file in memory
            zipObj = ZipFile("log_files.zip", "w")
            # Add multiple files to the zip
            mypath = "log_files"
            for file in listdir(mypath):
                if isfile(join(mypath, file)):
                    zipObj.write(join(mypath, file))
            # close the Zip File
            zipObj.close()
            ZipfileDotZip = "log_files.zip"

            with open(ZipfileDotZip, "rb") as f:

                bytes = f.read()
                b64 = base64.b64encode(bytes).decode()
                href = f'<a href="data:file/zip;base64,{b64}" download=\'{"log_files"}.zip\'>\
                    download logging files\
                </a>'
            st.sidebar.markdown(href, unsafe_allow_html=True)

    def intro(self):
        """Show the introduction and welcome message."""
        st.write("# Welcome to the application agent! 👋")
        # st.sidebar.success("Select a tool above.")
        with open('docu/how_to.md', 'r') as f:
            how_to = f.read()
        st.markdown(
            how_to
        )

    

    


    
              

    

    

    

    
    

    

    

    


    

    