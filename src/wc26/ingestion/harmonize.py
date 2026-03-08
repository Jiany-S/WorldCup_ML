"""Centralized harmonization and team-name normalization hooks."""

from __future__ import annotations

from typing import Mapping, Sequence

import pandas as pd

DEFAULT_TEAM_ALIASES: dict[str, str] = {
    "usa": "United States",
    "us": "United States",
    "u.s.a.": "United States",
    "mex": "Mexico",
    "costa rica": "Costa Rica",
}


def normalize_team_name(name: str, alias_map: Mapping[str, str] | None = None) -> str:
    """Normalize team names using a default and optional override alias map."""
    merged_aliases = {**DEFAULT_TEAM_ALIASES, **(dict(alias_map) if alias_map else {})}
    base = " ".join(name.strip().split())
    key = base.lower()
    return merged_aliases.get(key, base)


def normalize_team_columns(
    df: pd.DataFrame,
    columns: Sequence[str] = ("team_a", "team_b"),
    alias_map: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Return a copy with normalized team columns."""
    out = df.copy()
    for col in columns:
        if col in out.columns:
            out[col] = out[col].astype(str).map(lambda x: normalize_team_name(x, alias_map=alias_map))
    return out
