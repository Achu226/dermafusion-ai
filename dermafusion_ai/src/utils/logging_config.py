"""Centralized logging configuration for DermaFusion AI."""

import logging
import sys
from pathlib import Path


def setup_logging(
    level: str = "INFO",
    log_file: Path | None = None,
) -> logging.Logger:
    """Configure and return the application root logger.

    Parameters
    ----------
    level:
        Logging level name (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    log_file:
        Optional path to a log file.  Logs always go to stderr as well.

    Returns
    -------
    logging.Logger
        The configured root logger for the ``dermafusion`` namespace.
    """
    logger = logging.getLogger("dermafusion")
    if logger.handlers:
        # Already configured — avoid duplicate handlers on Streamlit re-runs.
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stderr)
    console.setFormatter(formatter)
    logger.addHandler(console)

    # Optional file handler
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger


# Default instance — importable as ``from src.utils.logging_config import logger``
logger = setup_logging()
