"""
Structured logging configuration for the application.
"""
import logging
import sys
from datetime import datetime


class CustomFormatter(logging.Formatter):
    """Custom log formatter with color support and structured output."""

    COLORS = {
        logging.DEBUG: "\033[36m",      # Cyan
        logging.INFO: "\033[32m",       # Green
        logging.WARNING: "\033[33m",    # Yellow
        logging.ERROR: "\033[31m",      # Red
        logging.CRITICAL: "\033[41m",   # Red background
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelno, self.RESET)
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        log_message = (
            f"{color}[{timestamp}] [{record.levelname:<8}] "
            f"[{record.name}:{record.lineno}] {record.getMessage()}{self.RESET}"
        )
        if record.exc_info:
            log_message += f"\n{self.formatException(record.exc_info)}"
        return log_message


def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """Create and configure a structured logger."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    if not logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(CustomFormatter())
        logger.addHandler(console_handler)

    logger.propagate = False
    return logger
