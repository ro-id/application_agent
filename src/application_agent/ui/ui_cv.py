"""
CV editing, style, language, skills, projects, chronological items.
"""
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer
import os
from PIL import Image
import json
import datetime


from application_agent.cv_data_handler.cv_data_handler import CvData
from application_agent.tex_generator.my_doc import MyDocument

from application_agent.ui.ui_state import AppState
from application_agent.ui.ui_utils import prep_describtion_for_dict, prep_for_describtion_field
from application_agent.ui.ui_fileops import download_pers_data, del_logs, store_data, download_tex_files

from src.application_agent.logger.my_logger import MY_LOGGER


log_this = MY_LOGGER(__name__, clear_log=False)

class CVManager:
    """
    Manages CV editing, style, language, skills, projects, and chronological items in the Streamlit UI.
    """

    def __init__(self, app_state: AppState):
        """
        Initialize the CVManager with the application state.

        Args:
            app_state (AppState): Instance of AppState for managing application state.
        """
        self.app_state = app_state
    def get_options(self):
        page_names_to_funcs = {
                    "CV style (Change)": self.change_cv_style,
                    "Upload data": self.load_data_from_files,
                    "Chrono item (Change or Add)": self.change_add_chronological,
                    "Project (Change or Add)": self.change_add_project,
                    "Skill (Change or Add)": self.change_add_skill,                
                    "Languages (Change or Add)": self.change_add_language
                }
        return page_names_to_funcs
    def __call__(self):
        page_names_to_funcs = self.get_options()
        tool_name = st.sidebar.selectbox("Choose a tool", page_names_to_funcs.keys(), key="tool_select")
        self.app_state = page_names_to_funcs[tool_name]()
        switch_temp_data = st.sidebar.toggle("User storage")
        st.sidebar.markdown("store to temp or permanent user")
        if st.sidebar.button("Store Changes"):
            store_data(self.app_state, switch_temp_data)
        return self.app_state
    def change_cv_style(self):
        """Change the style and color of the CV, and manage profile picture."""
        st.markdown("## Change CV style")
        self.app_state.cv_style = st.selectbox("Select CV style", ["classic", "banking", "casual", "oldstyle", "fancy"],key="cv_style_select")
        self.app_state.cv_color = st.selectbox("Select CV color", ["blue", "green", "grey", "red"], key="cv_color_select")        
        st.session_state["cv_style"] = self.app_state.cv_style
        st.session_state["cv_color"] = self.app_state.cv_color
        profile_picture = st.file_uploader("(Optional) Upload a jpeg/png file with your picture for the CV", type=["jpg", "jpeg", "png"], accept_multiple_files=False)
        if profile_picture is not None:
            signature_image = Image.open(profile_picture)
            signature_image.save("tex_output/profile_picture.png")
        if st.button("Delete picture", key="delete_picture"):
            if os.path.exists("tex_output/profile_picture.png"):
                os.remove("tex_output/profile_picture.png")
                st.success("Profile picture deleted.")
            else:
                st.warning("No profile picture found.")
        if st.button("Show CV"):
            self.generate_cv_and_view()
        return self.app_state
    def change_add_project(self):
        """Change or add a project to the CV."""
        temp = self.app_state.cv_data.return_projects_as_dict()
        temp.append( {
            "name": "Add new project",
            "short_description": "please fill",
            "long_description": ["please fill"]
        })
        temp =  {project["name"].replace(" ", "_"): project for project in temp}
        project_dict_name = st.selectbox("Select a project to change", temp.keys() , key="change_project_select")
        project_dict = temp[project_dict_name]
        if not project_dict is None:
            project_dict = self.project_data(project_dict)
            if not project_dict is None:
                temp.pop(project_dict_name)
                if "delete" in project_dict and project_dict["delete"]:
                    log_this(f"deleting project {project_dict['name']}")
                    # Remove the skill from the DataFrame
                    self.app_state.cv_data.load_projects_from_list(list(temp.values()))
                    st.session_state["cv_data"] = self.app_state.cv_data
                else:
                    temp = list(temp.values())
                    temp.append(project_dict)
                    self.app_state.cv_data.load_projects_from_list(temp)
                    st.session_state["cv_data"] = self.app_state.cv_data
        self.generate_cv_and_view()
        return self.app_state
    def project_data(self, project_dict):
        """Edit or delete a project, and update its details from user input.
        Args:
            project_dict (dict): Project data to edit.
        Returns:
            dict: Updated project data or delete signal.
        """
        project_dict_old = project_dict
        text = prep_for_describtion_field(project_dict_old['long_description'])
        project_name = st.text_input("Project name", value=project_dict_old["name"], key="project_name"+project_dict_old["name"]).replace('please fill','')
        short_description = st.text_area("Project short summery", value=project_dict_old["short_description"], placeholder=project_dict_old["short_description"], key="short_description"+project_dict_old["name"]).replace('please fill','').replace('\n',' ')
        project_long_description = st.text_area("Project description bulletpionts, to go deep write `item_intend` at the start of a new line", value=text, placeholder=text, key="long_description"+project_dict_old["name"]).replace('please fill','')        
        project_long_description = prep_describtion_for_dict(project_long_description)
        if st.button("submit", key="submit_project_"+project_dict_old["name"]):
            if project_dict == "" or project_name == "please fill":
                project_name = project_dict_old["name"]
            return {
                "name": project_name,
                "short_description" : short_description,
                "long_description": project_long_description
            }
        if project_dict_old["name"] != "please fill" and project_dict_old["name"] != "":
            if st.button("delete name", key="delete_name_"+project_dict_old["name"]):
                return {"delete": True, "name": project_dict_old["name"]}
    def change_add_skill(self):
        """Change or add a skill to the CV."""
        temp = self.app_state.cv_data.skills_df.to_dict(orient='records')
        temp.append( {
            "skill": "Add new skill",
            "level_str": "please fill",
            "level_num": 2,
            "group": "please fill"
        })
        skill_dict = st.selectbox("Select a skill to change", temp , format_func=lambda x: x["skill"], key="change_skill_select")
        if not skill_dict is None:
            skill_dict = self.skill_data(skill_dict)
            if not skill_dict is None:
                if "delete" in skill_dict and skill_dict["delete"]:
                    log_this(f"deleting skill {skill_dict['skill']}")
                    # Remove the skill from the DataFrame
                    self.app_state.cv_data.skills_df = self.app_state.cv_data.skills_df[self.app_state.cv_data.skills_df["skill"] != skill_dict["skill"]]
                    st.session_state["cv_data"] = self.app_state.cv_data
                else:
                    self.app_state.cv_data.skills_df = self.app_state.cv_data.skills_df[self.app_state.cv_data.skills_df["skill"] != skill_dict["skill"]]
                    self.app_state.cv_data.add_skill(skill_dict["skill"], skill_dict["level_str"], skill_dict["level_num"], skill_dict["group"])
                    st.session_state["cv_data"] = self.app_state.cv_data
        self.generate_cv_and_view()
        return self.app_state
    def skill_data(self, skill_dict):
        """Edit or delete a skill, and update its details from user input.
        Args:
            skill_dict (dict): Skill data to edit.
        Returns:
            dict: Updated skill data or delete signal.
        """
        skill_dict_old = skill_dict
        skill_dict_old["skill"] = skill_dict_old["skill"].replace("Add new skill",'please fill')
        skill_name = st.text_input("Skill name", value=skill_dict_old["skill"], key="skill_name"+skill_dict_old["skill"]).replace('please fill','')
        skill_group = st.text_input("Skill group", value=skill_dict_old["group"], key="skill_group"+skill_dict_old["group"]).replace('please fill','')
        skill_level_num = st.slider("Skill level", min_value=1, max_value=5, value=skill_dict_old["level_num"], key="skill_level_num_"+skill_dict_old["skill"])
        skill_level_str = st.text_input("Skill level string", value=skill_dict_old["level_str"], key="level_str"+skill_dict_old["skill"]).replace('please fill','')
        if st.button("submit", key="submit_skill_"+skill_dict_old["skill"]):
            if skill_name == "" or skill_name == "please fill":
                skill_name = skill_dict_old["skill"]
            return {
            "skill": skill_name,
            "level_str": skill_level_str,
            "level_num": skill_level_num,
            "group": skill_group
        }
        if skill_dict_old["skill"] != "please fill" and skill_dict_old["skill"] != "":
            if st.button("delete skill", key="delete_skill_"+skill_dict_old["skill"]):
                return {"delete": True, "skill": skill_dict_old["skill"]}
    def change_add_language(self):
        """Change or add a language to the CV."""
        temp = self.app_state.cv_data.languages
        temp =  {language["language"].replace(" ", "_"): language for language in temp}
        temp["Add_new_language"] = {
            "language": "please fill",
            "level_str": "please fill",
            "level_num": 1
        }
        language_dict_name = st.selectbox("Select a language to change", temp.keys() , key="change_language_select")
        language_dict = temp[language_dict_name]
        if not language_dict is None:
            language_dict = self.language_data(language_dict)
            if not language_dict is None:
                if "delete" in language_dict:
                    temp.pop("Add_new_language")
                    temp.pop(language_dict_name)
                    self.app_state.cv_data.languages = list(temp.values())
                    st.session_state["cv_data"] = self.app_state.cv_data
                else:
                    temp.pop("Add_new_language")
                    temp[language_dict_name] = language_dict
                    self.app_state.cv_data.languages = list(temp.values())
                    st.session_state["cv_data"] = self.app_state.cv_data
        self.generate_cv_and_view()
        return self.app_state
    def language_data(self, language_dict):
        """Edit or delete a language, and update its details from user input.
        Args:
            language_dict (dict): Language data to edit.
        Returns:
            dict: Updated language data or delete signal.
        """
        language_dict_old = language_dict
        language_dict_old["language"] = language_dict_old["language"].replace("Add new language",'please fill')
        language_name = st.text_input("Language name", value=language_dict_old["language"], key="language_name"+language_dict_old["language"]).replace('please fill','')
        language_level_num = st.slider("Language level", min_value=1, max_value=5, value=language_dict_old["level_num"], key="language_level_num_"+language_dict_old["language"])
        language_level_str = st.text_input("Language level string", value=language_dict_old["level_str"], key="language_level_str"+language_dict_old["language"]).replace('please fill','')

        if st.button("submit", key="submit_language_"+language_dict_old["language"]):
            if language_name == "" or language_name == "please fill":
                language_name = language_dict_old["language"]
            return {
            "language": language_name,
            "level_str": language_level_str,
            "level_num": language_level_num
        }
        if language_dict_old["language"] != "please fill" and language_dict_old["language"] != "":
            if st.button("delete language", key="delete_language_"+language_dict_old["language"]):
                return {"delete": True, "language": language_dict_old["language"]}
    def change_add_chronological(self):
        """Change or add a chronological CV item (education/experience)."""
        st.markdown("## Change or add chronological CV items")
        cv_chron = {}
        for chron_item in self.app_state.cv_data.return_as_dict()["chrono_items"]:
            key_string = ""
            key_string += chron_item["type"].replace(" ", "_")
            key_string += "_"
            key_string += chron_item["years"][0].replace(".", "_")
            key_string += "_"
            key_string += chron_item["years"][1].replace(".", "_")
            key_string += "_"
            key_string += chron_item["degree_or_job_title"].replace(" ", "_")
            cv_chron[key_string] = chron_item
        cv_chron["Add_new_chronological_item"] = {
            "type": "experience",
            "years": ["05.1996", "05.1996"],
            "degree_or_job_title": "please fill",
            "institution_or_employer": "please fill",
            "city": "please fill",
            "grade": "please fill",
            "description": ["please fill"]
        }
        chron_dict_name = st.selectbox("Select a chronological item to change", cv_chron.keys() , key="change_chronological_select")
        chron_dict = cv_chron[chron_dict_name]
        if not chron_dict is None:
            chron_item = self.chronoligical_data(chron_dict)
            if not chron_item is None:
                cv_chron.pop("Add_new_chronological_item")
                cv_chron.pop(chron_dict_name)
                cv_chron_list = list(cv_chron.values())   
                if "delete" in chron_item and chron_item["delete"]:
                    log_this(f"deleting chronological item {chron_dict_name}")
                else:
                    cv_chron_list.append(chron_item)

                self.app_state.cv_data.new_chrono_from_list(cv_chron_list)
                st.session_state["cv_data"] = self.app_state.cv_data
        if st.button("Show CV", key="show_cv_button_inchangechron"):
            self.generate_cv_and_view()
        return self.app_state
    def chronoligical_data(self, chron_item):
        """Edit or delete a chronological CV item, and update its details from user input.
        Args:
            chron_item (dict): Chronological item data to edit.
        Returns:
            dict: Updated chronological item data or delete signal.
        """
        options = ["education", "experience"]
        del_item = None
        new_items = {}
        for cv_item in chron_item:        
            key = cv_item
            if cv_item == "type":
                new_value = st.pills("Type of chronological CV item", options, default=chron_item[cv_item], key=key)
            elif cv_item == "years":    
                start_date = st.date_input("start date", format="DD.MM.YYYY", value=  datetime.datetime.strptime(chron_item[cv_item][0], '%m.%Y').date(), key=key+'_start', min_value=datetime.date(1000, 1, 1), max_value=datetime.date(2100, 12, 31))
                end_date = st.date_input("end date", format="DD.MM.YYYY", value=  datetime.datetime.strptime("28."+chron_item[cv_item][1], '%d.%m.%Y').date(), key= key+'_end', min_value=datetime.date(1000, 1, 1), max_value=datetime.date(2100, 12, 31))
                start_str = str(start_date).replace("-", ".")
                start_str = start_str[8:] + "." + start_str[5:7] + "." + start_str[0:4]           
                end_str = str(end_date).replace("-", ".")
                end_str = end_str[8:] + "." + end_str[5:7] + "." + end_str[0:4] 
                new_value = [start_str, end_str]
            elif cv_item == "description":
                text = prep_for_describtion_field(chron_item[cv_item])
                describtion = st.text_area("Describtion as fulltext or newline will do a bullet point, to go deep write `item_intend`", placeholder=text, value=text, key=key)
                if not describtion is None:
                    describtion = prep_describtion_for_dict(describtion)
                    new_value = describtion
                else:
                    new_value = chron_item[cv_item]
            else:
                new_value = st.text_input(label= cv_item.replace("_"," "), value=chron_item[cv_item], key=key)
            new_items[cv_item] = new_value
        if st.button("submit", key=chron_item):
            return new_items
        if st.button("delete item", key=key+"_del"):
            log_this(f"deleting chronological item {chron_item}")
            return {"delete": True, "name": chron_item["degree_or_job_title"] + "_" + chron_item["years"][0] + "_" + chron_item["years"][1]}
    def load_data_from_files(self):
        st.markdown("## Load data from files drop files cv.json and info.json from presvious downloads here")
        files = st.file_uploader("Upload JSON files with CV data persona data", type=["json"], accept_multiple_files=True)
        for file in files:
            if file.name == "cv.json":
                try:
                    cv_dict = json.load(file)
                    self.app_state.cv_data = CvData()
                    self.app_state.cv_data.load_from_dict(cv_dict)
                    st.session_state["cv_data"] = self.app_state.cv_data
                    st.success("CV data loaded")
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            elif file.name == "info.json":
                try:
                    self.app_state.user_info = json.load(file)
                    st.session_state["user_info"] = self.app_state.user_info
                    st.success("personal data loaded")
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            elif file.name == "preferences.json":
                try:
                    preferences_dict = json.load(file)
                    with open("personal_data/"+ self.app_state.user +"/preferences.json", 'w') as json_file:
                        json.dump(preferences_dict, json_file, indent=4)
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            else:
                st.warning(f"file {file.name} not recognized, only cv.json and info.json are supported")
        store_data(self.app_state, switch_temp_data=True)
        if st.button("Generate and show CV", key="show_cv_button_inload"):
            self.generate_cv_and_view()
        return self.app_state
    def generate_cv_and_view(self):
        """Generate the CV and display the PDF in the web app."""
        self.generate_cv()
        # time.sleep(3.5)
        with st.expander("View CV", expanded=False):
            cv_file = r"tex_output/CV.pdf"
            if os.path.isfile(cv_file):            
                with open(cv_file, "rb") as pdf_file:
                        PDFbyte = pdf_file.read()
                st.download_button("Download CV", PDFbyte, file_name="CV.pdf", mime='application/pdf', icon=":material/download:")                
                pdf_viewer(cv_file)
            download_tex_files()
    def load_data_from_files(self):
        st.markdown("## Load data from files drop files cv.json and info.json from presvious downloads here")
        files = st.file_uploader("Upload JSON files with CV data persona data", type=["json"], accept_multiple_files=True)
        for file in files:
            if file.name == "cv.json":
                try:
                    cv_dict = json.load(file)
                    self.app_state.cv_data = CvData()
                    self.app_state.cv_data.load_from_dict(cv_dict)
                    st.session_state["cv_data"] = self.app_state.cv_data
                    st.success("CV data loaded")
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            elif file.name == "info.json":
                try:
                    self.app_state.user_info = json.load(file)
                    st.session_state["user_info"] = self.app_state.user_info
                    st.success("personal data loaded")
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            elif file.name == "preferences.json":
                try:
                    preferences_dict = json.load(file)
                    with open("personal_data/"+ self.app_state.user +"/preferences.json", 'w') as json_file:
                        json.dump(preferences_dict, json_file, indent=4)
                except Exception as e:
                    st.error(f"Error loading {file.name}: {e}")
            else:
                st.warning(f"file {file.name} not recognized, only cv.json and info.json are supported")
        store_data(self.app_state, switch_temp_data=True)
        if st.button("Generate and show CV", key="show_cv_button_inload"):
            self.generate_cv_and_view()
        return self.app_state
    def generate_cv(self):
        """Generate the CV PDF using the current user data and style."""
        # Document
        cv_style = st.session_state["cv_style"]
        cv_color = st.session_state["cv_color"]
        doc = MyDocument(personal_dict=self.app_state.user_info, style=cv_style, color=cv_color)
        try:
            doc.make_CV(
                anit_chrono_lines_edu=self.app_state.cv_data.get_tex_education_anti_chron(),
                anit_chrono_lines_expi=self.app_state.cv_data.get_tex_expirience_anti_chron(),
                languages=self.app_state.cv_data.languages,
                skills=self.app_state.cv_data.skills_df,
                projects=self.app_state.cv_data.return_projects_as_tex(),
                side_disclaimer=True
            )
        except Exception as e:
            st.error(f"Error generating CV: {e}")
            log_this(f"Error generating CV: {e}", 'error')