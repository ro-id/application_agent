1. After the webapp startup finished, type in your `APPLICATION_AGENT_PW` to enable the functionalities.
2. If you want to proceed you can now enable the main menu on the sidebar, this switch also gives you the option to always go back to this start page.
3. Next you should decide if you want to continue with one of the exitsting user profiles or want to create a new one.
4. After you switch to your user, you can decide on the next interaction interfaces, either those with the Agent workflows or to manuelly edit your Curriculum Vitae or personal data.
* Agent workflows (for all agents the `OPENAI_API_KEY` is required)
    - **Cover Letter Agent**, agent to extract information from a job ad and write a cover letter based on that and your Curriculum Vitae. Therefore, you first need to provide your CV data either manuelly or start with the **LinkedIn CV extraction**.
    - **LinkedIn CV extraction**, agent to extract your Curriculum Vitae from your LinkedIn profile, `LINKEDINCOOKIE` is required for this feature.
    - **Job search Agent**, agent to search in the database of the German **Agentur für Arbeit** for job postings.
* Manuell CV data editing
    - **CV style**, change the style and color of the CV and view it online.
    - **Upload data**, upload the `info.json` and `cv.json` file you might have stored locally form previous use of the app. 
    - **Chronological items**, change or add chronological items like proffessional experience item or an educational background item.
    - **Project**, change or add projects you want to have in your CV.
    - **Skill**, change or add skills from your CV.
    - **Languages**, change or add language skills.
* Edit personal data
    - **Personal data**, edit the personal data.

### General
- On the sidebar there is an Error monitoring, after an error is caught it indicates it until logging files are deleted with the corresponding button.
- Logging files can be downloaded as `.zip` file, but the download will be only prepared on demand to enhance performance.
- Also, the personal data file `info.json` and `cv.json` can be downloaded as zip to store tha data local.
- After Agents runs the tooken costs are visualized on the sidebar.
- To prevent any agent to override your data, agents always work with the hidden `agent_user`. In the manuall editing interfaces you can switch between your personal user storage and the agents storage. By switching to the Agent interfaces your personal data is always copied to the `agent_user`, and in the agent interfaces you can always reload your personal data to the `agent_user`.
