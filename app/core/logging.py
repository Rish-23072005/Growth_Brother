"""
Logging configuration for the application.
Sets up structured logging with file and console handlers.
"""
import logging
import logging.handlers
from pythonjsonlogger import jsonlogger
from app.core.config import get_settings


def setup_logging() -> logging.Logger:
    """
    Configure application logging with JSON format.
    
    Returns:
        logging.Logger: Configured logger instance
    """
    settings = get_settings()
    
    # Create logs directory
    log_dir = settings.log_directory
    
    # Root logger
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, settings.log_level))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # JSON formatter
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s"
    )
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        settings.log_file,
        maxBytes=10_485_760,  # 10MB
        backupCount=10
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler for development
    if not settings.is_production:
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    return logger


logger = setup_logging()
