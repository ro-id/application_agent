from langchain_core.output_parsers import StrOutputParser, JsonOutputParser, JsonOutputToolsParser
from application_agent.logger.my_logger import MY_LOGGER
import pandas as pd
import requests
log_this = MY_LOGGER(__name__, clear_log=True)

def json_response_parser(response, expected_dict: dict, might_be_list: bool = False):
    """
    Parse a JSON response and ensure expected keys are present.
    Args:
        response (str): The response string to parse as JSON.
        expected_dict (dict): Dictionary of expected keys and default values.
        might_be_list (bool): Whether the response might be a list of items.
    Returns:
        dict: Parsed JSON with expected keys, or defaults if missing.
    """
    return_dict = {}
    try:
        output_parser = JsonOutputParser()
        json_response = output_parser.invoke(response)
    except Exception as Error_msg:
        log_this(f"Error parsing JSON response: {Error_msg}", 'error')
        json_response = expected_dict

    try:
        list_return = []
        if might_be_list and not isinstance(json_response, list):
            json_response = [json_response]
        elif not might_be_list:
            json_response = [json_response]
        for item in json_response:
            temp_dict = {}
            if any(key in expected_dict.keys() for key in item):
                for key in expected_dict:
                    if key not in item:
                        log_this(f"Key '{key}' not found in JSON response: {item}", 'warning')
                    else:
                        temp_dict[key] = item[key]
            list_return.append(temp_dict)

        if len(list_return) > 1 and might_be_list:
            return_dict = list_return
        elif len(list_return) == 1 and might_be_list:
            return_dict = list_return[0]
        elif not might_be_list:
            return_dict = list_return[0]
        else:
            return_dict = expected_dict

    except Exception as Error_msg:
        log_this(f"Error occurred while processing JSON response: {Error_msg} \n the response is: {response}", 'error')
        
    return return_dict

def token_usage_parser(response_metadata_list):
    """
    Parse the token usage from the response metadata list.
    Args:
        response_metadata_list (list): List of response metadata dicts.
    Returns:
        pd.DataFrame or None: DataFrame of token usage, or None if not found.
    """
    df = pd.DataFrame(response_metadata_list)
    if not df.empty:
        token_usage = pd.DataFrame(df['token_usage'].tolist())
        return token_usage
    return None
