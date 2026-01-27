from pylatex import Command, Document, Section, Subsection
from pylatex.utils import NoEscape, italic
import os
import pandas as pd
from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, clear_log=True)

class MyDocument(Document):
    def __init__(self, personal_dict:dict, language_code="en", style="classic", color="blue"):
        """Initialize the MyDocument class for generating application documents.
        Args:
            personal_dict (dict): Dictionary containing sender's personal data.
            language_code (str, optional): Language code for the document. Defaults to "en".
            style (str, optional): CV style. Defaults to "classic".
            color (str, optional): CV color. Defaults to "blue".
        """
        """Class to create application documents using `pylatex` and the `moderncv` document class.
        Args:
            personal_dict (dict): Dictionary containing person data from the sender. Including "firstname" "familyname" "title" "address" "mobile" "email" "github" "linkedin" "xing"
        """
        super().__init__(
            # default_filepath=r'tex_doc_space/cover_letter',
            documentclass="moderncv",
            document_options=["11pt", "a4paper", "sans"],
            fontenc=None,
            inputenc="utf8",
            font_size="normalsize",
            lmodern=False,
            textcomp=False,
            microtype=None,
            page_numbers=True,
            indent=None,
            # geometry_options={"scale": 0.8, "marginparsep": "1cm"},
            geometry_options=None,
            data=None
        )
        newpath = r'log_files'
        if not os.path.exists(newpath):
            os.makedirs(newpath)
        self.language = language_code
        self.preamble.append(NoEscape(r"\usepackage[scale=0.8, marginparsep=1cm]{geometry}"))
        self.preamble.append(Command("usepackage", "lmodern"))
        self.preamble.append(Command("moderncvcolor", color))
        self.preamble.append(Command("moderncvstyle", style))
        self.preamble.append(Command("usepackage", "marginnote"))
        self.preamble.append(NoEscape(r"\newcommand{\monthword}[1]{\ifcase#1\or January\or February\or March\or April\or May\or June\or July\or August\or September\or October\or November\or December\fi}"))
        self.preamble_personal_data(personal_dict)
        self.personal_data_dict = personal_dict

    def preamble_personal_data(self, personal_data_dict:dict):
        """Create the preamble section containing personal data for the document.
        Args:
            personal_data_dict (dict): Dictionary containing sender's personal data.
        """
        """Creating preamble part containing personal data.

        Args:
            personal_data_dict (dict): Dictionary containing person data from the sender. Including "firstname" "familyname" "title" "address" "mobile" "email" "github" "linkedin" "xing"
        """
        for key in personal_data_dict:
            match key:
                case "firstname":
                    self.preamble.append(Command("firstname", personal_data_dict[key]))
                case "familyname": 
                    self.preamble.append(Command("familyname", personal_data_dict[key]))
                case "title":
                    self.preamble.append(Command("title", personal_data_dict[key]))
                case "address":
                    temp_string = r"\address"
                    for address_line in personal_data_dict[key]:
                        temp_string += r"{"
                        temp_string += address_line
                        temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                case "mobile":
                    temp_string = r"\mobile{"
                    temp_string += personal_data_dict[key].replace("+",r"\texttt{+}")
                    temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                case "email":
                    temp_string = r"\email{" 
                    temp_string += personal_data_dict[key]
                    temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                case "github":
                    temp_string = r"\social[github][github.com/"
                    temp_string += personal_data_dict[key]
                    temp_string += r"]{"
                    temp_string += personal_data_dict[key]
                    temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                case "linkedin":
                    temp_string = r"\social[linkedin]["
                    temp_string += personal_data_dict[key]["webaddress"]
                    temp_string += r"]{"
                    temp_string += personal_data_dict[key]["display_name"]
                    temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                case "xing":
                    temp_string = r"\social[xing]["
                    temp_string += personal_data_dict[key]["webaddress"]
                    temp_string += r"]{"
                    temp_string += personal_data_dict[key]["display_name"]
                    temp_string += r"}"
                    self.preamble.append(NoEscape(temp_string))
                

                #TODO: implement general socail version
            # %\phone{(0241) 91997537}
            # %\fax{(000) 111 1113}
        pic_file = r"tex_output/profile_picture.png"
        if os.path.isfile(pic_file):
            self.preamble.append(NoEscape(r"\photo[100pt][0.4pt]{profile_picture.png}"))

    def make_multi_doc(self, docs:dict) -> dict:
        """Generate multiple documents (cover letter and CV) and their PDFs.
        Args:
            docs (dict): Dictionary containing content for the cover letter and CV.
        Returns:
            str: LaTeX strings of the generated documents.
        """
        if letter_dict := docs.get("cover_letter"):
            self.cover_letter(letter_dict)
        if cv_dict := docs.get("CV"):
            anit_chrono_lines_edu = cv_dict.get("anit_chrono_lines_edu", [])
            anit_chrono_lines_expi = cv_dict.get("anit_chrono_lines_expi", [])
            languages = cv_dict.get("languages", None)
            skills = cv_dict.get("skills", None)
            projects = cv_dict.get("projects", None)
            self.CV(anit_chrono_lines_edu, anit_chrono_lines_expi, languages, skills, projects)
        self.generate_pdf(filepath=r'tex_output/cover_letter', clean=False, clean_tex=False, compiler='lualatex') #pdflatex

        # lualatex --interaction=nonstopmode /home/robin/Documents/turing/sprint_3/application_agent/tex_output/cover_letter.tex
        tex = self.dumps()  # The document as string in LaTeX syntax
        return tex

    def make_cover_letter(self, letter_dict:dict) -> str:
        """Generate the cover letter as a single document and PDF.
        Args:
            letter_dict (dict): Content for the cover letter.
        Returns:
            str: LaTeX string of the cover letter.
        """
        """Call to generate the cover letter as single document

        Args:
            letter_dict (dict): Content for the cover letter, including recipient information (`company_name`, `contact_person_name` (optional), `address` lines list ), `job_title`, `subject_line` (optional), `text_paragraphs` list including text paragraphs.

        Returns:
            str: tex string
        """
        self.cover_letter(letter_dict)
        if not os.path.isfile(r'tex_output/cover_letter.aux'):
            self.generate_pdf(filepath=r'tex_output/cover_letter', clean=False, clean_tex=False, compiler='lualatex') #pdflatex
        self.generate_pdf(filepath=r'tex_output/cover_letter', clean=False, clean_tex=False, compiler='lualatex') #pdflatex
        tex = self.dumps()  # The document as string in LaTeX syntax
        return tex
    

    def make_CV(self, anit_chrono_lines_edu, anit_chrono_lines_expi, languages = None, skills = None, projects= None, side_disclaimer=False) -> str:
        """Generate the CV document and PDF.
        Args:
            anit_chrono_lines_edu (list): Education lines for CV.
            anit_chrono_lines_expi (list): Experience lines for CV.
            languages (list, optional): Languages for CV.
            skills (DataFrame, optional): Skills for CV.
            projects (list, optional): Projects for CV.
        Returns:
            str: LaTeX string of the CV.
        """
        self.CV(anit_chrono_lines_edu, anit_chrono_lines_expi, languages, skills, projects, side_disclaimer=side_disclaimer)
        try:
            self.generate_pdf(filepath=r'tex_output/CV', clean=False, clean_tex=False, compiler='pdflatex')
        except Exception as e:
            log_this(f"Error generating CV PDF: {e}", 'error')
        tex = self.dumps()  # The document as string in LaTeX syntax
        return tex
        

    def cover_letter(self, letter_dict:dict):
        """Create the content of the cover letter in LaTeX format.
        Args:
            letter_dict (dict): Content for the cover letter.
        """
        """Creating cover letter content

        Args:
            letter_dict (dict): Content for the cover letter, including recipient information (`company_name`, `contact_person_name` (optional), `address` lines list ), `job_title`, `subject_line` (optional), `text_paragraphs` list including text paragraphs.
        """
        self.append(NoEscape(r"\def\my_letter_space{\vspace{0.8em}}"))

        if "recipient" in letter_dict:
            temp_string = r"\recipient{"
            self.append(NoEscape(temp_string))
            if "company_name" in letter_dict["recipient"]:
                self.append(letter_dict["recipient"]["company_name"])
                if "contact_person_name" in letter_dict["recipient"] and letter_dict["recipient"]["contact_person_name"] not in [None, ""]:
                    self.append(NoEscape(r" \\ ")) 
                    self.append(letter_dict["recipient"]["contact_person_name"])
            else:
                log_this("company name missing in cover letter dict", 'error')
            temp_string = r"}{"
            if "address" in letter_dict["recipient"]:
                for i, address_line in enumerate(letter_dict["recipient"]["address"]):
                    if i > 0:
                        temp_string += r" \\ "
                    temp_string += address_line
            temp_string += r"}"
            self.append(NoEscape(temp_string))
        else:
            log_this("recipient missing in cover letter dict", 'error')
        
        if "job_title" in letter_dict:
            temp_string = r"\newcommand{\thejob}{"
            temp_string += letter_dict["job_title"].replace("&", r"\&")
            temp_string += r" }"
            self.append(NoEscape(temp_string))
            if not "subject_line" in letter_dict:
                temp_string = r"\opening{\textbf{Application for postion as "
                temp_string += letter_dict["job_title"].replace("&", r"\&")
                temp_string += r"}\\[1cm]"
                self.append(NoEscape(temp_string))
                if "contact_person_name" in letter_dict["recipient"]:
                    temp_string = "Dear "
                    temp_string += letter_dict["recipient"]["contact_person_name"]
                    temp_string += ","
                else:
                    temp_string = "Dear Recruitment Team,"
                self.append(temp_string)
                temp_string = r"}"
                self.append(NoEscape(temp_string))
            else:
                self.append(NoEscape(r"\opening{\textbf{"))
                self.append(letter_dict["subject_line"])
                self.append(NoEscape(r"}\\[1cm] "))

                if "opening_phrase" in letter_dict:
                    self.append(letter_dict["opening_phrase"])
                else:
                    if "contact_person_name" in letter_dict["recipient"]:
                        temp_string = "Dear "
                        temp_string += letter_dict["recipient"]["contact_person_name"]
                        temp_string += ","
                    else:
                        temp_string = "Dear Recruitment Team,"
                    self.append(temp_string)
                temp_string = r"}"
                self.append(NoEscape(temp_string))

        self.append(NoEscape(r"\date{\the\day. \monthword{\the\month} \the\year}"))
        # 
        self.append(NoEscape(r"\closing{"))
        if "closing_phrase" in letter_dict:
            self.append(letter_dict["closing_phrase"])
        else:
            self.append("Sincerely,")
        signature_file = r"tex_output/signature.png"
        if os.path.isfile(signature_file):
            self.append(NoEscape(r"\newline \hspace{0.3cm} \includegraphics[width=1.5cm]{signature.png} \vspace{-1.3cm}"))

        self.append(NoEscape(r"}"))

        self.append(NoEscape(r"\makelettertitle % Print letter title"))

        self.append(NoEscape(r"\reversemarginpar"))
        self.append(NoEscape(r"\marginnote{\rotatebox{90}{ \parbox{8cm}{ \tiny This document was generated with an AI-Agent developed by Robin Iding. The Agents workflow utilizes LangGraph, LangChain, OpenAI API and \LaTeX in Python. \\ Available on \href{https://hub.docker.com/r/ro6in/application-agent}{Docker} or \href{https://github.com/ro-id/application_agent}{GitHub}.}}}[0cm]"))

        for paragraph in letter_dict["text_paragraphs"]:
            self.append(paragraph)
            self.append(NoEscape(r"\\ \my_letter_space"))

        self.append(NoEscape(r"\makeletterclosing % Print letter signature"))

    def CV(self, anit_chrono_lines_edu, anit_chrono_lines_expi, languages = None, skills = None, projects= None, side_disclaimer=False):
        """Create the content of the CV in LaTeX format.
        Args:
            anit_chrono_lines_edu (list): Education lines for CV.
            anit_chrono_lines_expi (list): Experience lines for CV.
            languages (list, optional): Languages for CV.
            skills (DataFrame, optional): Skills for CV.
            projects (list, optional): Projects for CV.
        """
        self.append(Command("newpage")) 
        self.append(Command("makecvtitle"))

        self.append(NoEscape(r"\reversemarginpar"))
        self.append(NoEscape(r"\marginnote{\rotatebox{90}{ \parbox{8cm}{ \tiny This document was generated with an AI-Agent developed by Robin Iding. The Agents workflow utilizes LangGraph, LangChain, OpenAI API and \LaTeX in Python. \\ Available on \href{https://hub.docker.com/r/ro6in/application-agent}{Docker} or \href{https://github.com/ro-id/application_agent}{GitHub}.}}}[0cm]"))

        if len(anit_chrono_lines_expi) > 0:

            self.append(Command("section", "Professional experience"))
            
            for line in anit_chrono_lines_expi:
                self.append(NoEscape(line.replace(" & ", " \& ").replace("+",r"\texttt{+}")+ " "))

        if len(anit_chrono_lines_edu) > 0:

            self.append(Command("section", "Education"))
            
            for line in anit_chrono_lines_edu:
                self.append(NoEscape(line.replace(" & ", " \& ").replace("+",r"\texttt{+}")+ " "))

        if projects is not None and len(projects) > 0:
            self.append(Command("section", "Projects"))
            for project in projects:
                for line in project:
                    self.append(NoEscape(line.replace(" & ", " \& ").replace("+",r"\texttt{+}")+ " "))

        if skills is not None and len(skills) > 0:
            if isinstance(skills, pd.DataFrame):
                # skills_dict = skills.to_dict(orient='records')
                pass

            for group in set(skills["group"]):
                self.append(Command("section", group))
                group_skills = skills[skills["group"] == group]
                for skill_level in sorted(set(group_skills["level_num"]), reverse=True):
                    level_group_skills = group_skills[group_skills["level_num"] == skill_level]["skill"].tolist()
                    # print("\n\n", level_group_skills, "\n\n")
                    skillstring = ""
                    for i, skill in enumerate(level_group_skills):
                        # print(skill)
                        if i > 0:
                            skillstring += ", "
                        skillstring += skill.replace("+",r"\texttt{+}")
                    
                    self.append(NoEscape(r"\cvitem{\cvskill{"+ str(skill_level) +r"}}{" + skillstring + r"}"+ " "))

        if languages is not None and len(languages) > 0:
            self.append(Command("section", "Languages"))
            for language in languages:
                if isinstance(language, dict):
                    lang_name = language["language"]
                    lang_level = language["level_str"]
                    self.append(NoEscape(r"\cvitem{" + lang_name + r"}{" + lang_level + r"}"))

        if any(key in self.personal_data_dict for key in ["date_of_birth", "place_of_birth", "nationality"]):
            self.append(Command("section", "Personal Information"))
            if "date_of_birth" in self.personal_data_dict:
                self.append(NoEscape(r"\cvitem{Date of Birth}{"+ self.personal_data_dict["date_of_birth"] + r"}"))
            if "place_of_birth" in self.personal_data_dict:
                self.append(NoEscape(r"\cvitem{Place of Birth}{"+ self.personal_data_dict["place_of_birth"] + r"}"))
            if "nationality" in self.personal_data_dict:
                self.append(NoEscape(r"\cvitem{Nationality}{"+ self.personal_data_dict["nationality"] + r"}"))
