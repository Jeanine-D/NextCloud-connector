"""This programm connects your raspberry pi to a nextcloud instance and synchronises files down to a defined directory
For further info and license see: https://codeberg.org/Jeanine/NextCloud-connector"""

__version__ = "0.1"
__author__ = "Jeanine Dürst"

# Import
import signal
import os
import logging
import sys
from nc_py_api import Nextcloud, FsNode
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
from apscheduler.events import  EVENT_JOB_ERROR, EVENT_JOB_EXECUTED


def nc_exception(e, *args):
    print(e)
    """Handle Nextcloud exceptions and log critical errors for 404 status codes."""
    if e.status_code == 401:
        raise Exception(f"Status: {e.status_code}. Access to {e.info} is not allowed.")

    elif e.status_code == 404:
        raise Exception(f"Status: {e.status_code}. The object {args} was not found.")

    else:
        raise Exception(f"Status: {e.status_code}. Undefined error. See error msg.")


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

    logger.info(f"Url {url} read from config file")
    try:
        username = cfg.getvalue("NextCloud", "username")
        logger.info(f"username {username} read from config file")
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
    #     login = nc.perform_login()
    #     if login:
    #         logger.info(f"Sucessfully logged in with user {username}.")
    #     if not login:
    #         logger.critical(
    #             f"Login unsucessfull. Most likely user password error. Username used: {username}"
    #         )
    # except Exception as e:
    #     logger.error(e)
    #     print(sys.exc_info()[0])
    #     sys.exit(1)

    try:
        nc.capabilities

    except NextcloudException as ne:
        nc_exception(ne)
    

    return nc


