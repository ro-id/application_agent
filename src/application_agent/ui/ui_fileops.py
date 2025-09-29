"""
File upload/download, ZIP creation, log management.
"""
import streamlit as st


import os
from os import listdir
from os.path import isfile, join
from zipfile import ZipFile
import base64
import json

from application_agent.ui.ui_state import AppState

from application_agent.logger.my_logger import MY_LOGGER
log_this = MY_LOGGER(__name__, clear_log=True)


def download_tex_files():
    """Download the LaTeX source files as a ZIP archive."""
    if st.button("prepare LaTex", key="download_tex_button"):
        # Create a BytesIO object to hold the ZIP file in memory
        zipObj = ZipFile("temp_tex.zip", "w")
        # Add multiple files to the zip
        mypath = "tex_output"
        for file in listdir(mypath):
            if isfile(join(mypath, file)):
                zipObj.write(join(mypath, file))
        # close the Zip File
        zipObj.close()
        ZipfileDotZip = "temp_tex.zip"                

        with open(ZipfileDotZip, "rb") as f:

            bytes = f.read()
            b64 = base64.b64encode(bytes).decode()
            href = f'<a href="data:file/zip;base64,{b64}" download=\'{"cv_tex"}.zip\'>\
                download tex files\
            </a>'
        st.markdown(href, unsafe_allow_html=True)

def download_pers_data(app_state: AppState):
    """Download the personal data as a ZIP archive."""
    if st.sidebar.button("prepare personal data", key="download_pers_data_button"):
        # Create a BytesIO object to hold the ZIP file in memory
        zipObj = ZipFile("personal_data.zip", "w")
        # Add multiple files to the zip
        mypath = "personal_data" + "/" + app_state.user

        for file in listdir(mypath):
            if isfile(join(mypath, file)):
                zipObj.write(join(mypath, file))
        # close the Zip File
        zipObj.close()
        ZipfileDotZip = "personal_data.zip"                

        with open(ZipfileDotZip, "rb") as f:

            bytes = f.read()
            b64 = base64.b64encode(bytes).decode()
            href = f'<a href="data:file/zip;base64,{b64}" download=\'{"personal_data"}.zip\'>\
                download personal data\
            </a>'
        st.sidebar.markdown(href, unsafe_allow_html=True)    

def del_logs():
    """
    Delete all log files in the log_files directory.
    """
    mypath = "log_files"
    onlyfiles = [f for f in listdir(mypath) if isfile(join(mypath, f))]
    for file in onlyfiles:
        os.remove(join(mypath, file))

def store_data(app_state: AppState, switch_temp_data: bool = False):
    """Store user data in JSON files."""

    if switch_temp_data:
        store_file_base = "personal_data/"+app_state.user
    else:
        store_file_base = "personal_data/agent_user"

    app_state.cv_data.store_as_json(store_file_base+"/cv.json")

    with open(store_file_base+'/info.json', 'w') as json_file:
            json.dump(app_state.user_info, json_file, indent=4)
