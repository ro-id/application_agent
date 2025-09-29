"""
Pytest tests for application_agent/ui/ modules.
"""
import pytest
from application_agent.ui.ui_state import AppState
from application_agent.ui.ui_utils import prep_describtion_for_dict, prep_for_describtion_field, recursive_list_dict

def test_appstate_init():
    state = AppState()
    assert state is not None

def test_prep_describtion_for_dict():
    desc = "Item 1\nitem_intend Subitem 1\nItem 2"
    result = prep_describtion_for_dict(desc)
    assert isinstance(result, list)

def test_prep_for_describtion_field():
    desc = ["Item 1", {"Item 2": ["Subitem 1"]}]
    result = prep_for_describtion_field(desc)
    assert isinstance(result, str)

def test_recursive_list_dict():
    desc = ["Item 1", {"Item 2": ["Subitem 1"]}]
    result = recursive_list_dict(desc)
    assert isinstance(result, list)
