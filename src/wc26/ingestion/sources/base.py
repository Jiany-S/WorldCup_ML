"""Small protocol and helpers for optional data source adapters."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol


PLAYER_REQUIREMENTS_MESSAGE = "Optional player adapters require: pip install -r requirements-player.txt"


class SourceAdapterProtocol(Protocol):
    """Protocol for optional local-cache source adapters."""

    source_name: str

    def check_available(self) -> bool:
        """Return whether the adapter can be used in the current environment."""

    def fetch_raw(self, *args: object, **kwargs: object) -> Path:
        """Fetch raw data into a local cache directory."""

    def normalize_raw(self, raw_path: Path, output_path: Path) -> Path:
        """Normalize cached raw data into a local CSV artifact."""

    def source_metadata(self) -> dict[str, object]:
        """Return adapter metadata."""


def require_dependency(module_name: str) -> None:
    """Raise a clear error when an optional dependency is unavailable."""
    try:
        __import__(module_name)
    except ImportError as exc:
        raise RuntimeError(PLAYER_REQUIREMENTS_MESSAGE) from exc


def require_token(env_var: str) -> str:
    """Read a token from the environment or fail clearly."""
    token = os.getenv(env_var, "").strip()
    if not token:
        raise RuntimeError(f"{env_var} is not set. Put it in a local .env file or shell environment; never commit tokens.")
    return token


def ensure_cache_dir(path: str | Path) -> Path:
    """Create and return a local raw cache directory."""
    cache_dir = Path(path)
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir
