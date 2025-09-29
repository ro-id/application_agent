from application_agent.logger.my_logger import MY_LOGGER
import datetime
import json
import pandas as pd
import chromadb
import os
import shutil


log_this = MY_LOGGER(__name__, clear_log=True, level='debug')

class CvData():
    def __init__(self):
        """Initialize the CV_DATA object with empty attributes for education, experience, projects, languages, and skills."""
        self.chronological_education = {}
        self.chronological_experience = {}
        self.projects = []
        self.languages = []
        self.skills_df = pd.DataFrame(columns=["skill", "level_num", "level_str", "group"])

    def load_skills_from_list(self, skills_list: list) -> None:
        """Load skills from a list into the CV data as a pandas DataFrame.
        Args:
            skills_list (list): List of skills.
        """
        self.skills_df = pd.DataFrame(skills_list)

    def add_skill(self, skill_name: str, level_str: str, level_num: int, group: str) -> None:
        """Add a skill to the CV data.
        Args:
            skill_name (str): Name of the skill.
            level_str (str): Level of the skill (string).
            level_num (int): Level of the skill (numeric).
            group (str): Group of the skill.
        """
        """Add a skill to the CV data.
        Args:
            skill_name (str): Name of the skill.
            level (str): Level of the skill.
            group (str): Group of the skill.
        """
        if self.skills_df.empty:
            self.skills_df = pd.DataFrame({"skill":skill_name, "level_num":level_num, "level_str":level_str, "group":group}, index=[0])
        else:
            self.skills_df = pd.concat([self.skills_df, pd.DataFrame({"skill":skill_name, "level_num":level_num, "level_str":level_str, "group":group}, index=[0])], ignore_index=True)

    def load_languages_from_list(self, languages_list: list) -> None:
        """Load languages from a list into the CV data.
        Args:
            languages_list (list): List of languages.
        """
        """Load languages from a list into the CV data.
        Args:
            languages_list (list): List of languages.
        """
        self.languages = languages_list

    def add_language(self, language_name: str, level_str: str, level_num: int) -> None:
        """Add a language to the CV data.
        Args:
            language_name (str): Name of the language.
            level_str (str): Level of the language (string).
            level_num (int): Level of the language (numeric).
        """
        """Add a language to the CV data.
        Args:
            language_name (str): Name of the language.
            level (str): Level of the language.
        """
        if not isinstance(self.languages, list):
            self.languages = []
        self.languages.append({"language": language_name, "level_str": level_str, "level_num": level_num})

    def add_chronological(self, the_item_dict: dict) -> None:
        """Add a chronological education or experience item to the CV data.
        Args:
            the_item_dict (dict): Dictionary containing item details.
        """

        if "years" in the_item_dict and (len(the_item_dict["years"][0]) == 7 or len(the_item_dict["years"][0]) == 10):
            if len(the_item_dict["years"][0]) == 7:
                start_year = the_item_dict["years"][0][3:]
                start_month = the_item_dict["years"][0][:2]
                end_year = the_item_dict["years"][1][3:]
                end_month = the_item_dict["years"][1][:2]
            elif len(the_item_dict["years"][0]) == 10:
                start_year = the_item_dict["years"][0][6:]
                start_month = the_item_dict["years"][0][3:5]
                end_year = the_item_dict["years"][1][6:]
                end_month = the_item_dict["years"][1][3:5]
            
        else:
            from random import randrange
            the_item_dict["years"] = []
            the_item_dict["years"].append("01.0000")
            the_item_dict["years"].append("01.0001")
            year = randrange(1000, 1500)

            start_year = str(year)
            start_month = "01"
            end_year = str(year+1)
            end_month = "01"

            the_item_dict["years"][0] = start_month + "." + start_year
            the_item_dict["years"][1] = end_month + "." + end_year
            


        key = start_year + start_month

        start_date_str = start_month + r"." + start_year
        end_date_str = end_month + r"." + end_year
       


        if "city" in the_item_dict and not the_item_dict["city"] is None:
            city = the_item_dict["city"]
        else:
            city = ""
        if "grade" in the_item_dict and not the_item_dict["grade"] is None:
            grade = the_item_dict["grade"]
        else:
            grade = ""
        if ("degree_or_job_title" in the_item_dict and not the_item_dict["degree_or_job_title"] is None):
            degree_or_job_title = the_item_dict["degree_or_job_title"]
        elif ("degree" in the_item_dict and not the_item_dict["degree"] is None):
            degree_or_job_title = the_item_dict["degree"]
        elif ("job_title" in the_item_dict and not the_item_dict["job_title"] is None):
            degree_or_job_title = the_item_dict["job_title"]
        else:
            degree_or_job_title = ""
        if ("institution_or_employer" in the_item_dict and not the_item_dict["institution_or_employer"] is None):
            institution_or_employer = the_item_dict["institution_or_employer"]
        elif ("institution" in the_item_dict and not the_item_dict["institution"] is None):
            institution_or_employer = the_item_dict["institution"]
        elif ("employer" in the_item_dict and not the_item_dict["employer"] is None):
            institution_or_employer = the_item_dict["employer"]
        else:
            institution_or_employer = ""
        if "description" in the_item_dict and not the_item_dict["description"] is None:
            description = the_item_dict["description"]
        else:
            description = [""]
            

        if the_item_dict["type"] == "education" :
            self.chronological_education[key] = CV_EDUCATION(
                 start_date=start_date_str,
                 end_date=end_date_str,
                 degree=degree_or_job_title,
                 institution=institution_or_employer,
                 city=city,
                 grade=grade,
                 description=description
            )
            self.chronological_education = dict(sorted(self.chronological_education.items()))
        elif the_item_dict["type"] == "experience" :
            self.chronological_experience[key] = CV_EXPERIENCE(
                 start_date=start_date_str,
                 end_date=end_date_str,
                 job_title=degree_or_job_title,
                 employer=institution_or_employer,
                 city=city,
                 grade=grade,
                 description=description
            )
            self.chronological_experience = dict(sorted(self.chronological_experience.items()))

    def new_chrono_from_list(self, chrono_list: list) -> None:
        """Reset and add chronological items from a list.
        Args:
            chrono_list (list): List of chronological items.
        """
        self.chronological_education = {}
        self.chronological_experience = {}
        self.add_chrono_list(chrono_list)


    def add_chrono_list(self, chrono_list: list) -> None:
        """Add multiple chronological items from a list.
        Args:
            chrono_list (list): List of chronological items.
        """
        for the_item_dict in chrono_list:
            self.add_chronological(the_item_dict)

    def get_tex_education_anti_chron(self) -> list:
        """Return education items in reverse chronological order as TeX lines.
        Returns:
            list: List of TeX lines for education items.
        """
        anti_chronological_education = dict(sorted(self.chronological_education.items(), reverse=True))

        tex_lines = []

        for key in anti_chronological_education:
            tex_lines.extend(anti_chronological_education[key].return_as_tex())

        return tex_lines
    

    def get_tex_expirience_anti_chron(self) -> list:
        """Return experience items in reverse chronological order as TeX lines.
        Returns:
            list: List of TeX lines for experience items.
        """
        chronological_experience = dict(sorted(self.chronological_experience.items(), reverse=True))

        tex_lines = []

        for key in chronological_experience:
            tex_lines.extend(chronological_experience[key].return_as_tex())

        return tex_lines

    def load_from_dict(self, the_dict: dict) -> None:
        """Load CV data from a dictionary.
        Args:
            the_dict (dict): Dictionary containing CV data.
        """
        if "chrono_items" in the_dict:
            self.add_chrono_list(the_dict["chrono_items"])
        if "languages" in the_dict:
            self.load_languages_from_list(the_dict["languages"])
        if "skills" in the_dict:
            self.load_skills_from_list(the_dict["skills"])
        if "projects" in the_dict:
            self.load_projects_from_list(the_dict["projects"])

    def load_from_json(self, file_path: str) -> None:
        """Load CV data from a JSON file.
        Args:
            file_path (str): Path to the JSON file.
        """
        with open(file_path, 'r') as file:
            cv_data = json.load(file)
        self.load_from_dict(cv_data)

    def return_cv_chron_as_list(self, cv_chron_dict: dict) -> list:
        """Convert a dictionary of chronological items to a list of dictionaries.
        Args:
            cv_chron_dict (dict): Dictionary of chronological items.
        Returns:
            list: List of chronological item dictionaries.
        """
        chrono_list = []
        for key in cv_chron_dict:
            chrono_list.append(cv_chron_dict[key].return_as_dict())
        return chrono_list
    
    def return_chrono_seperate_lists(self) -> tuple[list, list]:
        """Return separate lists for education and experience chronological items.
        Returns:
            tuple: (education list, experience list)
        """
        edu_list = self.return_cv_chron_as_list(self.chronological_education)
        exp_list = self.return_cv_chron_as_list(self.chronological_experience)

        return edu_list, exp_list
    

    def return_as_dict(self) -> dict:
        """Return the CV data as a dictionary.
        Returns:
            dict: Dictionary representation of the CV data.
        """
        edu_list, exp_list = self.return_chrono_seperate_lists()

        the_dict = {
            "chrono_items" : edu_list + exp_list,
            "languages" : self.languages,
            "skills" : self.skills_df.to_dict(orient='records') ,
            "projects" : self.return_projects_as_dict(),

        }
        return the_dict

    def store_as_json(self, file_path: str) -> None:
        """Store the CV data as a JSON file.
        Args:
            file_path (str): Path to the output JSON file.
        """
        store_dict = self.return_as_dict()
        with open(file_path, 'w') as json_file:
            json.dump(store_dict, json_file, indent=4)  

    def add_project(self, project_name: str, short_description: str, long_description: str) -> None:
        """Add a project to the CV data.
        Args:
            project_name (str): Name of the project.
            short_description (str): Short description of the project.
            long_description (str): Long description of the project.
        """
        """Add a project to the CV data.

        Args:
            project_name (str): Name of the project.
            short_description (str): Short description of the project.
            long_description (str): Long description of the project.
        """
        new_project = CvProject(project_name, short_description, long_description)
        self.projects.append(new_project)

    def load_projects_from_list(self, projects_list: list) -> None:
        """Load projects from a list into the CV data.
        Args:
            projects_list (list): List of projects.
        """
        """Load projects from a list into the CV data.

        Args:
            projects_list (list): List of projects.
        """
        self.projects = []
        for project in projects_list:
            self.add_project(project['name'], project['short_description'], project['long_description'])

    def return_projects_as_dict(self) -> list:
        """Return the projects as a list of dictionaries.
        Returns:
            list: List of project dictionaries.
        """
        """Return the projects as a list of dictionaries.

        Returns:
            list: List of project dictionaries.
        """
        return [project.return_as_dict() for project in self.projects]
    
    def return_projects_as_tex(self) -> list:
        """Return the projects as a list of TeX lines.
        Returns:
            list: List of TeX lines for projects.
        """
        """Return the projects as a list of dictionaries.

        Returns:
            list: List of project dictionaries.
        """
        return [project.return_as_tex() for project in self.projects]

    def convert_to_chromadb(self) -> None:
        """Convert the CV data to a format suitable for ChromaDB."""


        chroma_client = chromadb.PersistentClient(path="personal_data/agent_user/chromadb")
        try:
            collection = chroma_client.create_collection("cv_data") 
        except Exception as e:
            collection = chroma_client.get_or_create_collection("cv_data")
            chroma_client.delete_collection(name="cv_data")
            collection = chroma_client.get_or_create_collection("cv_data")

        # switch `create_collection` to `get_or_create_collection` to avoid creating a new collection every time
        # here we want to create a new collection every time because it could be updated or changed or for different user

        

        id_number = 0
        documents = {}
        metadata = {}

        projects = self.return_projects_as_dict()
        for project in projects:
            documents["id_" + str(id_number)] = json.dumps(project)
            metadata["id_" + str(id_number)] = {
                "type": "project",
                "title": project["name"]
            }
            id_number += 1
            

        edu_list, exp_list = self.return_chrono_seperate_lists()
        chrono_list = edu_list + exp_list
        for item in chrono_list:
            documents["id_" + str(id_number)] = json.dumps(item)
            metadata["id_" + str(id_number)] = {
                "type": item["type"],
                "title": item["degree_or_job_title"]
                }
            id_number += 1

        # switch `add` to `upsert` to avoid adding the same documents every time
        collection.upsert(
            ids=list(documents.keys()),
            documents=list(documents.values()),
            metadatas=list(metadata.values())
        )

        # collection.add
        # collection.add_documents([self.return_as_dict()])
        # chroma_client.persist()

