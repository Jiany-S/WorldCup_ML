"""Logging setup helpers."""

from __future__ import annotations

import logging


def get_logger(name: str = "wc26", level: int = logging.INFO) -> logging.Logger:
    """Create a standard stream logger for project scripts."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger
