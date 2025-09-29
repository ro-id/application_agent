### LinkedIn Scraper Module
# based on parts from https://github.com/stickerdaniel/linkedin-mcp-server/tree/main

from typing import Dict, Optional, List, Any
from datetime import datetime
# import keyring

from linkedin_scraper import Person, actions, Job, JobSearch
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from application_agent.logger.my_logger import MY_LOGGER

log_this = MY_LOGGER(__name__, clear_log=True)



class LinkedInScraper:
    """
    LinkedInScraper provides methods to scrape LinkedIn profiles, jobs, and recommendations using Selenium and linkedin_scraper.
    Depends on specific scraper version: git+https://github.com/stickerdaniel/linkedin_scraper.git@30f448df90af834bafb7d9e4caebfd0032605163
    """

    def __init__(self, cookie: str):
        """
        Initialize the LinkedInScraper with a LinkedIn session cookie.

        Args:
            cookie (str): LinkedIn session cookie string.
        """
        self.cookie = cookie

    def get_driver_with_cookie(self, cookie: str):
        """
        Create a Selenium Chrome WebDriver with the provided LinkedIn cookie.

        Args:
            cookie (str): LinkedIn session cookie string.

        Returns:
            selenium.webdriver.Chrome: Configured Chrome WebDriver instance.
        """
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-background-timer-throttling")
        chrome_options.add_argument("--disable-background-networking")
        chrome_options.add_argument("--disable-default-apps")
        chrome_options.add_argument("--disable-sync")
        chrome_options.add_argument("--metrics-recording-only")
        chrome_options.add_argument("--no-default-browser-check")
        chrome_options.add_argument("--no-first-run")
        chrome_options.add_argument("--disable-features=TranslateUI,BlinkGenPropertyTrees")
        chrome_options.add_argument("--aggressive-cache-discard")
        chrome_options.add_argument("--disable-ipc-flooding-protection")
        driver = webdriver.Chrome(options=chrome_options)
        actions.login(driver, cookie=cookie)
        return driver

    def get_person_info(self, linkedin_url: str) -> Dict[str, Any]:
        """
        Scrape and return structured information from a LinkedIn profile URL.

        Args:
            linkedin_url (str): The LinkedIn profile URL to scrape.

        Returns:
            Dict[str, Any]: Structured profile data including experiences, education, interests, accomplishments, and contacts.
        """
        driver = self.get_driver_with_cookie(self.cookie)
        person = Person(linkedin_url, driver=driver, close_on_complete=True)

        experiences: List[Dict[str, Any]] = [
            {
                "degree_or_job_title": self.string_processor(exp.position_title),
                "institution_or_employer": self.string_processor(exp.institution_name),
                "city": self.string_processor(exp.location),
                "description": self.string_processor(exp.description),
                "from_date": self.string_processor(exp.from_date),
                "to_date": self.string_processor(exp.to_date),
                "duration": self.string_processor(exp.duration),
            }
            for exp in person.experiences
        ]

        educations: List[Dict[str, Any]] = [
            {
                "institution": self.string_processor(edu.institution_name),
                "degree": self.string_processor(edu.degree),
                "from_date": self.string_processor(edu.from_date),
                "to_date": self.string_processor(edu.to_date),
                "description": self.string_processor(edu.description),
            }
            for edu in person.educations
        ]

        interests: List[str] = [interest.title for interest in person.interests]

        accomplishments: List[Dict[str, str]] = [
            {"category": acc.category, "title": acc.title}
            for acc in person.accomplishments
        ]

        contacts: List[Dict[str, str]] = [
            {
                "name": contact.name,
                "occupation": contact.occupation,
                "url": contact.url,
            }
            for contact in person.contacts
        ]

        return {
            "name": person.name,
            "about": person.about,
            "experiences": experiences,
            "educations": educations,
            "interests": interests,
            "accomplishments": accomplishments,
            "contacts": contacts,
            "company": person.company,
            "job_title": person.job_title,
            "open_to_work": getattr(person, "open_to_work", True),
        }

    def string_processor(self, text: Optional[str]) -> str:
        """
        Process and clean a string, ensuring UTF-8 encoding and safe conversion from None or non-string types.

        Args:
            text (Optional[str]): Input text to process.

        Returns:
            str: Cleaned and UTF-8 encoded string.
        """
        if text is None:
            return ""
        if not isinstance(text, str):
            text = str(text)
        text = text.encode('utf-8', 'ignore').decode('utf-8', 'ignore')
        return text

    def get_job_details(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get job details for a specific job posting on LinkedIn.

        Args:
            job_id (str): LinkedIn job ID (e.g., "4252026496", "3856789012").

        Returns:
            Optional[Dict[str, Any]]: Structured job data including title, company, location, posting date, application count, and job description (may be empty if content is protected). Returns None on error.
        """
        try:
            job_url = f"https://www.linkedin.com/jobs/view/{job_id}/"
            driver = self.get_driver_with_cookie(self.cookie)
            job = Job(job_url, driver=driver, close_on_complete=True)
            return job.to_dict()
        except Exception as e:
            log_this(f"Error in get_job_details: {e}", 'error')
            return None

    def search_jobs(self, search_term: str) -> List[Dict[str, Any]]:
        """
        Search for jobs on LinkedIn using a search term.

        Args:
            search_term (str): Search term to use for the job search.

        Returns:
            List[Dict[str, Any]]: List of job search results.
        """
        try:
            driver = self.get_driver_with_cookie(self.cookie)
            job_search = JobSearch(driver=driver, close_on_complete=True, scrape=False)
            jobs = job_search.search(search_term)
            return [job.to_dict() for job in jobs]
        except Exception as e:
            log_this(f"Error in search_jobs: {e}", 'error')
            return []

    def get_recommended_jobs(self) -> List[Dict[str, Any]]:
        """
        Get personalized recommended jobs from LinkedIn.

        Returns:
            List[Dict[str, Any]]: List of recommended jobs.
        """
        try:
            driver = self.get_driver_with_cookie(self.cookie)
            log_this("Getting recommended jobs", 'info')
            job_search = JobSearch(
                driver=driver,
                close_on_complete=False,
                scrape=True,
                scrape_recommended_jobs=True,
            )
            if hasattr(job_search, "recommended_jobs") and job_search.recommended_jobs:
                return [job.to_dict() for job in job_search.recommended_jobs]
            else:
                return []
        except Exception as e:
            log_this(f"Error in get_recommended_jobs: {e}", 'error')
            return []