"""
Pytest tests for application_agent/cv_data_handler/ modules.
"""
import pytest
from application_agent.cv_data_handler.cv_data_handler import CvData

def test_cvdata_init():
    cv = CvData()
    assert cv is not None

def test_cvdata_store_and_load(tmp_path):
    cv = CvData()
    cv_dict = cv.return_as_dict()
    file_path = tmp_path / "cv.json"
    cv.store_as_json(str(file_path))
    cv2 = CvData()
    cv2.load_from_json(str(file_path))
    assert cv2.return_as_dict() == cv_dict
