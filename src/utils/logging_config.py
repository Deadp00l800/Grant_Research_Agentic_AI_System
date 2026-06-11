"""
Logging configuration shared across the system.

Uses TimedRotatingFileHandler so logs rotate daily and are kept for 30 days
(Phase 7.3), while also echoing to stdout so cron/Docker logs capture output.
"""

from __future__ import annotations

import logging
import os
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


def setup_logging(log_dir: str = "logs", log_level: str = "INFO") -> logging.Logger:
    """Configure and return the root application logger.

    Idempotent: calling this multiple times (e.g. in tests) will not add
    duplicate handlers.
    """
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("grant_research")
    logger.setLevel(log_level.upper())

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = TimedRotatingFileHandler(
        filename=os.path.join(log_dir, "grant_research.log"),
        when="midnight",
        backupCount=30,  # Phase 7.3: keep 30 days of history
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
