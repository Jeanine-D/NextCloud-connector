"""This programm connects your raspberry pi to a nextcloud instance and synchronises files down to a defined directory
For further info and license see: https://codeberg.org/Jeanine/RPI-NC-connector"""

__version__ = "0.1"
__author__ = "Jeanine Dürst"

# Import
import os
import logging
import sys
from nc_py_api import Nextcloud
from nc_py_api._exceptions import NextcloudException
from pathlib import Path
from lib import logger as log
from lib import config as config
from urllib.parse import urlparse as up
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from datetime import datetime
from datetime import timedelta
# define date format to be used
# should probably stick to utc time, but easier for me


def nc_exception(e, *args):
    if e.status_code == 404:
        logger.critical(
            "The object {} was not found.".format(args), status=e.status_code
        )


def init_nc(cfg):
    # validate values first
    try:
        url = cfg.getvalue("NextCloud", "url")
    except Exception as e:
        logger.error(e)
        sys.exit(1)

    # parse url with urlib parse
    # check if url works
    ucheck = up(url)
    try:
        if not ucheck.scheme == "https":
            raise ValueError(
                "The provided urls is not https: {} Please provide the url in https".format(
                    ucheck.scheme
                )
            )

        req = Request(url)
        urlopen(req)
    except HTTPError as e:
        # do something
        print("Error code: ", e.code)
    except URLError as e:
        # do something
        print("Reason: ", e.reason)

    except Exception as e:
        logger.error(e)
        sys.exit()

    logger.info("Url read from config file", url=url)
    try:
        username = cfg.getvalue("NextCloud", "username")
        logger.info("username read from config file", username=username)
        password = cfg.getvalue("NextCloud", "password")
        # no output of password ofcourse
    except Exception as e:
        logger.error(e)
        sys.exit(1)

    try:
        nc = Nextcloud(nextcloud_url=url, nc_auth_user=username, nc_auth_pass=password)
    except Exception as e:
        logger.error(e)
        sys.exit(1)
    # try to login

    # try:
    #     nc.perform_login()
    # except NextcloudException():
    #     print("entered exception block")
    #     logger.error("Unexpected error during Nextcloud connection", error=str(e))
    #     sys.exit(1)

    try:
        login = nc.perform_login()
        if login:
            logger.info("Sucessfully logged in", username=username)
        if not login:
            logger.critical(
                "Login unsucessfull. Most likely user password error", username=username
            )
    except Exception as e:
        logger.error(e)
        print(sys.exc_info()[0])
        sys.exit(1)

    # except nce.Exception as err:
    #     print("x")
    #     print(f"Caught an error: {err}")
    #     sys.exit(1)
    return nc


def get_local_path(cfg):
    # verify if local path exists:
    localdir = cfg.getvalue("NextCloud", "localdir")
    if localdir == "":
        # not syncing to home directory unless it's full path was provided.
        logging.critical(
            "No local path provided. If you want to sync to your home directory, provide full path."
        )
        sys.exit(1)
    else:
        local_path = Path(localdir)
        if local_path.is_absolute():
            logger.info("Absolute path provied", local_path=local_path)
        else:
            local_path = Path(Path.home() / localdir)
            logger.info("Relative path provided.", local_path=local_path)

    # Verify if local path exists
    if not Path(local_path).exists():
        logger.info(
            "Local path doesn't exist. Please provide correct path!",
            local_path=local_path,
        )
        sys.exit(1)
    return local_path


def get_local_files(local_path):
    files = Path(local_path).glob("*")
    # find only files, exclue hidden files on *nix systems, reduce to filename
    files = [f for f in files if f.is_file() and not str(Path(f).name).startswith(".")]

    logger.info("The local directory contains {} files.".format(len(files)))
    return files


def get_remote_files(nc, cfg):
    remote_dir = cfg.getvalue("NextCloud", "remotedir")
    if remote_dir == "" or remote_dir is None:
        logger.error("No remote directory was specified in the config file.")
        sys.exit(1)

    else:
        logger.info("Remote path:", remote_dir=remote_dir)
        try:
            files = nc.files.listdir(remote_dir)
        except NextcloudException as e:
            nc_exception(e, remote_dir)
            sys.exit(1)

        # for f in files:
        #    print (f.name)

    logger.info("The local directory contains {} files.".format(len(files)))
    return files