class CV_CHRONOLOGICAL_ITEM():
    def __init__(self, start_date: str, end_date: str, description: list, city: str, grade: str) -> None:
        """
        Initialize a chronological item with dates, description, city, and grade.
        Args:
            start_date (str): Start date string.
            end_date (str): End date string.
            description (list): Description list.
            city (str): City name.
            grade (str): Grade or score.
        """
        self.start_date_str = start_date  # "01.2000"
        self.end_date_str = end_date      # "01.2001"
        self.description = description
        self.city = city
        self.grade = grade

    def prep_for_tex(self) -> tuple[list, list]:
        """Prepare TeX strings for the chronological item.
        Returns:
            tuple: (front string list, back string list)
        """
        front_string_list = []
        back_string_list = []
        temp_string = r"\cventry{"
        temp_string += self.start_date_str
        temp_string += " -- "
        temp_string += self.end_date_str
        temp_string += r"}"        
        front_string_list.append(temp_string)

        temp_string = r"    {"
        temp_string += self.city
        temp_string += r"}"
        back_string_list.append(temp_string)
        temp_string = r"    {"
        temp_string += self.grade
        temp_string += r"}"
        back_string_list.append(temp_string)
        temp_string = r"    {"
        back_string_list.append(temp_string)
        back_string_list.extend(generate_tex_description(self.description))
        temp_string = r"} "
        back_string_list.append(temp_string)

        log_this(f"front {front_string_list} back {back_string_list}")

        return front_string_list, back_string_list
    

    
    

