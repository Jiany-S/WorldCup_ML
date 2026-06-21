"""Centralized harmonization and team-name normalization hooks."""

from __future__ import annotations

import re
import unicodedata
from typing import Mapping, Sequence

import pandas as pd

DEFAULT_TEAM_ALIASES: dict[str, str] = {
    "arg": "Argentina",
    "brasil": "Brazil",
    "cote d ivoire": "Ivory Coast",
    "congo dr": "Democratic Republic of the Congo",
    "costa rica": "Costa Rica",
    "croatia": "Croatia",
    "czech republic": "Czechia",
    "czechia": "Czechia",
    "england": "England",
    "espana": "Spain",
    "france": "France",
    "germany": "Germany",
    "ir iran": "Iran",
    "iran": "Iran",
    "ivory coast": "Ivory Coast",
    "korea republic": "South Korea",
    "dr congo": "Democratic Republic of the Congo",
    "mex": "Mexico",
    "netherlands": "Netherlands",
    "nigeria": "Nigeria",
    "north macedonia": "North Macedonia",
    "people s republic of china": "China PR",
    "portugal": "Portugal",
    "pr china": "China PR",
    "republic of ireland": "Republic of Ireland",
    "south korea": "South Korea",
    "spain": "Spain",
    "turkiye": "Turkey",
    "turkey": "Turkey",
    "u s": "United States",
    "u s a": "United States",
    "usa": "United States",
    "us": "United States",
    "u.s.a.": "United States",
    "united states of america": "United States",
    "wales": "Wales",
}


def _alias_key(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(name).strip())
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


def normalize_team_name(name: str, alias_map: Mapping[str, str] | None = None) -> str:
    """Normalize team names using a default and optional override alias map."""
    merged_aliases = {_alias_key(key): value for key, value in DEFAULT_TEAM_ALIASES.items()}
    merged_aliases.update({_alias_key(key): value for key, value in dict(alias_map or {}).items()})
    base = " ".join(str(name).strip().split())
    key = _alias_key(base)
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