def sync_files(nc, cfg):
    # create Nextcloud client instance class
    # nc = Nextcloud(nextcloud_url="https://cloud.fam-duersts.de/", nc_auth_user="PicSync", nc_auth_pass="DjRdr-t4rHc-SkTcp-n6TQB-j9WbZ")
    local_path = get_local_path(cfg)
    local_files = get_local_files(local_path)

    remote_files = get_remote_files(nc, cfg)

    # skip file that already exist:
    # download files that don't exist local:
    # download_files = [f for f in remote_files if f.name not in local_files]
    downloaded_files = 0
    skipped_files = 0

    for f in remote_files:
        if f.name not in [Path(lf).name for lf in local_files]:
            logger.info("Downloading file:", Name=f.name)
            newfile = Path(local_path / f.name)
            # check again if a file with that name already exists. to prevent an unwanted overwriting
            if newfile.exists():
                logger.error(
                    "This file already exists. This should not be happening",
                    file=newfile.name,
                )
            else:
                dlfile = nc.files.download(f)
                newfile.write_bytes(dlfile)
                downloaded_files += 1
        else:
            logger.info("The file already exists and will be skipped.", file=f.name)
            skipped_files += 1

    # Archiv files no longer in the next cloud
    # only run if remote files are found, else assume something went wrong and don't perform a clean up
    if len(remote_files) > 0:
        cleanup_mode = cfg.getvalue("LocalCleanUp", "Mode")
        logger.info("Cleanup Mode: {}".format(cleanup_mode))
        rfiles = [rf.name for rf in remote_files]
        cleanup_files = [
            f for f in local_files if Path(f).name not in rfiles
        ]  # f.name not in if local_files:
        if cleanup_mode.lower() == "archive" and len(cleanup_files) > 0:
            logger.info("Archiving no longer used files")
            Path(local_path / "achive").mkdir(parents=True, exist_ok=True)
            for cf in cleanup_files:
                logger.info("Archiving file {}".format(Path(cf)))
                newpath = Path(local_path / "achive") / Path(cf).name
                Path(cf).rename(newpath)
                # set modified time to track age of cleanup file
                os.utime(
                    newpath, (datetime.now().timestamp(), datetime.now().timestamp())
                )

            # Get archived files older than 10 days
            archive_path = Path(local_path / "achive")
            current_time = datetime.now().timestamp()
            cutoff_time = current_time - timedelta(days=10).total_seconds()
            archived_files = [
                f
                for f in archive_path.glob("*")
                if f.is_file() and f.stat().st_mtime < cutoff_time
            ]
            logger.info(
                "Found {} archived files older than 10 days".format(len(archived_files))
            )
            for af in archived_files:
                logger.info("Delete file {}".format(Path(af).name))
                if af.exists():
                    af.unlink()

        elif cleanup_mode.lower() == "delete" and len(cleanup_files) > 0:
            logger.info("Deleting files")
            for cf in cleanup_files:
                logger.info("Delete file {}".format(Path(cf)))
                if cf.exists():
                    cf.unlink()

    # cleanup archived files

    logger.info(
        "Sync completed. Number of files:",
        downloaded=downloaded_files,
        skipped=skipped_files,
    )
    ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    logger.info("Finished Sync at {}".format(ts))
    cfg.setcfvalue("Sync", "lastsync", ts)
    sys.exit(0)

    # local_dir= Path.home() /"Programming/Files"
    # nfile = Path(local_dir/"Gorilla.jpg")
    # dfile = nc.files.download("Photos_Duerst/Gorilla.jpg")
    # nfile.write_bytes(dfile)

    exit(0)


def init_nctask(cfg):
    # Programm initialisation
    nc = init_nc(cfg)
    # read mode from config:
    # currently only sync down is implemented
    mode = cfg.getvalue("NextCloud", "Mode")
    if mode is None:
        logger.critical("No operation mode in config file. Exiting...")
        sys.exit(1)
    else:
        logger.info("We will use the following mode:", mode=mode)
        if mode == "syncdown":
            sync_files(nc, cfg)

    # SyncFiles()
    # #result =SyncFiles()
    # if result ==0:
    #     logger.info("All Files were sucessfully downloaded.")
    # else:
    #     logger.warning("An error occured while downloading files. See previous messages for more detailed information.")


def main():
    # First parse config File for important settings
    try:
        cfg = config.Config()
        cfg.initcf()
    except Exception:
        logging.critical("No config File found!")
        if get_yesno("Start Setup?"):
            cfg = config.Config()
            setup(cfg)
        else:
            sys.exit(1)

    # Initiate logging
    logger = initiate_logging(cfg)
    logger.info("Config File", version=cfg.getvalue("General", "Version"))

    # todo:implementation of server logic
    init_nctask(cfg)


########### Supporting functions ###########


def initiate_logging(cfg):
    # check if logging in config exists:
    # should look like this
    # cf['Debug'] = {'; Loglevel needs to be of the python logging class.' :'','log_level':'ERROR'}
    if cfg.has_section("Debug"):
        # parse entries individually to prevent errors
        if cfg.has_option("Debug", "log_level"):
            log_level = cfg.getvalue("Debug", "log_level")
        else:
            log_level = "ERROR"
    else:
        log_level = "INFO"

    logging.setLoggerClass(log.Logger)
    global logger
    logger = logging.getLogger(__name__)
    log.Logger.configLoging(logger, level=log_level)
    return logger


def get_yesno(question: str):
    while True:
        user_input = input(question + " (yes/no) ")
        if user_input.lower().strip() in ["yes", "y", "ja", "j", "continue", "c"]:
            return True
        elif user_input.lower().strip() in ["no", "n", "nein", "abort", "a"]:
            return False
        else:
            print("Invalid Input. Please enter yes or no (y/n)!")


def get_answer(question: str) -> bool:
    while True:
        user_input = input(question)
        if user_input is not None:
            return user_input
        else:
            print("Please provide a value!")


def setup(cf):
    # use Version to manage update and ensure consistency
    cf.setupcf()


if __name__ == "__main__":
    # Settings are handlet in the main class
    # Path to config file could be passed to main if necessary
    main()
