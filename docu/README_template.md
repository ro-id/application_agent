# Application Agent for cover letters

## Describtion of the Use Case

### Primary use 
The Application agents purpose is to automate the process if writing individual cover letters for job applications, based on the Curriculum Vitae (CV) data from a user and a provided jod ad.
It archievs to generate a ready to go clean formated cover letter PDF, that clearly discribes how your experiences and skills match requirements and tasks from the job ad. This feature actually consits out of two agents, [Job ad extraction agent](#Job-ad-extraction-agent) and [Cover letter writing agent](#Cover-letter-writing-agent), that can be started independed or consecutively.

### Secondary uses
[Extracting CV from LinkedIn](#LinkedIn-CV-extract-agent), for the primary feature (cover letter generation) it is necessary to provid the agent with Curriculum Vitae information like professional experience and educational background. An additional agents purpose is to extract this from your LinkedIn profile. The agent archievs to give you a good start, but some additional editing might be necessary to proceed with the cover letter agent.

[Manuell editing](#Manuell-editing) is a feature that allows you to change and add all the Curriculum Vitae and personal data comfortable in the webapp.


[Job Search Agent](#Job-search-Agent) is an additional agent, whichs purpose is to help to find job ads you want to apply to.
It archies to search online in the database of the German **Agentur für Arbeit** and visualising the results in a table in the webapp. Necessay parameters for the search are a some kind of job title and a German city as location. Optional the search area as radius around the city center can be adjusted.  

## Prerequisites

### Genral Prerequisites

**OpenAI API Key**
The Agent is using the OpenAI API, therefore an API key is needed. Store the API key as environment varaible `OPENAI_API_KEY` so the app will then load it automatically.

**Configure your passwort** to secure your applaction the API keys and cookies, add an environment varaible `APPLICATION_AGENT_PW` with your passwort. You have to identify your self with that passwort in the streamlit app.

**Docker**
Docker need to be installed.

**LinkedIn Cookie (optional)**
To enable some features like CV extraction from LinkedIn a cookie is needed, so the app can log into your acount, without you sharing the passwort. To do so copy the cookie `li_at` from your browser with you logged in on LinkedIn. (Open the menu with F12) Store the cookie as environment varaible `LINKEDINCOOKIE`, so the app will then load it automatically.
![image](docu/linkedin_cookie.png)

### Option to run the app in Docker

No additional installations are necessary.

### Option to run the app locally direcly with uv

Addtional installations are necessary.

**Latex compiler**
For pdf generation a Latex compiler is required install one like TexLive and make sure that the `luatex` binary is added to path.

**UV** is needed to run the application, it also automatically takes care of the python dependencies.
````shell
curl -LsSf https://astral.sh/uv/install.sh | sh
````


## Starting the application agent from terminal

### Run with Docker
First make sure all the [Genral Prerequisites](#Genral-Prerequisites) are taken care of.
Because the project is not yet in a public registry availabel, you have to build it first locally.

````shell
sudo docker build . --tag 'ro6in/application-agent:latest'
````

After that the container can be run with:

````shell
sudo OPENAI_API_KEY=$OPENAI_API_KEY \
LINKEDINCOOKIE=$LINKEDINCOOKIE \
APPLICATION_AGENT_PW=$APPLICATION_AGENT_PW \
docker run -t -i \
-e "LINKEDINCOOKIE" \
-e "OPENAI_API_KEY" \
-e "APPLICATION_AGENT_PW" \
ro6in/application-agent
````

Or without LinkedIn features 
````shell
sudo OPENAI_API_KEY=$OPENAI_API_KEY \
APPLICATION_AGENT_PW=$APPLICATION_AGENT_PW \
docker run -t -i \
-e "OPENAI_API_KEY" \
-e "APPLICATION_AGENT_PW" \
ro6in/application-agent
````
### Run uv locally
First make sure all the [Prerequisites](#Prerequisites) (general and additional for running local) are taken care of. Then the app can be started with.

````shell
uv run --with streamlit streamlit run main.py

````

## How to use

%%%how_to%%%


## Technical description

### Job ad extraction agent

%%%ad%%%

```mermaid
%%%job_ad_agent_graph.mmd###
```


### Cover letter writing agent

%%%letter%%%

```mermaid
%%%letter_agent_graph.mmd###
```

### LinkedIn CV extract agent

%%%linked%%%

```mermaid
%%%linkedInCV_agent.mmd###
```

### Job search Agent 

%%%jobsearch%%%

```mermaid
%%%job_search_agent_graph.mmd###
```

# AI Engineering Capstone

Case 2: AI Agent for Task Automation

### Objective: Develop an AI agent capable of automating complex workflows such as data analysis, report generation, or customer support.
Several complex agent workflows are developed. See [Describtion of the Use Case](#Describtion-of-the-Use-Case)

### Key Tools: LangChain, Python/JavaScript, OpenAI Function Calling, external APIs.
Used key tools are LangChain, Python, OpenAI function calling (with self developed MCP), the self developed MCP calls an API

### Steps:

1. Agent Design:
  - The Agents purpose and capabilities is clearly defined in [Describtion of the Use Case](#Describtion-of-the-Use-Case).
2. Tool Integration:
  - The Agent is quiped with API calling, web scraping and database queries. [Technical description](#Technical-description)
3. Agent Execution:
  - One of the developed agents has a LongTerm Memory for user preferences. 
  - Several of the developed agent consist out of consecutive steps with LLM calls to improve the results.
4. Interactive Prototyping:
  - There is an extensive and complex streamlit webapp, with many different visualization features and embeeded documentation.
5. Evaluation:
  - The agent is extensivly tested and based on the evaluation several enhancements are implemented.
  - Also, the cover letter from the agent are already used for application, that also already lead to an interview.
6. Documentation:
  - This RAEDME is a comprehensive report detailing functionality. Party of this documentation are also embeeded in the corresponding feature of the webapp.
  - Ethical considerations involve that AI generated content should be labelled. A sidemark label is always on the generated PDF. Alos, all AI handeld personal data is publicly available.


# Future features

## Job ad search agent

+ Job recomendations from LinkedIn, this depends on linkedinscraper package, currently this feature from the package is not working.
+ Other job databases to get data from, then maybe direct option to generated application documents in one click, if availabe data is sufficient.

## CV change agent

+ Agent to reduce and rewrite the content of the CV to highlight content that aligns with the job ad and reduces that which not.
+ Also, a summary at the top of the CV could be generated.
+ Translation of the CV.

## CV upload agent

+ Agent that takes a CV as PDF and deconstructs the information into the CvData class so manuell adding all the information in the beginning is not necessary.


**Diverse**

* Filtering and validating all manuell entry.
* Alternative LinkedIn Scraping, using login from the actual scraper and pass the full page content to filter agent.
* Docker multicontainer system. Seperation of the features the archive more resiliance (restarting parts), better scalebility for deployment.
* Proper login and authentification.
* Some fixing of minor bugs and a list of open issues in the corresponding privat repository.