class CV_EDUCATION(CV_CHRONOLOGICAL_ITEM):
    def __init__(self, start_date: str, end_date: str, description: list, city: str, grade: str, degree: str, institution: str) -> None:
        """
        Initialize an education item with degree and institution.
        Args:
            start_date (str): Start date string.
            end_date (str): End date string.
            description (list): Description list.
            city (str): City name.
            grade (str): Grade or score.
            degree (str): Degree name.
            institution (str): Institution name.
        """
        super().__init__(start_date, end_date, description, city, grade)
        self.degree = degree
        self.institution = institution

    def return_as_tex(self) -> list:
        """Return the education item as TeX lines.
        Returns:
            list: List of TeX lines for the education item.
        """
        tex_lines = []
        front_string_list, back_string_list = self.prep_for_tex()
        tex_lines.extend(front_string_list)
        temp_string = r"    {"
        temp_string += self.degree
        temp_string += r"}"
        tex_lines.append(temp_string)
        temp_string = r"    {"
        temp_string += self.institution
        temp_string += r"}"
        tex_lines.append(temp_string)

        tex_lines.extend(back_string_list)

        return tex_lines
    
    def return_as_dict(self) -> dict:
        """Return the education item as a dictionary.
        Returns:
            dict: Dictionary representation of the education item.
        """
        return_dict = {
                "type" : "education", # education or experience 
                "years" : [self.start_date_str,self.end_date_str],
                "degree_or_job_title" : self.degree,
                "institution_or_employer" : self.institution,
                "city" : self.city,
                "grade" : self.grade,
                "description" : self.description
            }
        return return_dict



