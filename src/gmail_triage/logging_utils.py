"""Logging configuration and utilities"""

import logging
from pathlib import Path
from rich.logging import RichHandler

from .config import Config


def setup_logging(config: Config) -> logging.Logger:
    """Setup logging with both file and console handlers"""

    # Create logs directory if it doesn't exist
    log_file_path = Path(config.log_file)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    # Create a detailed file formatter
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # File handler with detailed format
    file_handler = logging.FileHandler(config.log_file, encoding='utf-8')
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)  # Always capture DEBUG+ to file

    # Console handler with rich formatting (no emojis for Windows compatibility)
    console_handler = RichHandler(
        rich_tracebacks=True,
        show_path=False,
        markup=True,
        show_time=True
    )
    console_handler.setLevel(config.log_level)

    logging.basicConfig(
        level=logging.DEBUG,  # Capture everything at root level
        format="%(message)s",
        datefmt="[%X]",
        handlers=[console_handler, file_handler]
    )

    logger = logging.getLogger("gmail_triage")
    logger.info("=" * 80)
    logger.info("Gmail Triage Session Started")
    logger.info("=" * 80)

    return logger
