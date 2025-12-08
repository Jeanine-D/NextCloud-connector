"""This programm connects your raspberry pi to a nextcloud instance and synchronises files down to a defined directory
For further info and license see: https://codeberg.org/Jeanine/NextCloud-connector"""

__version__ = "0.1"
__author__ = "Jeanine Dürst"

# Import
import signal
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
from apscheduler.schedulers.background import BackgroundScheduler


def nc_exception(e, *args):
    """Handle Nextcloud exceptions and log critical errors for 404 status codes."""
    if e.status_code == 404:
        logger.critical(f"The object {args} was not found.", status=e.status_code)


def init_nc(cfg):
    """Initialize and authenticate Nextcloud connection using configuration settings."""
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
                f"The provided urls is not https: {ucheck.scheme} Please provide the url in https"
            )

        req = Request(url)
        urlopen(req)
    except HTTPError as e:
        # do something
        print(f"Error code: {e.code}")
    except URLError as e:
        # do something
        print(f"Reason: {e.reason}")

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
    return nc


def get_local_path(cfg):
    """Get and validate the local directory path from configuration."""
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
    """Retrieve list of non-hidden files from the local directory."""
    files = Path(local_path).glob("*")
    # find only files, exclue hidden files on *nix systems, reduce to filename
    files = [f for f in files if f.is_file() and not str(Path(f).name).startswith(".")]

    logger.info(f"The local directory contains {len(files)} files.")
    return files


def get_remote_files(nc, cfg):
    """Retrieve list of files from the remote Nextcloud directory."""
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

    logger.info(f"The local directory contains {len(files)} files.")
    return files


def sync_files(nc, cfg):
    """Synchronize files from Nextcloud to local directory and handle cleanup."""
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
                try:
                    dlfile = nc.files.download(f)
                    newfile.write_bytes(dlfile)
                    downloaded_files += 1
                except NextcloudException as e:
                    logger.error(f"Failed to download file {f.name}")
                    nc_exception(e, f.name)
                except Exception as e:
                    logger.error(f"Unexpected error downloading file {f.name}: {e}")
        else:
            logger.info("The file already exists and will be skipped.", file=f.name)
            skipped_files += 1

    # Archiv files no longer in the next cloud
    # only run if remote files are found, else assume something went wrong and don't perform a clean up
    archived_files =0
    deleted_files = 0
    if len(remote_files) > 0:
        cleanup_mode = cfg.getvalue("LocalCleanUp", "Mode")
        logger.info(f"Cleanup Mode: {cleanup_mode}")
        rfiles = [rf.name for rf in remote_files]
        cleanup_files = [
            f for f in local_files if Path(f).name not in rfiles
        ]  # f.name not in if local_files:
        if cleanup_mode.lower() == "archive" and len(cleanup_files) > 0:
            logger.info("Archiving no longer used files")
            Path(local_path / "archive").mkdir(parents=True, exist_ok=True)
            for cf in cleanup_files:
                logger.info(f"Archiving file {Path(cf)}")
                newpath = Path(local_path / "archive") / Path(cf).name
                Path(cf).rename(newpath)
                # set modified time to track age of cleanup file
                os.utime(
                    newpath, (datetime.now().timestamp(), datetime.now().timestamp())
                )
                archived_files+=1

            # Get archived files older than 10 days
            archive_path = Path(local_path / "archive")
            current_time = datetime.now().timestamp()
            cutoff_time = current_time - timedelta(days=10).total_seconds()
            archiv_files = [
                f
                for f in archive_path.glob("*")
                if f.is_file() and f.stat().st_mtime < cutoff_time
            ]
            logger.info(
                f"Found {len(archiv_files)} archived files older than 10 days"
            )
            for af in archiv_files:
                logger.info(f"Delete file {Path(af).name}")
                if af.exists():
                    af.unlink()
                deleted_files+=1

        elif cleanup_mode.lower() == "delete" and len(cleanup_files) > 0:
            logger.info("Deleting files")
            for cf in cleanup_files:
                logger.info(f"Delete file {Path(cf)}")
                if cf.exists():
                    cf.unlink()

    # cleanup archived files

    logger.info(
        "Sync completed. Number of files:",
        downloaded=downloaded_files,
        skipped=skipped_files,
    )
    ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    logger.info(f"Finished Sync at {ts}")
    cfg.setcfvalue("Sync", "lastsync", ts)
    status = (f"{datetime.now().strftime("%d.%m.%Y %H:%M:%S")} - Sync completed. Downloaded: {downloaded_files}; skipped: {skipped_files}; archived: {archived_files}; deleted({cleanup_mode}): {deleted_files}")
    logger.info(status)
    #print status for pm2
    print(status)



