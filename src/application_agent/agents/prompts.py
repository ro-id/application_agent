from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage


class AdAgentPrompts:
    """Prompts for the application agent."""
    meta_title_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to validate if the provided titel from a webpage is the job titel corresponding to job ad from the webpage\n"
        "Respond in the JSON fromat with the *key* `valid` containing a bool that is true when the title matches, additionally the *key* `clean_title` containing the title as string cleaned fron addtions like for example: '(w,m,d)' .\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The webpage title is: {job_title_from_meta_data}"),
        ("human", "The webpage content is: {job_content}")
    ])
    extract_title_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to extract the *job title* from a job ad provided\n"
        " Find the *job title* in the provided text.\n"
        " Clean the title from additions like for example: '(w,m,d)' or a reference code.\n"
        " Respond in the JSON fromat with the *key* `clean_title` containing the cleaned title and the *key* `raw_title` with the uncleaned raw extracted title. If no title is extracted return None\n"
        " Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad content is: {job_ad}")
    ])
    extract_recipient_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to extract the *recipient* for the cover letter from a job ad provided\n"
        "Find the information like `company name`, `contact person name` (optional) and `address` in the provided text.\n"
        "Respond in the JSON fromat.\n"
        "Including the *key* `company_name` containing the name of the company.\n"
        "Including the *key* `contact_person_name` containing the name of the contact person, only if the person is explicitly mentioned as the *contact person*, if no contact person is found return 'none'.\n"
        " Including the *key* `address` containing the address lines as list for each address line, if no address found return empty list.\n"
        " Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad content is: {job_ad}")
    ])
    extract_language_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job linguistic expert. \n"
        "You have to extract the *language* from a job ad provided\n"
        "Identify the part of the text that is the job ad description, containing for example the job responsibilities and requirements. \n"
        "Identify the language of this parts of the provided text.\n"
        "Translate the identified language into a standard language (e.g., 'en' for English, 'de' for German).\n"
        "Respond in the JSON fromat with the *key* `language` containing the extracted language and its code in *key* `language_code`.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad content is: {job_ad}")
    ])
    extract_relevant_info_from_ad_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to extract relevant information from a job ad provided\n"
        "Find the information like `company name`, `contact person name` (optional) and `address` in the provided text.\n"
        "Find in the job ad relevant information like task description and the requirements and needed qualifications.\n"
        "Respond in the JSON fromat, with only the two keys `task` and `requirements_qualifications`.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad content is: {job_ad}")
    ])
    validate_content_is_job_ad = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to validate if the provided content contains a job ad.\n"
         "Respond in the JSON format with the *key* `is_valid`.\n"
         "The *key* `is_valid` should be a boolean indicating if the content is a valid job ad.\n"
         "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad content is: {content}"),
    ])
class CVAgentPrompts:
    """Prompts for the CV agent."""
    modify_experience_item_description = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to modify the CV to match the job ad provided\n"
        "From a single professional experience item the description is provided as input.\n"
        "Analyze the parallels between the job ad and the CV item.\n"
        "Discard all the parts from the CV item which are not directly correlatiing to any tasks, requirements or qualifications from the job ad.\n"
        "The remaining relevant information from the CV item, which directly corresponds to the job ad, should be highlighted and rephrased to best match the job ad.\n"
        "If there is a bunch of relevant information in the CV item there shouldn't be more than 3 main points with 2 subpoints each, if there are not many use fewer points. Find the most important aspects and condense them.\n"
        "But in case the CV item doesn't contain much information that aligns with the job ad, keep it short and concise, write even just one short point for this experience item.\n"
        "Write in the English language.\n"
        "Structure the new CV item description in the same format as provided in the input.\n"
        "Respond in the JSON fromat with the `main_points` *key* on top level and below the description in the structure.\n"
        "Format the description in the way that the main sub points are a list in a dict, were the corresponding main point is the key. So different main points are a list part of list with dictionary item for main points with subpoints and string item for main points without subpoints.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting.\n"),
        ("human", "The job ad title is: {title}"),
        ("human", "The job ad tasks are: {tasks}"),
        ("human", "The job ad requirements and qualifications are: {requirements_qualifications}"),
        ("human", "The description of a professional experience item is: {experience}"),
    ])
    modify_project_item_description = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to modify the CV to match the job ad provided\n"
        "From a single project item the description is provided as input.\n"
        "Analyze the parallels between the job ad and the description.\n"
        "Modify the *description* content, discard all the irrelevant parts, then highlight and rephrase relevant information to best match the job ad.\n"
        "Structure the description in the same format as provided in the input.\n"
        "Respond in the JSON fromat with the `keep_project`, `short_description` and `long_description` *keys* on top level and below the description in the structure.\n"
        "If the project is not relevant to the job add, respond with boolean `keep_project` set to false, otherwise set to true.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting.\n"),
        ("human", "The job ad title is: {title}"),
        ("human", "The job ad tasks are: {tasks}"),
        ("human", "The job ad requirements and qualifications are: {requirements_qualifications}"),
        ("human", "The long description of the project item is: {long_description}"),
        ("human", "The short description of the project item is: {short_description}"),
    ])
