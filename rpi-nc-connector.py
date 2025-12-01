"""This programm connects your raspberry pi to a nextcloud instance and synchronises files down to a defined directory
   For further info and license see: https://codeberg.org/Jeanine/RPI-NC-connector"""

__version__ = '0.1'
__author__ = 'Jeanine Dürst'

#Import
import logging
import sys
from json import dumps
from nc_py_api import Nextcloud
from nc_py_api._exceptions  import NextcloudException 
from pathlib import Path
from lib import logger as log
from lib import config as config
from urllib.parse import urlparse as up
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

            

def SyncFiles(nc):
    # create Nextcloud client instance class
    #nc = Nextcloud(nextcloud_url="https://cloud.fam-duersts.de/", nc_auth_user="PicSync", nc_auth_pass="DjRdr-t4rHc-SkTcp-n6TQB-j9WbZ")
    
    local_dir= Path.home() /"Programming/Files"
    nfile = Path(local_dir/"Gorilla.jpg")
    dfile = nc.files.download("Photos_Duerst/Gorilla.jpg")
    nfile.write_bytes(dfile)
    
    exit(0)


def initnc(cfg):
    #validate values first
    try:
        url = cfg.getvalue('NextCloud', 'url')
    except Exception as e:
        logger.error(e)
        sys.exit(1)
    
    #parse url with urlib parse
    #check if url works
    ucheck = up(url)
    try:
        if not ucheck.scheme == 'https':
            raise ValueError('The provided urls is not https: {} Please provide the url in https'.format(ucheck.scheme)) 
        
        req = Request(url)
        response = urlopen(req)
    except HTTPError as e:
        # do something
        print('Error code: ', e.code)
    except URLError as e:
    # do something
        print('Reason: ', e.reason)
    
    except Exception as e:
        logger.error(e)
        sys.exit()

    logger.info("Url read from config file", url=url)
    try:
        username = cfg.getvalue('NextCloud', 'username')
        logger.info("username read from config file", username=username)
        password = cfg.getvalue('NextCloud', 'password')
        #no output of password ofcourse
    except Exception as e:
        logger.error(e)
        sys.exit(1)
   
    try:
        nc =Nextcloud(nextcloud_url=url, nc_auth_user=username, nc_auth_pass=password)
    except Exception as e:
        logger.error(e)
        sys.exit(1) 
    #try to login

    # try:
    #     nc.perform_login()
    # except NextcloudException():
    #     print("entered exception block")
    #     logger.error("Unexpected error during Nextcloud connection", error=str(e))
    #     sys.exit(1)

    try:
        login = nc.perform_login()
        if login:
            print("logged in")
        else:
            print("not logged in")
            raise
    except Exception as e:
        print(str(e))
        sys.exit(1)

    # except nce.Exception as err:
    #     print("x")
    #     print(f"Caught an error: {err}") 
    #     sys.exit(1)       
    return nc


def main():
#Programm initialisation
    #First parse config File for important settings
    try:
        cfg = config.Config()
        cfg.initcf()
    except:
        logging.critical("No config File found!")
        if get_yesno("Start Setup?"):
            cfg = config.Config()
            setup(cfg)
        else:
            sys.exit(1)
    
    # Initiate logging
    logger = initiate_logging(cfg)
    logger.info("Config File", version=cfg.getvalue('General', 'Version'))

    nc = initnc(cfg)
    SyncFiles(nc)
    #SyncFiles()
    # #result =SyncFiles()
    # if result ==0:
    #     logger.info("All Files were sucessfully downloaded.")
    # else:
    #     logger.warning("An error occured while downloading files. See previous messages for more detailed information.")

 
    #logger.trace("This is a trace log", user_id=123)
    #logger.info("This is an info log", user_id=123, task="task1")
    # logger.debug("This is a debug log", user_id=123)
    # logger.warning("This is a warning log", user_id=456, context="example")
    #logger.error("This is an error log", error_code=500, details="Internal Server Error")
    # logger.critical("This is a critical log", user_id=789, action="shutdown")





########### Supporting functions ###########

def initiate_logging(cfg):

    #check if logging in config exists:
    #should look like this
    #cf['Debug'] = {'; Loglevel needs to be of the python logging class.' :'','log_level':'ERROR'}
    if cfg.has_section('Debug'):
       #parse entries individually to prevent errors
        if cfg.has_option('Debug','log_level'):
            log_level = cfg.getvalue('Debug', 'log_level')
        else:
            log_level = 'ERROR'
    else:
        log_level = 'INFO'

    logging.setLoggerClass(log.Logger)
    global logger
    logger = logging.getLogger(__name__)
    log.Logger.configLoging(logger, level=log_level)
    return logger

def get_yesno(question: str):
    while True:
        user_input = input(question +" (yes/no) ")
        if user_input.lower().strip() in ["yes", "y", "ja", "j", "continue", "c"]:
            return True
        elif user_input.lower().strip() in ["no", "n", "nein", "n", "abort", "a"]:
            return False
        else:
            print("Invalid Input. Please enter yes or no (y/n)!")

def get_answer(question: str) -> bool:
    while True:
        user_input=input(question)
        if user_input is not None:
            return user_input
        else:
            print("Please provide a value!")

def setup(cf):
        #use Version to manage update and ensure consistency
        cf.setupcf()


if __name__ == "__main__":
    #Settings are handlet in the main class
    #Path to config file could be passed to main if necessary
    main()

        