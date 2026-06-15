import logging
import logging.handlers
from pathlib import Path
from app.core.config import settings

# Create logs directory
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Configure root logger
root_logger = logging.getLogger()
root_logger.setLevel(logging.DEBUG)

# Console handler - INFO level
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
console_handler.setFormatter(console_formatter)
root_logger.addHandler(console_handler)

# File handler - DEBUG level (all logs)
file_handler = logging.handlers.RotatingFileHandler(
    "logs/app.log",
    maxBytes=10485760,  # 10MB
    backupCount=10,
)
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
)
file_handler.setFormatter(file_formatter)
root_logger.addHandler(file_handler)

# Error file handler - ERROR level only
error_handler = logging.handlers.RotatingFileHandler(
    "logs/error.log",
    maxBytes=10485760,  # 10MB
    backupCount=10,
)
error_handler.setLevel(logging.ERROR)
error_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
)
error_handler.setFormatter(error_formatter)
root_logger.addHandler(error_handler)

# Auth logger - INFO level for authentication events
auth_handler = logging.handlers.RotatingFileHandler(
    "logs/auth.log",
    maxBytes=10485760,  # 10MB
    backupCount=10,
)
auth_handler.setLevel(logging.INFO)
auth_formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(message)s"
)
auth_handler.setFormatter(auth_formatter)

auth_logger = logging.getLogger("app.auth")
auth_logger.addHandler(auth_handler)

# Get logger instances
app_logger = logging.getLogger("app")
db_logger = logging.getLogger("app.db")
auth_logger = logging.getLogger("app.auth")