def init_nctask(cfg):
    """Initialize Nextcloud task and execute operation based on configured mode."""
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
    #print("Task completed. waiting for next task...")    
            

def main():
    """Main entry point: load configuration, initialize logging, and start sync task."""

    #register the signal with Signal handler
    signal.signal(signal.SIGINT,SignalHandler_SIGINT)
    
#infinite signal from which we have to escape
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
    level = logger.level
    logger.setLevel(logging.INFO)
    logger.info("Config File", version=cfg.getvalue("General", "Version"))
    
    #init_nctask(cfg)    
    scheduler = BackgroundScheduler()
    sync_intervall=cfg.getvalue('Sync', 'intervall')
    scheduler.add_job(init_nctask, 'interval',[cfg], minutes=int(sync_intervall))
    scheduler.start()     
    pm2_info_log(f"Programm sucessfully started. Beginning sync now! The intervall is {sync_intervall}.")
    #switch to standard logging. 
    logger.setLevel(level)
    #run frist sync
    for job in scheduler.get_jobs():
        job.modify(next_run_time=datetime.now())
    #last_print_date =datetime.now()
    global sync
    sync = True
    while sync:
        # #print out status every 1 minutes
        # if datetime.now() - last_print_date >= timedelta(minutes=10):
        #     last_print_date = datetime.now()
        #     scheduler.print_jobs()
        pass

    logger.setLevel(logging.INFO)
    pm2_info_log("Stopp signal recieved. Stopping syncing... bye!")


########### Supporting functions ###########


def initiate_logging(cfg):
    """Set up and configure the logging system using configuration settings."""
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
        log_level = "ERROR"

    logging.setLoggerClass(log.Logger)
    global logger
    logger = logging.getLogger(__name__)
    log.Logger.configLoging(logger, level=log_level)
    return logger


def get_yesno(question: str):
    """Prompt user with a yes/no question and return True for yes, False for no."""
    while True:
        user_input = input(f"{question} (yes/no) ")
        if user_input.lower().strip() in ["yes", "y", "ja", "j", "continue", "c"]:
            return True
        elif user_input.lower().strip() in ["no", "n", "nein", "abort", "a"]:
            return False
        else:
            print("Invalid Input. Please enter yes or no (y/n)!")


def get_answer(question: str) -> bool:
    """Prompt user with a question and return their input."""
    while True:
        user_input = input(question)
        if user_input is not None:
            return user_input
        else:
            print("Please provide a value!")


def setup(cf):
    """Run initial setup configuration for the application."""
    # use Version to manage update and ensure consistency
    cf.setupcf()

#signalhandler to stop programm
def SignalHandler_SIGINT(SignalNumber,Frame):
    """Signal handler for SIGINT (Ctrl+C/stop from PM2) interrupt."""

    global sync
    sync = False

def pm2_info_log(text):
    """Logs a message to both stdout and the logger at INFO level."""
    print (text)
    logger.info(text)


if __name__ == "__main__":
    # Settings are handlet in the main class
    # Path to config file could be passed to main if necessary
    main()
