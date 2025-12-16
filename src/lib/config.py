from configparser import ConfigParser
from pathlib import Path
from platformdirs import user_config_dir
import sys
import getpass
appname = "NextCloud-connector"
appauthor = "Jeanine"



class Config(ConfigParser):
    """A configuration management class that extends ConfigParser for handling application settings.
    This class provides methods to read, write, and manage configuration files with support
    for NextCloud synchronization settings, local cleanup options, and initial setup.
    Attributes:
        allow_no_value (bool): Allows empty values for comments in the config file."""

    def __init__(self) -> None:
        super().__init__()
        # Leere Werte für Kommentare erlauben
        self.allow_no_value = True

    def readcf(cf, path):
        """Read a configuration file from the specified path."""
        config = cf.read(path)
        return config

    def getvalue(self, section, option):
        """Retrieve a configuration value from a specific section and option."""
        if not self.has_section(section):
            Exception ('{} section not found in config.ini'.format(section))

        elif not self.has_option(section, option):
            raise Exception(
                "The option {} was not found in {} section of the config.ini".format(
                    option, section
                )
            )
        else:
            return self.get(section, option)

    def _defaultcf(self):
        """Create and return a default configuration object with initial settings."""
        # create a default config object to work with
        # should only be used during the setup or Version verifing
        cf = self
        # default Version 1.0, required updates are handlet in init of main program
        cf["General"] = {"Version": 1.0}
        cf["NextCloud"] = {
            "Url": "",
            "Username": "Dürst",
            "Password": ""
        }
        cf["Sync"] = {"intervall": "5"}
        cf["LocalCleanUp"] = {"Mode": "archive", "retentiondays": "10"}
        # Debug is optional, will get parsed if present, log_path is currently not implemented
        # cf['Debug'] = {'; Loglevel needs to be of the python logging class.' :'','log_level':'ERROR', 'log_path':''}
        return cf

    def _getconfigfilename(self):
        """Get the configuration file path for the application.
        This method constructs and returns the full path to the application's 
        configuration file (config.ini) located in the user's configuration directory."""
        dir = user_config_dir(appname, appauthor)
        print(f"User config dir {dir}")
        configfile = "{}/config.ini".format(dir)
        return configfile

    def writecf(self):
        """Write the current configuration to a configuration file.
        If the parent directories don't exist, they are created automatically."""
        # custom config paths are not supported, plattformdir module is used to automatically safe the config in the site config directory
        cfile = Path(self._getconfigfilename())
        Path(cfile.parent).mkdir(parents=True, exist_ok=True)
        with open(cfile, mode="w", encoding="utf-8") as configfile:
            self.write(configfile)

    def setcfvalue(self, section, option, value):
        """Set a configuration value and persist it to the configuration file."""
        # design to modifiy a single value
        # adds section if requiredß
        if not self.has_section(section):
            self.add_section(section)
        self.set(section, option, value)
        self.writecf()
        return self.initcf()

    def initcf(self):
        """Initialize and load the configuration file."""
        # if no config-file is found, proceed to initial setup
        configfile = self._getconfigfilename()
        configfilep = Path(configfile)
        if not configfilep.exists():
            # print("The config-file will get written to: {}".format(configfile))
            # self.setupcf()
            raise Exception("Call setupcf for Setup of config file!")

        else:
            cf = self.readcf(configfile)
            # todo validate version of config file and update it
            return cf
        
    def get_folder(self,type):
        while True:
            result = get_answer(f"Please specify {type} folder: ")
            if not result =='':
                break
            else:
                print("Please provide a valid answer!")
        return result


    def get_syncmode(self):
        modes=   """Currently NextCloud connector supports the following operating modes:
                    Upload/Download:    Uploads/Downloads file not found on NextCloud/local folder.
                    SyncUp/SyncDown:    Sync's files between the local folder/NextCloud and NextCloud/local folder. This mode also supports
                                        deleting/archiving no longer used files.
                    Sync:               Sync's all files."""
        print(modes)
        while True:
            result = get_answer("Please specify the operating mode(Upload/Download/SyncUp/SyncDown/Sync): ")
            #modes in lowercase
            validanswers=['upload', 'download', 'syncup', 'syncdown', 'sync']
            if result.lower() in validanswers:
                break
            else:
                print("Please provide a valid answer!")
                print(modes)
        return result
    
    def get_cleanupmode(cf):
        result = get_answer( """Please specify which mode to use for cleanup. Can be either delete or archive. 
                                Delete will immediately delete all files no longer on the master system.
                                Archive will archive files for a set amount of days before they are deleted. Archiving is recommended!
                                Leave empty or input any other value will achive for 10 days.""")
        if result.lower() == "delete":
            answer = get_yesno("No longer synced files will be automatically deleted! Are you sure?")
            if not answer:
                print("Please runs setup agin.")
                sys.exit(1)

            return 'delete', 0 #cf.set("LocalCleanUp", "Mode", "delete")
        elif result.lower() == "archive":
            cf.set("LocalCleanUp", "Mode", "archive")
            while True:
                result2 = get_answer("How many days should the files be keept?")
                try:
                    int(result2)
                    break
                except ValueError:
                    print("Please provided a valid number of days!")
            return  'archive', str(result2) #                  cf.set("LocalCleanUp", "retentiondays", str(result2))
        else:
            #cf.set("LocalCleanUp", "Mode", "archive")
            #cf.set("LocalCleanUp", "retentiondays", '10')
            print("No longer needed files are archived for 10 days before deletion.")
            return 'archive', '10'

    def setupcf(self):
        cf = Config()
        """Set up the configuration file interactively by prompting the user for necessary settings."""
        # create default config and modify it.
        # assume there are no valid settings. this will overwrite anny existing values
        cf = self._defaultcf()
        # currently the config-file Version is 1.0
        cf.set("General", "Version", "1.0")

        # ask for values, username last, so that the password comes next
        nextcloudsettings = {
            "url": "Please provide the url of your NextCloud installation. Include https://:",
            "username": "Please provide the username of your NextCloud installation:",
        }

        for key, value in nextcloudsettings.items():
            result = get_answer(value)
            cf.set("NextCloud", key, result)

        # app password should be used,
        password = getpass.getpass(
            "Please provide a corresponding App Password. \nPlease see NextCloud documentation how to configure an App Password!:"
        )
        cf.set("NextCloud", "password", password)

        #ask for folders:
        while True:
            local_dir =self.get_folder('local')
            remote_dir=self.get_folder('remote')
            operation_mode=self.get_syncmode()
            cleanup_mode, retention_days = self.get_cleanupmode()
            section='folder:' +local_dir
            if not cf.has_section(section):
                cf[section]={'local_dir':local_dir, 'remote_dir':remote_dir, 'operation_mode':operation_mode, 'cleanup_mode':cleanup_mode}
                if cleanup_mode =='archive':
                    cf[section].update({'retention_days':retention_days})
            else:
                print("This section already exists!")
            
            if not get_yesno("Do you want to add another folder to sync?"):
                break

        #Sync Settings:
        while True:
            result = get_answer("Please specify the invervall in minutes in which the connector checkfs for new files.")
            try:
                int(result)
                cf.set("Sync", "intervall", result)
                break
            except ValueError:
                print("Please provide a valid number of minutes!")

        

                
        self.writecf()
        return self.initcf()


########### Supporting functions ###########


def get_yesno(question: str) -> bool:
    """Prompts the user with a yes/no question and returns a boolean response."""
    while True:
        user_input = input(question + " (yes/no) ")
        if user_input.lower().strip() in ["yes", "y", "ja", "j", "continue", "c"]:
            return True
        elif user_input.lower().strip() in ["no", "n", "nein", "n", "abort", "a"]:
            return False
        else:
            print("Invalid Input. Please enter yes or no (y/n)!")


def get_answer(question: str) -> bool:
    """Prompts the user with a question and returns their input as a string."""
    while True:
        user_input = input(question + " : ")
        if user_input is not None:
            return user_input
        else:
            print("Please provide a value!")

def main():
    cf = Config()
    configfile = Path(cf._getconfigfilename()) 
    if configfile.exists():
        print("There is already a config file!")
        if not get_yesno("Do you want to write a new config file? This will overwrite the existing config!"):
            print("No changes have been made!")
            sys.exit(0)
        else:
            configfile.replace(str(configfile)+'_bak')    
            pass
    #call setup:
    cf.setupcf()
    sys.exit(0)
    

if __name__ == "__main__":
    #main, to write new config file
    main()
