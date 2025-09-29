"""
Helper functions: prep/parse descriptions, recursive dict/list handling.
"""

from application_agent.logger.my_logger import MY_LOGGER    
log_this = MY_LOGGER(__name__, clear_log=True)

def prep_describtion_for_dict(describtion: str):
    """
    Prepare description for dictionary format, handling bullet points and sub-items.

    Args:
        describtion (str): Description text from user input.

    Returns:
        list: List of description items and sub-items.
    """
    describtion_list = []
    describtion = describtion.split('\n')
    for i, line in enumerate(describtion):
        if i + 1 < len(describtion) and describtion[i + 1].startswith("item_intend") and not line.startswith("item_intend"):
            sub_key = line
            sub_list = []
        elif line.startswith("item_intend"):
            sub_list.append(line.replace("item_intend", ""))
            if not i + 1 < len(describtion) or not describtion[i + 1].startswith("item_intend"):
                describtion_list.append({sub_key: sub_list})
        else:
            describtion_list.append(line)
    return describtion_list

def prep_for_describtion_field(describtion):
    """
    Prepare description text for display in input fields.

    Args:
        describtion (object): Description data (list/dict/str).

    Returns:
        str: Formatted description text.
    """
    describtion = recursive_list_dict(describtion)
    text = ""
    for i, line in enumerate(describtion):
        if i > 0:
            text += "\n"
        text += line
    return text

def recursive_list_dict(elements, sub=False) -> list:
    """
    Recursively convert lists and dicts to description text for input fields.

    Args:
        elements (object): List, dict, or str to convert.
        sub (bool): Whether to treat as sub-item.

    Returns:
        list: List of description strings.
    """
    tex_lines = []
    log_this(elements)
    if isinstance(elements, list):
        if len(elements) > 1:
            for element in elements:
                if isinstance(element, str):
                    temp_string = "item_intend " if sub else ""
                    temp_string += str(element)
                    tex_lines.append(temp_string)
                elif isinstance(element, dict):
                    tex_lines.extend(recursive_list_dict(element, sub=True))
        else:
            if isinstance(elements[0], dict):
                tex_lines.extend(recursive_list_dict(elements[0], sub=True))
    elif isinstance(elements, dict):
        for name in elements:
            tex_lines.append(name)
            tex_lines.extend(recursive_list_dict(elements[name], sub=True))
    elif isinstance(elements, str):
        tex_lines.append(elements)
    else:
        log_this(f"couldn't transform to text elements {elements} is not dict, list or str", 'error')
    return tex_lines
