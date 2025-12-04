import logging
import logging.handlers
from functools import wraps
from pathlib import Path
from platformdirs import user_log_dir
appname = "rpi-nc-connector"
appauthor = "Jeanine"

TRACE_LEVEL = 5
logging.addLevelName(TRACE_LEVEL, "TRACE")

def log_with_extra(func):
   """Decorator that wraps logging methods to handle extra keyword arguments."""
   @wraps(func)
   def wrapper(self, msg, *args, **kwargs):
       extra_info = {}
       for key, value in kwargs.items():
           extra_info[key] = value
       return func(self, msg, *args, extra=extra_info)
   return wrapper


class CustomFormatter(logging.Formatter):
   """Custom log formatter that appends extra fields to log messages."""
   def format(self, record):
       # Add extra fields to the message if they exist
       extra_fields = []
       for key, value in record.__dict__.items():
           # Skip standard LogRecord attributes
           if key not in ['name', 'msg', 'args', 'created', 'filename', 'funcName', 
                          'levelname', 'levelno', 'lineno', 'module', 'msecs', 
                          'message', 'pathname', 'process', 'processName', 'relativeCreated',
                          'thread', 'threadName', 'exc_info', 'exc_text', 'stack_info',
                          'asctime', 'taskName']:
               extra_fields.append(f"{key}={value}")
       
       # Format the base message
       base_message = super().format(record)
       
       # Append extra fields if any exist
       if extra_fields:
           return f"{base_message} [{', '.join(extra_fields)}]"
       return base_message


class Logger(logging.Logger):
   """Custom logger class with trace level support and extra field logging."""
   def __init__(self, name: str) -> None:
       super().__init__(name)
       self.propagate = False

   def configLoging(self,level=logging.ERROR):
       """Configure logger with console and file handlers."""
       self.setLevel(level)
       # Adding a console handler
       console_handler = ConsoleHandler()
       self.addHandler(console_handler)

       # Adding a file handler
       file_handler = CustomFileHandler()
       self.addHandler(file_handler)

   @log_with_extra
   def info(self, msg, *args, **kwargs):
       """Log an info level message with optional extra fields."""
       if self.isEnabledFor(logging.INFO):
           self._log(logging.INFO, msg, args, **kwargs)

   @log_with_extra
   def debug(self, msg, *args, **kwargs):
       """Log a debug level message with optional extra fields."""
       if self.isEnabledFor(logging.DEBUG):
           self._log(logging.DEBUG, msg, args, **kwargs)

   @log_with_extra
   def warning(self, msg, *args, **kwargs):
       """Log a warning level message with optional extra fields."""
       if self.isEnabledFor(logging.WARNING):
           self._log(logging.WARNING, msg, args, **kwargs)

   @log_with_extra
   def error(self, msg, *args, **kwargs):
       """Log an error level message with optional extra fields."""
       if self.isEnabledFor(logging.ERROR):
           self._log(logging.ERROR, msg, args, **kwargs)

   @log_with_extra
   def critical(self, msg, *args, **kwargs):
       """Log a critical level message with optional extra fields."""
       if self.isEnabledFor(logging.CRITICAL):
           self._log(logging.CRITICAL, msg, args, **kwargs)

   @log_with_extra
   def trace(self, msg, *args, **kwargs):
       """Log a trace level message with optional extra fields."""
       if self.isEnabledFor(TRACE_LEVEL):
           self._log(TRACE_LEVEL, msg, args, **kwargs)
   
   def setLevel(self, level):
       """Set the logging level for this logger."""
       return super().setLevel(level)


class ConsoleHandler(logging.StreamHandler):
   """Console handler with custom formatting for log output."""
   def __init__(self, level: int = logging.DEBUG) -> None:
       super().__init__()
       formatter = CustomFormatter(
           "%(asctime)s - %(levelname)s - %(message)s",
           datefmt="%m/%d/%Y %H:%M:%S",
       )
       self.setFormatter(formatter)
       self.setLevel(level)


class CustomFileHandler(logging.handlers.RotatingFileHandler):
   """Rotating file handler that creates a new log file at startup."""
   def __init__(self, log_file=None):
       #create directory if necessary
       #os default is used
       path = Path(user_log_dir(appname, appauthor))
       log_file = Path(path /"logfile.log")
       Path(log_file.parent).mkdir(parents=True, exist_ok=True)

       super().__init__(log_file, encoding="UTF-8",backupCount=10, maxBytes=100000000)
       formatter = CustomFormatter(
           "%(asctime)s - %(levelname)s - %(message)s",
           datefmt="%m/%d/%Y %H:%M:%S",
       )
       self.setFormatter(formatter)
       self.setLevel(logging.INFO)
       if Path(log_file).stat().st_size >0:
           #create new file at startup
           self.doRollover()



