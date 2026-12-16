import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logging(log_level: str = "INFO") -> None:
    """Configure console and file logging."""

    # Create logs directory
    log_directory = Path("logs")
    log_directory.mkdir(exist_ok=True)

    # Get application logger
    logger = logging.getLogger("aeroassist")
    logger.setLevel(log_level.upper())
    logger.propagate = False

    # Prevent duplicate handlers
    if logger.handlers:
        return

    # Log message format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # File handler with rotation

    file_handler = RotatingFileHandler(
        log_directory / "aeroassist.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)

    # Attach handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)