class CV_EXPERIENCE(CV_CHRONOLOGICAL_ITEM):
    def __init__(self, start_date: str, end_date: str, description: list, city: str, grade: str, job_title: str, employer: str) -> None:
        """
        Initialize an experience item with job title and employer.
        Args:
            start_date (str): Start date string.
            end_date (str): End date string.
            description (list): Description list.
            city (str): City name.
            grade (str): Grade or score.
            job_title (str): Job title.
            employer (str): Employer name.
        """
        super().__init__(start_date, end_date, description, city, grade)
        self.job_title = job_title
        self.employer = employer

    def return_as_tex(self) -> list:
        """Return the experience item as TeX lines.
        Returns:
            list: List of TeX lines for the experience item.
        """
        tex_lines = []
        front_string_list, back_string_list = self.prep_for_tex()
        tex_lines.extend(front_string_list)
        temp_string = r"    {"
        temp_string += self.job_title
        temp_string += r"}"
        tex_lines.append(temp_string)
        temp_string = r"    {"
        temp_string += self.employer
        temp_string += r"}"
        tex_lines.append(temp_string)

        tex_lines.extend(back_string_list)

        return tex_lines
    
    def return_as_dict(self) -> dict:
        """Return the experience item as a dictionary.
        Returns:
            dict: Dictionary representation of the experience item.
        """
        return_dict = {
                "type" : "experience", # education or experience 
                "years" : [self.start_date_str,self.end_date_str],
                "degree_or_job_title" : self.job_title,
                "institution_or_employer" : self.employer,
                "city" : self.city,
                "grade" : self.grade,
                "description" : self.description
            }
        return return_dict
    
