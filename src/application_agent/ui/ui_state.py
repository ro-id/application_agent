import streamlit as st
from application_agent.cv_data_handler.cv_data_handler import CvData
import os
import json

class AppState:
    """
    Manages the Streamlit session state and user/application data for the web app.
    Initializes or loads user, CV, style, color, preferences, and letter data.
    """

    def __init__(self):
        """
        Initialize the web app state, session state, and user data.
        Sets up default values or loads from disk if available.
        """
        st.set_page_config(layout="wide")
        if "authenticated" not in st.session_state:
            st.session_state["authenticated"] = False
        if "user" not in st.session_state:
            self.user = "test_user"
            st.session_state["user"] = self.user
        else:
            self.user = st.session_state["user"]
        if "user_info" not in st.session_state:
            self.user_info = {
                "firstname": "please fill",
                "familyname": "please fill",
            }
            st.session_state["user_info"] = self.user_info
        else:
            self.user_info = st.session_state["user_info"]
        if "cv_data" not in st.session_state:
            self.cv_data = CvData()
            st.session_state["cv_data"] = self.cv_data
        else:
            self.cv_data = st.session_state["cv_data"]
        if "cv_style" not in st.session_state:
            self.cv_style = "classic"
            st.session_state["cv_style"] = "classic"
        else:
            self.cv_style = st.session_state["cv_style"]
        if "cv_color" not in st.session_state:
            st.session_state["cv_color"] = "blue"
            self.cv_color = "blue"
        else:
            self.cv_color = st.session_state["cv_color"]
        if "user_preferences" not in st.session_state and os.path.isfile(f"personal_data/{self.user}/preferences.json"):
            with open(f"personal_data/{self.user}/preferences.json", 'r') as json_file:
                st.session_state["user_preferences"] = json.load(json_file)
        if "letter_dict" not in st.session_state and os.path.isfile("personal_data/agent_user/letter.json"):
            with open("personal_data/agent_user/letter.json", 'r') as json_file:
                st.session_state["letter_dict"] = json.load(json_file)