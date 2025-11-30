"""This programm connects your raspberry pi to a nextcloud instance and synchronises files down to a defined directory
   For further info and license see: https://codeberg.org/Jeanine/RPI-NC-connector"""

__version__ = '0.1'
__author__ = 'Jeanine Dürst'

#Import
import logging
from json import dumps
from nc_py_api import Nextcloud
from pathlib import Path
from lib import logger as log
from lib import config as config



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


def main(configfile=None):
#Programm initialisation
    #First parse config File for important settings
    cf = config.Config()
    #cf.readcf("config.ini")
    #print(cf.getvalue('Test', 'Wert'))
    #init a default config, do this only if no config can be found
    cf.initcf(__version__)
    print(cf.getvalue('General', 'Version'))
    log_level = cf.getvalue('General', 'log_level')

    # Initiate logging
    logging.setLoggerClass(log.Logger)
    logger = logging.getLogger(__name__)
    log.Logger.setLevel(logger,log_level)
 
    #logger.info("Gelesener Wert: ", value = (cf.getvalue('Test', 'Wert')))

    logger.trace("This is a trace log", user_id=123)
    logger.info("This is an info log", user_id=123, task="task1")
    logger.debug("This is a debug log", user_id=123)
    logger.warning("This is a warning log", user_id=456, context="example")
    logger.error("This is an error log", error_code=500, details="Internal Server Error")
    logger.critical("This is a critical log", user_id=789, action="shutdown")



if __name__ == "__main__":
    #Settings are handlet in the main class
    #Path to config file could be passed to main if necessary
    main()