from configparser import ConfigParser
from pathlib import Path
from platformdirs import *
appname = "rpi-nc-connector"
appauthor = "Jeanine"
import codecs

class Config(ConfigParser):
    def __init__(self) -> None:
        super().__init__()
        #Leere Werte für Kommentare erlauben
        self.allow_no_value=True

    def readcf(cf,path):
        with codecs.open(path, 'r', encoding='utf-8') as f:
            return cf.readfp(f)
    
    def getvalue(self,section, value):
        return self.get(section,value)
    
    def writecf(self,obj):
        pass

    def _defaultcf(self, version):
    #create a default config object to work with
    #should only be used during the setup or Version verifing
    #some optional values will not be in this part, but read, if present
        cf=self
        cf['General'] = {'Version' : version, '; Loglevel needs to be of the python logging class.' :'','log_level':'ERROR'}
        cf['NextCloud'] = {'Url':'', 'Username' :'', 'Password':'', 'Folder':'/'}
        return cf
    
    def _getconfigfilename(self):
        dir = user_config_dir(appname, appauthor)
        configfile="{}/config.ini".format(dir)
        return configfile
    
    def writecf(self, cf):
        #custom config paths are not supported, plattformdir module is used to automatically safe the config in the site config directory
        #'/Users/jeanine/Library/Application Support/rpi-nc-connector/config.ini'
        cfile=Path(self._getconfigfilename())
        Path(cfile.parent).mkdir(parents=True, exist_ok=True)
        with open(cfile, mode="w", encoding="utf-8") as configfile:
            cf.write(configfile)

    def initcf(self, version):
        #if no config-file is found, proceed to initial setup
        configfile = self._getconfigfilename()
        configfilep=Path(configfile)
        if not configfilep.exists():
            self.setupcf(version)

        else:
            cf= self.readcf(configfile)
            #todo validate version of config file and update it 
            return cf

    def setupcf(self, version): 
        #create default config and modify it
        cf = self._defaultcf(version)
        self.writecf(cf)
        