def get_local_dir(cfg, folder):
    """Get and validate the local directory path from configuration."""
    # verify if local path exists:
    localdir = cfg.getvalue(folder, "local_dir")
    if localdir == "":
        # not syncing to home directory unless it's full path was provided.
        logger.critical(
            "No local path provided. If you want to sync to your home directory, provide full path."
        )
        sys.exit(1)
    else:
        local_path = Path(localdir)
        if local_path.is_absolute():
            logger.info(f"Absolute path {local_path} provied")
        else:
            local_path = Path(Path.home() / localdir)
            logger.info(f"Relative path {local_path} provided.")

    # Verify if local path exists
    if not Path(local_path).exists():
        logger.info(
            f"Local path {local_path} doesn't exist. Please provide correct path!"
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


def get_remote_files(nc, remote_dir):
    """Retrieve list of files from the remote Nextcloud directory."""
    if remote_dir == "" or remote_dir is None:
        logger.error("No remote directory was specified in the config file.")
        sys.exit(1)

    else:
        logger.info(f"Remote path: {remote_dir}")
        try:
            files = nc.files.listdir(remote_dir)
        except NextcloudException as e:
            nc_exception(e, remote_dir)
            sys.exit(1)

        # for f in files:
        #    print (f.name)

    logger.info(f"The local directory contains {len(files)} files.")
    return files


def download_files(nc, remote_files, local_files, local_path):
    # skip file that already exist:
    # download files that don't exist local:
    downloaded_files = 0
    skipped_files = 0
    for f in remote_files:
        if f.name not in [Path(lf).name for lf in local_files]:
            logger.info(f"Downloading file: {f.name}")
            newfile = Path(local_path / f.name)
            # check again if a file with that name already exists. to prevent an unwanted overwriting
            if newfile.exists():
                logger.error(
                    f"This file {newfile.name} already exists. This should not be happening"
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
            logger.info(f"The file {f.name} already exists and will be skipped.")
            skipped_files += 1
    return downloaded_files, skipped_files

def upload_files(nc, remote_files, local_files, remote_dir):
    # skip file that already exist:
    # download files that don't exist local:
    uploaded_files = 0
    skipped_files = 0
    for f in local_files:
        filename = Path(f).name
        if filename not in  [rf.name for rf in remote_files]:
            logger.info(f"Uploading file: {f.name}")

            # # check again if a file with that name already exists. to prevent an unwanted overwriting
            # if len(files)>=0:
            #      logger.error(
            #          f"This file {filename} already exists. This should not be happening"
            #      )
            # else:
            #try:
            # with open(f, "rb") as f:
            #  file= f.read()
            upload_path = remote_dir+'/'+filename
            nc.files.upload_stream(upload_path,Path(f))
            uploaded_files += 1
            # except NextcloudException as e:
            #     logger.error(f"Failed to upload file {f.name}")
            #     nc_exception(e, f.name)
            # except Exception as e:
            #     logger.error(f"Unexpected error uploading file {f.name}: {e}")
        else:
            logger.info(f"The file {f.name} already exists and will be skipped.")
            skipped_files += 1
    return uploaded_files, skipped_files

def archive_local_files(cfg,folder ,remote_files, local_files, local_dir):
    archived_files =0
    deleted_files = 0
    cleanup_mode = cfg.getvalue(folder, "cleanup_mode")
    #only clean-up if remote files exist
    if len(remote_files) > 0:
        #cleanup_mode = cfg.getvalue(folder, "cleanup_mode")
        logger.info(f"Cleanup Mode: {cleanup_mode}")
        rfiles = [rf.name for rf in remote_files]
        cleanup_files = [
            f for f in local_files if Path(f).name not in rfiles
        ]  # f.name not in if local_files:
        if cleanup_mode.lower() == "archive" and len(cleanup_files) > 0:
            logger.info("Archiving no longer used files")
            Path(local_dir / "archive").mkdir(parents=True, exist_ok=True)
            for cf in cleanup_files:
                logger.info(f"Archiving file {Path(cf)}")
                newpath = Path(local_dir / "archive") / Path(cf).name
                Path(cf).rename(newpath)
                # set modified time to track age of cleanup file
                os.utime(
                    newpath, (datetime.now().timestamp(), datetime.now().timestamp())
                )
                archived_files+=1

            # Get archived files older than 10 days
            archive_path = Path(local_dir / "archive")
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
    return archived_files, deleted_files, cleanup_mode

def create_remote_folder(nc, path, newfolder):
    result = nc.files.find(["eq", "name", "archive"], path)
    if len(result) >1:
        print("More than one archive folder found. Please check your next cloud instance!")
    if len(result) ==0:
        logger.info("Archive folder not found.")
        try:
            nc.files.mkdir(newfolder)
        except Exception as e:
            print(e)
    if len(result) ==1:
        logger.info("Archive folder found.")

def archive_remote_files(cfg,nc,folder ,remote_files, local_files, remote_dir):
    archived_files =0
    deleted_files = 0
    cleanup_mode = cfg.getvalue(folder, "cleanup_mode")
    #only do clean-up if local_files exist
    if len(local_files) > 0:
        #cleanup_mode = cfg.getvalue(folder, "cleanup_mode")
        logger.info(f"Cleanup Mode: {cleanup_mode}")
        archive_dir = f"{remote_dir}/archive"
        lfiles = [Path(lf).name for lf in local_files]
        cleanup_files = [f for f in remote_files if f.name not in lfiles ]
        if cleanup_mode.lower() == "archive" and len(cleanup_files) > 0:
            logger.info("Archiving no longer used files")
            #check for archive folder and create one if necessary
            archive_folder = nc.files.find(["eq", "name", "archive"], 'PotD')
            print(archive_folder)
            print(len(archive_folder))
            if len(archive_folder) >1:
                logger.info("More than one archive folder found. Please check your next cloud instance!")
            if len(archive_folder) ==0:
                logger.info("Archive folder not found. Creating it")
                create_remote_folder(nc, remote_dir, archive_dir)
            if len(archive_folder) ==1:
                logger.info("Archive folder found.")
            for cf in cleanup_files:
                logger.info(f"Archiving file {cf.name}")
                #current_time = datetime.now().timestamp()
                #cutoff_time = current_time - timedelta(days=10).total_seconds()
                nc.files.move(f"{remote_dir}/{cf.name}", f"{remote_dir}/archive/{datetime.now().strftime('%Y-%m-%d')}_{cf.name}")
                archived_files+=1

            # Get archived files older than 10 days
            #archived_files = get_remote_files(nc, archive_dir)


        # rfiles = [rf.name for rf in remote_files]
        # cleanup_files = [
        #     f for f in local_files if Path(f).name not in rfiles
        # ]  # f.name not in if local_files:
        # if cleanup_mode.lower() == "archive" and len(cleanup_files) > 0:
        #     logger.info("Archiving no longer used files")
        #     Path(local_path / "archive").mkdir(parents=True, exist_ok=True)
        #     for cf in cleanup_files:
        #         logger.info(f"Archiving file {Path(cf)}")
        #         newpath = Path(local_path / "archive") / Path(cf).name
        #         Path(cf).rename(newpath)
        #         # set modified time to track age of cleanup file
        #         os.utime(
        #             newpath, (datetime.now().timestamp(), datetime.now().timestamp())
        #         )
        #         archived_files+=1

        #     # Get archived files older than 10 days
        #     archive_path = Path(local_path / "archive")
        #     current_time = datetime.now().timestamp()
        #     cutoff_time = current_time - timedelta(days=10).total_seconds()
        #     archiv_files = [
        #         f
        #         for f in archive_path.glob("*")
        #         if f.is_file() and f.stat().st_mtime < cutoff_time
        #     ]
        #     logger.info(
        #         f"Found {len(archiv_files)} archived files older than 10 days"
        #     )
        #     for af in archiv_files:
        #         logger.info(f"Delete file {Path(af).name}")
        #         if af.exists():
        #             af.unlink()
        #         deleted_files+=1

        # elif cleanup_mode.lower() == "delete" and len(cleanup_files) > 0:
        #     logger.info("Deleting files")
        #     for cf in cleanup_files:
        #         logger.info(f"Delete file {Path(cf)}")
        #         if cf.exists():
        #             cf.unlink()
    return archived_files, deleted_files, cleanup_mode




def sync_files(nc, cfg, folder):
    """Synchronize files from Nextcloud to local directory and handle cleanup."""
    operation_mode= cfg.getvalue(folder,'operation_mode')
    # create Nextcloud client instance class
    # nc = Nextcloud(nextcloud_url="https://cloud.fam-duersts.de/", nc_auth_user="PicSync", nc_auth_pass="DjRdr-t4rHc-SkTcp-n6TQB-j9WbZ")
    local_dir = get_local_dir(cfg, folder)
    remote_dir = cfg.getvalue(folder, "remote_dir")
    local_files = get_local_files(local_dir)
    remote_files = get_remote_files(nc, remote_dir)
    # Archiv files no longer in the next cloud
    # only run if remote files are found, else assume something went wrong and don't perform a clean up
    
    uploaded_files = 0
    downloaded_files = 0
    skipped_files = 0
    archived_files = 0
    deleted_files = 0
    cleanup_mode = ''

    # #process sync mode

    if operation_mode == 'SyncUp' or operation_mode=='Upload' or operation_mode=='Sync':
         uploaded_files, skipped_files =upload_files(nc, remote_files, local_files, remote_dir)

    if operation_mode == 'SyncDown' or operation_mode=='Download' or operation_mode=='Sync':
          downloaded_files, skipped_files = download_files(nc, remote_files, local_files, local_dir)
        
    #archive & cleanup or delete files
    if operation_mode == 'SyncDown' or operation_mode == 'SyncUp':
        if operation_mode == 'SyncDwon':
            archived_files, deleted_files, cleanup_mode = archive_local_files(cfg,folder ,remote_files, local_files, local_dir)
        elif operation_mode == 'SyncUp':
            archived_files, deleted_files, cleanup_mode = archive_remote_files(cfg,nc,folder ,remote_files, local_files, remote_dir)
    else:
        archived_files = 0
        deleted_files = 0
        cleanup_mode = 'n/a'

    ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    logger.info(f"Finished Sync at {ts}")
    cfg.setcfvalue("Sync", "lastsync", ts)
    status = (f"{datetime.now().strftime("%d.%m.%Y %H:%M:%S")} - Sync completed: {folder}. Uploladed: {uploaded_files}  Downloaded: {downloaded_files}; skipped: {skipped_files}; archived: {archived_files}; deleted({cleanup_mode}): {deleted_files}")
    logger.info(status)
    #print status for pm2
    print(status)

def init_nctask(cfg):
    """Initialize Nextcloud task and execute operation based on configured mode."""
    # Programm initialisation


    try:
        nc = init_nc(cfg)
    except Exception as e:
        logger.critical(e)
        sys.exit(1)


    #get all folders from config-file and process them
    folders = [f for f in cfg if f.startswith('folder')]
    for f in folders:
        sync_files(nc, cfg, f)
    #print("Task completed. waiting for next task...")    
            

def job_listener(event):
    if event.exception:
        logger.error(f"Job {event.job_id} failed: {event.exception}")
    else:
        logger.info(f"Job {event.job_id} completed successfully")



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
    logger.info(f"Config File Version: {cfg.getvalue("General", "Version")}")
    
    #init_nctask(cfg)    
    scheduler = BackgroundScheduler()
    sync_intervall=cfg.getvalue('Sync', 'intervall')
    scheduler.add_job(init_nctask, 'interval',[cfg], minutes=int(sync_intervall))
    scheduler.add_listener(job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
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


    # filename_apscheduler=log.get_logfile_path('apscheduler.log')
    # print (filename_apscheduler)
    # logging.basicConfig(filename=filename_apscheduler,
    #                 format='%(asctime)s %(message)s',
    #                 filemode='w')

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
