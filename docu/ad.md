- For the Job extraction three different options to pass a job ad are possible.
  1. Provide a ULR to a job posting, it has to be freely accessable, so also without login or similar.
  2. Paste a full job ad as plain text.
  3. Provide a job ad via LinkedIn, not as ULR but with the identification number, you can find the number in the URL or in the post itself. `LINKEDINCOOKIE` is required for this feature.
- First the agent trys to load the job ad from the provided source. (web scraping for the URL, plain text doesn't need further loading, and for LinkedIn the linkedinscraper is utelized)
- The content of the loaded job add is validated, the LLM judged if the content really is a job ad, otherwise the workflow will be terminated.
- If the job ad was profied via URL the LLM is used to validate if the page titel from the web scraper is already the job title.
- If there is yet no valid job title the LLm is used to find it in the job ad content.
- Now the LLM should identfy the contact person to write the cover letter to, this also includes extraction of the company name and address.
- The language is extracted from the job ads main content, sometimes mayor parts of the scraped webside are not the actual job ad and are in a different language. The purpose is that the cover letter should be in the same language as the job ad.
- The task and requirements/qualifications are extraced from the content.
- All the extracted data is store as json.
- After execution, it's possible to review and manually change the job ad information.