import os
import datetime
import logging
import json
from os import listdir
from os.path import isfile, join

def clear_dir(mypath: str):
    """Function for deleting all files in a dir.
    Args:
        mypath (str): String to the path of a dir.
    """
    onlyfiles = [f for f in listdir(mypath) if isfile(join(mypath, f))]
    for file in onlyfiles:
        os.remove(file)

class MY_LOGGER:
    """Costumization of the python logging module.
    """
    def __init__(self, name: str, clear_log: bool = False, level: str = 'warning'):
        """Initilize a logger instance.
        Args:
            name (str): name of the logger correspondes also to the created logger file
            clear_log (bool, optional): If True a previusly existing logger file with the same name will be deleted. Defaults to False.
            level (str, optional): indicates the level for which messages are logged. Defaults to 'warning'. Possible vales descending: 'critical', 'error', 'warning', 'info', 'debug'
        """
        newpath = r'log_files'
        if not os.path.exists(newpath):
            os.makedirs(newpath)
        self.levels_dict = {
            "debug": logging.DEBUG,
            "info": logging.INFO,
            "warning": logging.WARNING,
            "error": logging.ERROR,
            "critical": logging.CRITICAL
        }
        self.name = name
        self.logger = logging.getLogger(name)
        file_name = f"log_files/{name}.log"
        if clear_log:
            if os.path.exists(file_name):
                os.remove(file_name)
        self.set_level(level)
        self.logger.addHandler(logging.FileHandler(file_name))
        self.any_error = False
        self.any_critical = False
    def __call__(self, message, level: str = 'debug', **kwargs):
        """Call to log a message.
        Args:
            message (Any): Message to log.
            level (str, optional): Logging level for the massage. Defaults to 'debug'.
        """
        level = self.translate_levl(level)
        logger = self.logger
        self.structured_log(logger, level, message, **kwargs)
        if level == logging.ERROR:
            self.any_error = True
            self.error_caught()
        elif level == logging.CRITICAL:
            self.any_critical = True
            self.critical_caught()
    def structured_log(self, logger: logging, level, message, **kwargs):
        """Doing the structure log, as JSON, with automatic timestamp
        Args:
            logger (logging): python logging instance.
            logger (logging): python logging instance.
            level (logging._Level): python logging level.
            message (Any): Any type of message that will included to the log.
        """
        now = datetime.datetime.now()
        time_stamp = now.strftime("%Y-%m-%d %H:%M:%S")      
        if not isinstance(message, str):
            message = str(message)  

        log_message = json.dumps({
            'level': level,
            'time' : time_stamp,
            'message': message,
            **kwargs
            })
        logger.log(level, log_message)


    def set_level(self, level:str):
        """Setting the level of the logger.

        Args:
            level (str): level as string. Will be translated into python logging._Level automatically.
        """
        level = self.translate_levl(level)
        self.logger.setLevel(level)  
    

    def translate_levl(self, debug_levl: str):
        """Translate str into logging._Level

        Args:
            debug_levl (str): logging level string

        Returns:
            logging._Level: Translated level.
        """
        if not isinstance(debug_levl, str):
            print("\n\n\n\n##########################\n\n\n\n\n\n logger error: debug_levl must be a string\n\n\n\n")
            raise TypeError("debug_levl must be a string")
        try:
            levl = self.levels_dict[debug_levl.lower()]   
        except Exception as ex:
            self.error_in_logger(ex)
            levl = logging.CRITICAL       
        return levl
    
    def error_caught(self):
        """Create a seperate overall project error log.
        """     
        error_log = logging.getLogger('overall_errors')
        error_log.setLevel(logging.ERROR)         
        error_log.addHandler(logging.FileHandler("log_files/error.log"))
        message = f"caught error in {self.name}"
        self.structured_log(error_log, logging.ERROR, message)
    
    def critical_caught(self):
        """Create a seperate overall project critical log.
        """     
        critical_log = logging.getLogger('overall_critical')
        critical_log.setLevel(logging.CRITICAL)         
        critical_log.addHandler(logging.FileHandler("log_files/critical.log"))
        message = f"caught critical in {self.name}"
        self.structured_log(critical_log, logging.CRITICAL, message)  

    def error_in_logger(self, message:str):
        """Create a seperate project overall error log for logger internal log.

        Args:
            message (Any): Message for the logger.
        """       
        logger_self = logging.getLogger('logger_self')
        logger_self.setLevel(logging.CRITICAL)         
        logger_self.addHandler(logging.FileHandler("log_files/logger_self.log"))
        message = f"caught critical in logger it self {message}"
        self.structured_log(logger_self, logging.CRITICAL, message)  
