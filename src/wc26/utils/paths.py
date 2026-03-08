"""Path utilities for project-relative IO."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    """Return the repository root based on this file location."""
    return Path(__file__).resolve().parents[3]


def data_dir(*parts: str) -> Path:
    """Build a path under the data directory."""
    return project_root().joinpath("data", *parts)


def config_dir(*parts: str) -> Path:
    """Build a path under the config directory."""
    return project_root().joinpath("configs", *parts)
