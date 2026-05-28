"""Small parsing helpers shared by scripts and loaders."""

from __future__ import annotations


def parse_bool(value: object) -> bool:
    """Parse common boolean representations without treating every string as true."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        if value != value:
            raise ValueError("Cannot parse NaN as a boolean")
        return value != 0
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "t", "yes", "y"}:
            return True
        if normalized in {"0", "false", "f", "no", "n"}:
            return False
    raise ValueError(f"Cannot parse boolean value: {value!r}")
