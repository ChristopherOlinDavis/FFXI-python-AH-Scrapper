"""Logger setup utility"""

from typing import Dict, Any
from pathlib import Path
from loguru import logger
import sys


def setup_logger(config: Dict[str, Any]) -> None:
    """
    Set up the logger with configuration from config file

    Args:
        config: Configuration dictionary containing logging settings
    """
    # Remove default logger
    logger.remove()

    # Get logging configuration
    logging_config = config.get("logging", {})
    log_level = logging_config.get("level", "INFO")
    log_file = logging_config.get("log_file", "logs/scraper.log")
    rotation = logging_config.get("rotation", "10 MB")
    retention = logging_config.get("retention", "30 days")

    # Create logs directory if it doesn't exist
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Add console handler with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True,
    )

    # Add file handler with rotation
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
        level=log_level,
        rotation=rotation,
        retention=retention,
        compression="zip",
    )

    logger.info(f"Logger initialized with level: {log_level}")