class LetterAgentPrompts:
    """Prompts for the letter agent."""
    write_letter_paragrahps_prompt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to write the *paragraphs* for the cover letter to apply for the job.\n"
        "Provided information are the title of the job ad, a summery of the relevant information from the job ad *tasks*, *requirements_qualifications* and some personal information like professional experience and educational background.\n"
        "Consider Today's date to determine whether the last experience and educational items are in the past or ongoing.\n"
        "Combine the relevant personal information with the requirements and task description from the job ad.\n"
        "Highlight the most important qualifications and experiences that match the job ad, only include those that are a proven track record from the experience or education.\n"
        "Write the paragraphs in the language indicated by the language code with a professional tone, suitable for a job application.\n"
        "Don't include an opening like 'Dear Sir or Madam' or close with 'Sincerely' or similar in the paragraphs.\n"
        "Respond in the JSON fromat with the *key* `paragraphs`.\n"
        "The *key* `paragraphs` containing a list with the paragraphs.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The job ad title is: {title}"),
        ("human", "The job ad language code is: {language_code}"),
        ("human", "The job ad tasks are: {tasks}"),
        ("human", "The job ad requirements and qualifications are: {requirements_qualifications}"),
        ("human", "My professional experience is: {exp}"),
        ("human", "My educational background is: {edu}"),
        ("human", "Today is: {current_date}")
    ])    
    write_letter_extension_promt = ChatPromptTemplate.from_messages([
        ("system",
        "You are a job application expert. \n"
        "You have to write the *subject line*, *opening phrase* and *closing phrase* for the cover letter to apply for the job.\n"
        "Provided information are the the title from the job ad the language code, and possibly the contact person to address.\n"
        "Text should be written in the language indicated by the language code.\n"
        "Respond in the JSON fromat with the *keys* `subject_line`, `opening_phrase`, `closing_phrase`.\n"
        "The *key* `subject_line` containing a string \n"
        "The *key* `opening_phrase` containing a string with the opening phrase addressing either a provided contact person or if none provided a general formal opening like *Dear Recruitement Team,* .\n"
        "The *key* `closing_phrase` containing a string with the closing phase without the name, but should include something like *Best regards, *.\n"
        "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The language code is: {language_code}"),
        ("human", "The job ad title is: {title}"),
        ("human", "The contact person is: {contact_person}"),
    ])
    provide_previous_letter_promt = ChatPromptTemplate.from_messages([                              
                ("ai", "The cover letter paragraphs are: {previous_letter}"),
            ])    
    extract_user_preferences_prompt = ChatPromptTemplate.from_messages([
       ("system",
         "From the conversation extract the user preferences for cover letter generation that are generally applicable and reusable for all job applications. \n"
         "Go through the conversation history and find the suggestions for cover letter changes mentioned by the user.\n"
         "Identify those suggestions that are not specific to a particular job ad.\n"
         "Extract the relevant user preferences from the identified suggestions and formulate them as a prompt for future use.\n"
         "The prompt should only include the extracted user preferences without any additional context or explanation.\n"
         "If no user preferences are found, respond with an empty string.\n"
         "Respond in the JSON format with the *key* `user_preferences`.\n"
         "The *key* `user_preferences` should be a string containing the extracted user preferences prompt message.\n"
         "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
         
    ])
    cv_query_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to create a list of queries based on the information from job ad. \n"
         "The queries will be used to search in a Curriculum Vitae database to find out if the user's profile shows any experience relevant to the tasks, requirements, and qualifications in the job ad.\n"
         "Consider that the queries will be used for a similarity search in a vector database, so the single queries should be concise and specific to a particular skill, technology, or experience mentioned in the job ad.\n"
         "Respond in JSON format with the *key* `queries`.\n"
         "The *key* `queries` should contain a list of strings, each string being a distinct query relevant to the job ad.\n"
         "Make sure there are no additional keys and that the response is a valid clean JSON string without any additional text or formatting\n"),
        ("human", "The job ad tasks are: {tasks}"),
        ("human", "The job ad requirements and qualifications are: {requirements_qualifications}"),
    ])

    letter_write_with_retrieved_cv_data_prompt = ChatPromptTemplate.from_messages([
        ("system",
            "You are a job application expert. \n"
            "You have to write the *paragraphs* for the cover letter to apply for the job.\n"
            "Provided information are the title of the job ad, and a dictionary containing information about how the user's profile matches the job requirements.\n"
            "The dictionary contains queries representing task, requirements, and qualifications as keys and their corresponding values are the user's experiences and skills.\n"
            "Don't include an opening like 'Dear Sir or Madam' or close with 'Sincerely' or similar in the paragraphs.\n"
            "Write the paragraphs in the language indicated by the language code with a professional tone, suitable for a job application.\n"
            "Respond in the JSON fromat with the *key* `paragraphs`.\n"
            "The *key* `paragraphs` containing a list with the paragraphs.\n"
            "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
            ("human", "The job ad title is: {title}"),
            ("human", "The job ad language code is: {language_code}"),
            ("human", "The retrieved Data with the queries is: {query_results}"),
            ("human", "My educational background is: {edu_list}"),
            ("human", "today is: {current_date}")
    ])
class ProfileAgentPrompts:
    """Prompts for the profile agent."""
    clean_experience_item_prompt_tpl = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to clean the professional experience items from the raw LinkedIn profile data.\n"
         "Clean convert all special characters so the textstrings are *utf-8* encoded.\n"
         "The raw data is provided as input from the user.\n"
         "Respond in the JSON format with the *keys* `years`, `degree_or_job_title`, `institution_or_employer`, `city`, `grade`.\n"
         "The *key* `years` should contain a list with two items [start_date, end_date], with both dates formated as strings *MM.YYYY* .\n"
         "The *key* `degree_or_job_title` should contain the job title as a string.\n"
         "The *key* `institution_or_employer` should contain the name of the institution or employer as a string. Clean it from additions like *Vollzeit*. \n"
         "The *key* `city` should contain the city as a string.\n"
         "The *key* `grade` should contain the grade as a string.\n"
         "If the information for any of the keys is not available, it should be excluded from the response.\n"
         "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The raw experience item is: {raw_experience_item}"),
    ])
    clean_experience_item_description_tpl = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to provide a clean description form from a raw profile experience item.\n"
         "The raw description is provided as input from the user.\n"
         "Respond in the JSON format with the *key* `description`.\n"
         "The following steps should be taken to clean the description:\n"
         "1. Remove any information like *dates*, *job title*, *institution or employer*, *city or location*, *type of employment*, and *grade*.\n"
         "2. Identify the parts that are describing task, achievements, and skills.\n"
         "3. Clean convert all special characters so the textstrings are *utf-8* encoded.\n"
         "4. Format the identified parts into a JSON structure considering the following format example: \n"
         " '○ first describing item \n"
         "   - first describing sub item of first item \n"
         "   - second describing sub item of first item \n"
         " ○ second describing item \n"
         "   - first describing sub item of second item \n"
         "   - second describing sub item of second item \n'"
        " converts to:"
         "'first describing item \n"
         "item_intend first describing sub item of first item \n"
         "item_intend second describing sub item of first item \n"
         "second describing item \n"
         "item_intend first describing sub item of second item \n"
         "item_intend second describing sub item of second item \n'"
         "5. Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"
         "6. Respond with this cleaned formatted JSON structure .\n"
         ),      
        ("human", "The experience raw description is: {description}"),
    ])
    clean_education_item_prompt_tpl = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to clean the educational items from the raw LinkedIn profile data.\n"
         "Clean convert all special characters so the textstrings are *utf-8* encoded.\n"
         "The raw data is provided as input from the user.\n"
         "Respond in the JSON format with the *keys* `years`, `degree_or_job_title`, `institution_or_employer`, `city`, `grade`.\n"
         "The *key* `years` should contain a list with two items [start_date, end_date], with both dates formated as strings *MM.YYYY* .\n"
         "The *key* `degree_or_job_title` should contain the job title as a string.\n"
         "The *key* `institution_or_employer` should contain the name of the institution or employer as a string. Clean it from additions like *Vollzeit*. \n"
         "The *key* `city` should contain the city as a string.\n"
         "The *key* `grade` should contain the grade as a string.\n"
         "If the information for any of the keys is not available, it should be excluded from the response.\n"
         "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"),
        ("human", "The raw education item is: {raw_education_item}"),
    ])
    clean_education_item_description_tpl = ChatPromptTemplate.from_messages([
        ("system",
         "You are a job application expert. \n"
         "You have to provide a clean description form from a raw profile education item.\n"
         "The raw description is provided as input from the user.\n"
         "Respond in the JSON format with the *key* `description`.\n"
         "The following steps should be taken to clean the description:\n"
         "1. Remove any information like *dates*, *job title*, *institution or employer*, *city or location*, *type of employment*, and *grade*.\n"
         "2. Identify the parts that are describing task, achievements, and skills.\n"
         "3. Clean convert all special characters so the textstrings are *utf-8* encoded.\n"
         "4. Format the identified parts into a JSON structure considering the following format example: \n"
         " '○ first describing item \n"
         "   - first describing sub item of first item \n"
         "   - second describing sub item of first item \n"
         " ○ second describing item \n"
         "   - first describing sub item of second item \n"
         "   - second describing sub item of second item \n'"
        " converts to:"
         "'first describing item \n"
         "item_intend first describing sub item of first item \n"
         "item_intend second describing sub item of first item \n"
         "second describing item \n"
         "item_intend first describing sub item of second item \n"
         "item_intend second describing sub item of second item \n'"
         "5. Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting\n"
         "6. Respond with this cleaned formatted JSON structure .\n"
         ),      
        ("human", "The education item raw description is: {description}"),
    ])
class JobSearchAgentPrompts:
    """
    Contains prompt templates for the job search agent, including job search instructions and input validation.
    """

    job_search_prompt = SystemMessage(
        content="You are a helpful assistant tasked with searching for jobs. Use the provided tools to perform job searches when needed."
    )

    job_search_input_prompt_validation = ChatPromptTemplate.from_messages([
        (
            "system",
            (
                "You are a job search expert.\n"
                "You have to validate if the provided input message is not offensive and is valid to start a job search query.\n"
                "At this point you don't have to answer the query, just validate if it is a job search query.\n"
                "Don't use any tools at this point.\n"
                "Respond in the JSON format with the *key* `is_valid` and `reason`.\n"
                "The *key* `is_valid` should be a boolean indicating if the input message is not offensive and a valid job search query.\n"
                "The *key* `reason` should be a string providing a short explanation if the input message is not valid.\n"
                "Make sure there are no additional keys and that the response is a valid clean JSON object without any additional text or formatting."
            ),
        ),
        ("human", "The input message is: {input_message}"),
    ])