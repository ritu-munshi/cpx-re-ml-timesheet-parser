"""
Logging configuration module.

This module sets up structured logging using structlog and configures the logging
format, processors, and output handlers.
"""

import logging
import logging.config
import sys
from pathlib import Path
from typing import Dict, Any
import structlog
import pythonjsonlogger
from datetime import datetime

from app.core.config import get_settings

settings = get_settings()

# Get log directory from settings or use default
log_dir = Path(settings.LOG_DIR if hasattr(settings, 'LOG_DIR') else "logs")
log_dir.mkdir(exist_ok=True)

# Get log file settings from settings or use defaults
LOG_FILE_MAX_BYTES = getattr(settings, 'LOG_FILE_MAX_SIZE_MB', 10) * 1024 * 1024  # Convert MB to bytes
LOG_FILE_BACKUP_COUNT = getattr(settings, 'LOG_FILE_BACKUP_COUNT', 5)

class RequestIdFilter(logging.Filter):
    """Filter to add request_id to log records."""

    def filter(self, record):
        record.request_id = getattr(record, "request_id", "-")
        return True


def configure_structlog():
    """Configure structlog for structured logging."""
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logging_config() -> Dict[str, Any]:
    """Get logging configuration dictionary."""
    # Get log level from environment variable, default to INFO
    log_level = settings.LOG_LEVEL.upper() if hasattr(
        settings, 'LOG_LEVEL') else "INFO"

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
            "json": {
                "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
                "format": "%(asctime)s %(name)s %(levelname)s %(message)s %(pathname)s %(lineno)d %(process)d %(thread)d %(request_id)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
                "json_ensure_ascii": False,
                "json_default": lambda obj: obj.isoformat() if isinstance(obj, datetime) else str(obj),
            },
        },
        "filters": {
            "request_id": {
                "()": "app.core.logging_config.RequestIdFilter",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "json" if settings.LOG_FORMAT.lower() == "json" else "default",
                "stream": sys.stdout,
                "filters": ["request_id"],
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "formatter": "json",
                "filename": str(log_dir / "app.log"),
                "maxBytes": LOG_FILE_MAX_BYTES,
                "backupCount": LOG_FILE_BACKUP_COUNT,
                "filters": ["request_id"],
            },
            "error_file": {
                "class": "logging.handlers.RotatingFileHandler",
                "formatter": "json",
                "filename": str(log_dir / "error.log"),
                "maxBytes": LOG_FILE_MAX_BYTES,
                "backupCount": LOG_FILE_BACKUP_COUNT,
                "level": "ERROR",
                "filters": ["request_id"],
            },
        },
        "loggers": {
            "": {
                "handlers": ["console", "file", "error_file"],
                "level": log_level,
                "propagate": True,
            },
            "app": {
                "handlers": ["console", "file", "error_file"],
                "level": log_level,
                "propagate": False,
            },
            "uvicorn": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
            "sqlalchemy.engine": {
                "handlers": ["console", "file"],
                "level": "WARNING",
                "propagate": False,
            },
        },
    }


def setup_logging():
    """Setup logging configuration."""
    configure_structlog()
    logging.config.dictConfig(get_logging_config())
 