from configparser import ConfigParser
from pathlib import Path
from platformdirs import PlatformDirs as pfd
import getpass
appname = "rpi-nc-connector"
appauthor = "Jeanine"



class Config(ConfigParser):
    def __init__(self) -> None:
        super().__init__()
        # Leere Werte für Kommentare erlauben
        self.allow_no_value = True

    def readcf(cf, path):
        config = cf.read(path)
        return config

    def getvalue(self, section, option):
        if not self.has_section(section):
            pass
            # Exception ('{} section not found in config.ini'.format(section))

        elif not self.has_option(section, option):
            raise Exception(
                "The option {} was not found in {} section of the config.ini".format(
                    option, section
                )
            )
        else:
            return self.get(section, option)

    def _defaultcf(self):
        # create a default config object to work with
        # should only be used during the setup or Version verifing
        cf = self
        # default Version 1.0, required updates are handlet in init of main program
        cf["General"] = {"Version": 1.0}
        cf["NextCloud"] = {
            "Mode": "syncdown",
            "Url": "",
            "Username": "Dürst",
            "Password": "",
            "RemoteDir": "/",
            "LocalDir": "",
        }
        cf["LocalCleanUp"] = {"Mode": "archive", "retentiondays": "10"}
        # Debug is optional, will get parsed if present, log_path is currently not implemented
        # cf['Debug'] = {'; Loglevel needs to be of the python logging class.' :'','log_level':'ERROR', 'log_path':''}
        return cf

    def _getconfigfilename(self):
        dir = pfd.user_config_dir(appname, appauthor)
        configfile = "{}/config.ini".format(dir)
        return configfile

    def writecf(self):
        # custom config paths are not supported, plattformdir module is used to automatically safe the config in the site config directory
        cfile = Path(self._getconfigfilename())
        Path(cfile.parent).mkdir(parents=True, exist_ok=True)
        with open(cfile, mode="w", encoding="utf-8") as configfile:
            self.write(configfile)

    def setcfvalue(self, section, option, value):
        # design to modifiy a single value
        # adds section if requiredß
        if not self.has_section(section):
            self.add_section(section)
        self.set(section, option, value)
        self.writecf()
        return self.initcf()

    def initcf(self):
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

    def setupcf(self):
        # create default config and modify it.
        # assume there are no valid settings. this will overwrite anny existing values
        cf = self._defaultcf()
        # currently the config-file Version is 1.0
        cf.set("General", "Version", "1.0")

        # ask for values, username last, so that the password comes next
        nextcloudsettings = {
            "mode": "Please specify which mode to use. Currently supported:syncdown",
            "url": "Please provide the url of your NextCloud installation:",
            "remotedir": "From which folder should we sync your files from:",
            "localdir": "To which local directory should we sync:",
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

        result = get_answer("""Please specify which mode to use for cleanup. Can be either delete or archive. \nDelete will immediately delete all files no longer on the master system.\n
                       Archive will archive files for a set amount of days before they're delete. Archive recommende!\n
                          Leave empty or input any other value to not perform any""")
        if result.lower() == "delete":
            answer = get_yesno(
                "No longer synced files will be automatically deleted! Are you sure?"
            )
            if answer:
                cf.set("LocalCleanUp", "Mode", "delete")
        elif result.lower() == "archive":
            cf.set("LocalCleanUp", "Mode", "archive")
            while True:
                result2 = get_answer("How many times should the files be keept?")
                if result2.isinstance(int):
                    cf.set("LocalCleanUp", "retentiondays", result2)
                    break

        self.writecf(cf)
        return self.initcf()


########### Supporting functions ###########


def get_yesno(question: str) -> bool:
    while True:
        user_input = input(question + " (yes/no) ")
        if user_input.lower().strip() in ["yes", "y", "ja", "j", "continue", "c"]:
            return True
        elif user_input.lower().strip() in ["no", "n", "nein", "n", "abort", "a"]:
            return False
        else:
            print("Invalid Input. Please enter yes or no (y/n)!")


def get_answer(question: str) -> bool:
    while True:
        user_input = input(question + " : ")
        if user_input is not None:
            return user_input
        else:
            print("Please provide a value!")
