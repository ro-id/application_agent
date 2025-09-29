"""
Pytest tests for application_agent/agents/ modules.
"""
import pytest
from application_agent.agents import utils
from application_agent.agents.CVlindedin_agent import LinkedInCVagent
from application_agent.agents.job_ad_agent import JobAdAgent
from application_agent.agents.jobsearchagent import JobSearchAgent
from application_agent.agents.letter_agent import LetterAgent
from application_agent.agents.prompts import AdAgentPrompts, CVAgentPrompts, LetterAgentPrompts, ProfileAgentPrompts



def test_LinkedInCVagent_init():
    agent = LinkedInCVagent()
    assert agent is not None

def test_JobAdAgent_init():
    agent = JobAdAgent()
    assert agent is not None

def test_JobSearchAgent_init():
    agent = JobSearchAgent()
    assert agent is not None

def test_LetterAgent_init():
    agent = LetterAgent()
    assert agent is not None