"""
User management: add/change user, personal data.
"""
import streamlit as st

import os
import json

from application_agent.ui.ui_state import AppState
from application_agent.cv_data_handler.cv_data_handler import CvData

from application_agent.logger.my_logger import MY_LOGGER
import datetime
log_this = MY_LOGGER(__name__, clear_log=True)

class UserManager:
    """
    Manages user operations: add, switch, and update personal data in the Streamlit UI.
    """

    def __init__(self, app_state: AppState):
        """
        Initialize the UserManager with the application state.

        Args:
            app_state (AppState): The application state object.
        """
        self.app_state = app_state

    def get_options(self):
        """
        Get the available user management options for the sidebar menu.

        Returns:
            dict: Mapping of option names to their corresponding functions.
        """
        return {
            "Personal data (Change)": self.change_personal_data,
        }

    def __call__(self):
        """
        Invoke the user management menu and handle user option selection.

        Returns:
            AppState: The updated application state.
        """
        options = self.get_options()
        choice = st.sidebar.selectbox("Choose an option", list(options.keys()), key="user_mgmt_options")
        if choice in options:
            return options[choice]()
        else:
            st.error("Invalid choice. Please select a valid option.")
            return self.app_state

    def switch_user(self, user: str, incoming_app_state: AppState):
        """
        Switch to a different user and load their data into the application state.

        Args:
            user (str): The username to switch to.
            incoming_app_state (AppState): The current application state.

        Returns:
            AppState: The updated application state for the selected user.
        """
        self.app_state = incoming_app_state
        self.app_state.user = user
        if st.session_state["user"] != self.app_state.user:
            with open(f"personal_data/{self.app_state.user}/info.json", 'r') as file:
                self.app_state.user_info = json.load(file)
            st.session_state["user_info"] = self.app_state.user_info
            cv_file = f"personal_data/{self.app_state.user}/cv.json"
            if os.path.isfile(cv_file):
                self.app_state.cv_data = CvData()
                self.app_state.cv_data.load_from_json(cv_file)
                st.session_state["cv_data"] = self.app_state.cv_data
            else:
                self.app_state.cv_data = CvData()
                st.session_state["cv_data"] = self.app_state.cv_data
        return self.app_state

    def add_user(self):
        """
        Add a new user and store their personal information.
        """
        subdirectories = [item for item in os.listdir('personal_data') if os.path.isdir(os.path.join('personal_data', item))]
        subdirectories.append('add user')
        empty_personal_data = {
            "firstname": "please fill",
            "familyname": "please fill",
        }
        st.markdown("## Add new user")
        st.markdown("Either choose a user on the sidebar or fill in the personal data for the new user and press submit. Then select the new user on the left.")
        pers_data_dict = self.personnal_data(empty_personal_data)
        if pers_data_dict is not None:
            user = pers_data_dict["firstname"].lower() + "_" + pers_data_dict["familyname"].lower()
            if user not in subdirectories and user != "—" and user != "agent_user":
                os.makedirs(f'personal_data/{user}')
                st.markdown(f"now select new user on the left {user}")
                with open(f"personal_data/{user}/info.json", 'w') as json_file:
                    json.dump(pers_data_dict, json_file, indent=4)
                self.app_state.user_info = pers_data_dict
                self.app_state.user = user
                st.session_state["user"] = user
                st.session_state["user_info"] = self.app_state.user_info
            st.rerun()

    def change_personal_data(self):
        """
        Change and update the personal data of the current user.

        Returns:
            AppState: The updated application state.
        """
        pers_data_dict = self.personnal_data(self.app_state.user_info)
        if pers_data_dict is not None:
            self.app_state.user_info = pers_data_dict
            st.session_state["user_info"] = self.app_state.user_info
        return self.app_state

    def personnal_data(self, pers_data_dict_old: dict):
        """
        Collect and update personal data from user input fields.

        Args:
            pers_data_dict_old (dict): The previous personal data dictionary.

        Returns:
            dict: The updated personal data dictionary, or the old one if validation fails.
        """
        address_area = ""
        for i, line in enumerate(pers_data_dict_old.get("address", [])):
            if i > 0:
                address_area += "\n"
            address_area += line
        pers_data_dict = {
            "firstname": st.text_input("firstname", value=pers_data_dict_old.get("firstname", ""), key="firstname").replace('please fill', ''),
            "familyname": st.text_input("familyname", value=pers_data_dict_old.get("familyname", ""), key="familyname").replace('please fill', ''),
            "title": st.text_input("title", value=pers_data_dict_old.get("title", ""), key="title").replace('please fill', ''),
            "mobile": st.text_input("mobile", value=pers_data_dict_old.get("mobile", ""), key="mobile").replace('please fill', ''),
            "email": st.text_input("email", value=pers_data_dict_old.get("email", ""), key="email").replace('please fill', ''),
            "github": st.text_input("github user", value=pers_data_dict_old.get("github", ""), key="github").replace('please fill', ''),
            "address": st.text_area("address", value=address_area).replace('please fill', '\n').split('\n'),
            "linkedin_web": st.text_input("linkedin webadress", value=pers_data_dict_old.get("linkedin", {'webaddress': '', 'display_name': ''}).get("webaddress", ""), key="linkedin").replace('please fill', ''),
            "xing_web": st.text_input("xing webadress", value=pers_data_dict_old.get("xing", {'webaddress': '', 'display_name': ''}).get("webaddress", ""), key="xing").replace('please fill', ''),
            "date_of_birth": (st.date_input("date of birth", format="DD.MM.YYYY", value=datetime.datetime.strptime(pers_data_dict_old.get("date_of_birth", "01.01.2000"), '%d.%m.%Y').date(), key="date_of_birth", min_value=datetime.date(1000, 1, 1), max_value=datetime.date(2100, 12, 31))).strftime('%d.%m.%Y'),
            "place_of_birth": st.text_input("place of birth", value=pers_data_dict_old.get("place_of_birth", ""), key="place_of_birth").replace('please fill', ''),
            "nationality": st.text_input("nationality", value=pers_data_dict_old.get("nationality", ""), key="nationality").replace('please fill', ''),
        }
        if st.button("submit"):
            try:
                delete_keys = []
                for key in pers_data_dict:
                    if not pers_data_dict_old is None and (pers_data_dict[key] == '' or pers_data_dict[key] == 'please fill'): 
                        if pers_data_dict[key] == '' or pers_data_dict[key] == 'please fill':
                            if key in ["firstname", "familyname"]:
                                st.error(f"Key '{key}' is required. Please fill it in.")
                                return None
                            else:
                                delete_keys.append(key)
                        else:
                            if key in pers_data_dict_old:
                                pers_data_dict[key] = pers_data_dict_old[key]
                for key in delete_keys:
                    pers_data_dict.pop(key, None)
                if "linkedin_web" in pers_data_dict:
                    pers_data_dict["linkedin"] = {
                        "webaddress": pers_data_dict["linkedin_web"],
                        "display_name": pers_data_dict["firstname"] + " " + pers_data_dict["familyname"]
                    }
                else:
                    if "linkedin" in pers_data_dict:
                        pers_data_dict.pop("linkedin", None)
                if "xing_web" in pers_data_dict:
                    pers_data_dict["xing"] = {
                        "webaddress": pers_data_dict["xing_web"],
                        "display_name": pers_data_dict["firstname"] + " " + pers_data_dict["familyname"]
                    }
                else:
                    if "xing" in pers_data_dict:
                        pers_data_dict.pop("xing", None)
                st.success("Personal data updated.")
            except Exception as e:
                log_this(f"Error in personnal_data: {e}", level="error")
                st.error(f"An error occurred: {e}")
                return pers_data_dict_old
            return pers_data_dict
