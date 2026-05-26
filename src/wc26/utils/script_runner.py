"""Helpers for consistent script execution, logging, and error handling."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

import pandas as pd

from wc26.utils.io import read_yaml
from wc26.utils.logging import get_logger

T = TypeVar("T")


def resolve_path(path: str | Path) -> Path:
    """Resolve a path to an absolute filesystem path."""
    return Path(path).expanduser().resolve()


def load_yaml_config(path: str | Path) -> dict[str, object]:
    """Load a YAML config with a script-friendly error message."""
    config_path = resolve_path(path)
    try:
        return read_yaml(config_path)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Could not load config file: {config_path}") from exc


def load_csv_frame(path: str | Path, **kwargs: object) -> pd.DataFrame:
    """Load a CSV file with clearer script-level error messages."""
    csv_path = resolve_path(path)
    try:
        return pd.read_csv(csv_path, **kwargs)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Could not load CSV file: {csv_path}") from exc


def run_script(script_name: str, action: Callable[[], T]) -> T:
    """Run a script action with consistent start/completion/error logging."""
    logger = get_logger(script_name)
    logger.info("Starting %s", script_name)
    try:
        result = action()
    except Exception:
        logger.exception("Failed while running %s", script_name)
        raise
    logger.info("Completed %s", script_name)
    return result
