"""
Pytest tests for application_agent/tex_generator/ modules.
"""
import pytest
from application_agent.tex_generator.my_doc import MyDocument

def test_mydocument_init():
    doc = MyDocument(personal_dict={"firstname": "Test", "familyname": "User"}, style="classic", color="blue")
    assert doc is not None
