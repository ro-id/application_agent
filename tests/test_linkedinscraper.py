"""
Pytest tests for application_agent/linkedinscraper/ modules.
"""
import pytest
from application_agent.linkedinscraper.linkedinscraper import LinkedInScraper

def test_linkedinscraper_init():
    scraper = LinkedInScraper(cookie="dummy_cookie")
    assert scraper is not None