class CvProject():
    def __init__(self, name: str, short_description: str, long_description: str) -> None:
        """
        Initialize a project with name and descriptions.
        Args:
            name (str): Project name.
            short_description (str): Short description.
            long_description (str): Long description.
        """
        self.name = name
        self.short_description = short_description
        self.long_description = long_description

    def return_as_dict(self) -> dict:
        """Return the project as a dictionary.
        Returns:
            dict: Dictionary representation of the project.
        """
        return {
            "name": self.name,
            "short_description": self.short_description,
            "long_description": self.long_description
        }
    
    def return_as_tex(self) -> list:
        """Return the project as TeX lines.
        Returns:
            list: List of TeX lines for the project.
        """

        tex_lines = []
        tex_lines.append(r"\cventry{}{")
        tex_lines.append(self.name)
        tex_lines.append(r"}{}{}{}{")
        tex_lines.append(self.short_description)
        tex_lines.extend(generate_tex_description(self.long_description))
        tex_lines.append(r"}")

        return tex_lines



def generate_tex_description(description: dict) -> list:
    """Generate TeX description from a dictionary or list.
    Args:
        description (dict or list): Description data.
    Returns:
        list: List of TeX lines.
    """
    temp_string = recursive_list_dict_to_tex(description)
    return temp_string


def recursive_list_dict_to_tex(elements: object) -> list:
    """Recursively convert lists and dicts to TeX lines.
    Args:
        elements (list or dict or str): Elements to convert.
    Returns:
        list: List of TeX lines.
    """
    tex_lines = []
    log_this(elements)
    if isinstance(elements, list):
        if len(elements) > 1:
            temp_string = r"    \begin{itemize}"
            tex_lines.append(temp_string)
            for element in elements:
                if isinstance(element, str): 
                    temp_string = r"       \item "
                    temp_string += str(element)
                    tex_lines.append(temp_string)
                elif isinstance(element, dict):
                    temp_string = r"       \item "
                    tex_lines.append(temp_string)                      
                    tex_lines.extend(recursive_list_dict_to_tex(element))
                
            temp_string = r"    \end{itemize}"
            tex_lines.append(temp_string)
        else:
            # temp_string = elements[0]
            # tex_lines.append(temp_string)
            if isinstance(elements[0], dict):                        
                    tex_lines.extend(recursive_list_dict_to_tex(elements[0]))
    elif isinstance(elements, dict):
                    for name in elements:
                        temp_string = name
                        tex_lines.append(name)
                        tex_lines.extend(recursive_list_dict_to_tex(elements[name]))
    elif isinstance(elements, str):
                    temp_string = elements
                    tex_lines.append(temp_string)
                    
    else:
        log_this(f"couldn't transform to text elements {elements} is not dict, list or str", 'error')
    return tex_lines