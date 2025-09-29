"""
Pytest tests for application_agent/logger/ modules.
"""
import pytest
from application_agent.logger.my_logger import MY_LOGGER

def test_my_logger_init():
    logger = MY_LOGGER("test_logger", clear_log=True)
    assert logger is not None
    logger("test message", level="info")
