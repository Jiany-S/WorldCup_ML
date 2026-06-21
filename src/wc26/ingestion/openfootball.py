"""Working ingestion path for openfootball-like CSV data."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns
from wc26.schemas.match import MatchRecord


DEFAULT_COLUMN_MAP = {
    "date": "date",
    "competition": "competition",
    "home_team": "team_a",
    "away_team": "team_b",
    "home_goals": "goals_a",
    "away_goals": "goals_b",
}
DEFAULT_OPTIONAL_COLUMN_MAP = {
    "venue": "venue",
    "stage": "stage",
    "source_match_id": "source_match_id",
    "neutral_site": "neutral_site",
    "home_xg": "xg_a",
    "away_xg": "xg_b",
}


def load_openfootball_csv(
    path: str | Path,
    column_map: Mapping[str, str] | None = None,
    optional_column_map: Mapping[str, str] | None = None,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_csv",
) -> pd.DataFrame:
    """Load an openfootball-like CSV and return canonical match columns.

    Expected source columns (default map):
    - date
    - competition
    - home_team
    - away_team
    - home_goals
    - away_goals
    """
    effective_map = {**DEFAULT_COLUMN_MAP, **(dict(column_map) if column_map else {})}
    effective_optional_map = {
        **DEFAULT_OPTIONAL_COLUMN_MAP,
        **(dict(optional_column_map) if optional_column_map else {}),
    }
    raw = pd.read_csv(path)

    missing = [c for c in effective_map if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing required columns for openfootball CSV: {missing}")

    canonical = raw[list(effective_map.keys())].rename(columns=effective_map)
    for source_col, canonical_col in effective_optional_map.items():
        if source_col in raw.columns:
            canonical[canonical_col] = raw[source_col]

    canonical["date"] = pd.to_datetime(canonical["date"], errors="raise").dt.date
    canonical = normalize_team_columns(canonical, columns=("team_a", "team_b"), alias_map=alias_map)
    if "tournament" not in canonical.columns:
        canonical["tournament"] = canonical["competition"]
    if "city" not in canonical.columns:
        canonical["city"] = None
    if "country" not in canonical.columns:
        canonical["country"] = None
    canonical["source"] = source
    if "neutral_site" not in canonical.columns:
        canonical["neutral_site"] = True

    validated_rows = []
    for row in canonical.to_dict(orient="records"):
        record = MatchRecord(**{key: value for key, value in row.items() if key not in {"tournament", "city", "country"}})
        record_dict = record.model_dump()
        record_dict["tournament"] = row["tournament"]
        record_dict["city"] = row["city"]
        record_dict["country"] = row["country"]
        validated_rows.append(record_dict)
    out = pd.DataFrame(validated_rows)

    return out.sort_values("date").reset_index(drop=True)
