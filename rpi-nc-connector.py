#Import
import logging
from json import dumps
from nc_py_api import Nextcloud
from pathlib import Path
from lib import (logger as log
                 )



def ReadSettings(File=None):
    #Reads Settings from a Json File
    if File is None:
        #try and use default file if no file has been provided
        Settings = Path.cwd / "settings.json"
        
            

def SyncFiles():
    # create Nextcloud client instance class
    nc = Nextcloud(nextcloud_url="http://cloud.fam-duerst.de/", nc_auth_user="PicSync", nc_auth_pass="DjRdr-t4rHc-SkTcp-n6TQB-j9WbZ")
    
    local_dir= Path.home() /"Programming/Files"
    nfile = Path(local_dir/"Gorilla.jpg")
    dfile = nc.files.download("Photos_Duerst/Gorilla.jpg")
    nfile.write_bytes(dfile)
    
    exit(0)


def main():
#Programm initialisation
    # Set the custom logger class as the default logger class
    logging.setLoggerClass(log.Logger)

    # Use the custom logger
    logger = logging.getLogger(__name__)
    #Level 4 is set by default
    #log.Logger.setLevel(logger,logging.DEBUG)
 


    logger.trace("This is a trace log", user_id=123)
    logger.info("This is an info log", user_id=123, task="task1")
    logger.debug("This is a debug log", user_id=123)
    logger.warning("This is a warning log", user_id=456, context="example")
    logger.error("This is an error log", error_code=500, details="Internal Server Error")
    logger.critical("This is a critical log", user_id=789, action="shutdown")



if __name__ == "__main__":
    #Settings are handlet in the main class
    main()