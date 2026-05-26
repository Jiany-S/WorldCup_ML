"""Simple IO helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml


def read_yaml(path: str | Path) -> dict[str, Any]:
    """Read a YAML file into a dictionary."""
    path_obj = Path(path)
    if not path_obj.exists():
        raise FileNotFoundError(f"YAML config file not found: {path_obj}")
    with path_obj.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def ensure_parent_dir(path: str | Path) -> None:
    """Create parent directory for a path if needed."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def write_csv(df: pd.DataFrame, path: str | Path, index: bool = False) -> None:
    """Write a DataFrame to CSV, creating parent directories if required."""
    ensure_parent_dir(path)
    df.to_csv(path, index=index)


def read_csv(path: str | Path) -> pd.DataFrame:
    """Read CSV with default pandas behavior."""
    path_obj = Path(path)
    if not path_obj.exists():
        raise FileNotFoundError(f"CSV file not found: {path_obj}")
    return pd.read_csv(path_obj)
