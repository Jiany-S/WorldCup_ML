"""Team rating/ranking covariate ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns


DEFAULT_COLUMN_MAP = {
    "date": "date",
    "team": "team",
    "rating": "rating",
    "ranking": "rating_rank",
    "rating_rank": "rating_rank",
}
REQUIRED_CANONICAL_COLUMNS = {"date", "team"}


def load_team_ratings_csv(
    path: str | Path,
    column_map: Mapping[str, str] | None = None,
    alias_map: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Load team rating/ranking snapshots into canonical columns."""
    raw = pd.read_csv(path)
    effective_map = {**DEFAULT_COLUMN_MAP, **dict(column_map or {})}
    present_source_cols = [col for col in effective_map if col in raw.columns]
    renamed = raw[present_source_cols].rename(columns={col: effective_map[col] for col in present_source_cols})

    missing = REQUIRED_CANONICAL_COLUMNS - set(renamed.columns)
    if missing:
        raise ValueError(f"Missing required rating columns: {sorted(missing)}")
    if not {"rating", "rating_rank"}.intersection(renamed.columns):
        raise ValueError("Ratings input must include at least one of rating or rating_rank")

    out = renamed.copy()
    out["date"] = pd.to_datetime(out["date"], errors="raise").dt.date
    out = normalize_team_columns(out, columns=("team",), alias_map=alias_map)
    if out.duplicated(["date", "team"]).any():
        duplicates = out.loc[out.duplicated(["date", "team"], keep=False), ["date", "team"]]
        raise ValueError(f"Duplicate rating snapshots for team/date: {duplicates.to_dict(orient='records')}")

    if "rating" in out.columns:
        out["rating"] = pd.to_numeric(out["rating"], errors="raise")
    if "rating_rank" in out.columns:
        out["rating_rank"] = pd.to_numeric(out["rating_rank"], errors="raise").astype("Int64")
    return out.sort_values(["team", "date"]).reset_index(drop=True)
