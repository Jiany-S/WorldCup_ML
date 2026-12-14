"""Team rating/ranking covariate ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns


ACCEPTED_RATING_SOURCES = {"elo", "fifa", "manual"}
DEFAULT_COLUMN_MAP = {
    "date": "date",
    "team": "team",
    "rating": "rating",
    "ranking": "rating_rank",
    "rating_rank": "rating_rank",
    "source": "source",
    "confederation": "confederation",
    "rating_type": "rating_type",
    "last_match_id": "last_match_id",
    "as_of_date": "as_of_date",
}
REQUIRED_CANONICAL_COLUMNS = {"date", "team", "rating", "rating_rank", "source"}
TEMPLATE_MARKERS = ("example", "template", "placeholder")


def _looks_like_template(df: pd.DataFrame, path: str | Path | None = None) -> bool:
    if path is not None:
        path_text = Path(path).as_posix().lower()
        if "/data/templates/" in path_text or path_text.endswith("_template.csv"):
            return True
    if df.empty:
        return False
    text = df.astype(str).stack().str.lower()
    return text.str.contains("|".join(TEMPLATE_MARKERS), regex=True).any()


def _latest_rating_rows(ratings: pd.DataFrame, as_of_date: str | None) -> pd.DataFrame:
    out = ratings.copy()
    if as_of_date:
        cutoff = pd.to_datetime(as_of_date, errors="raise").date()
        out = out[out["date"] <= cutoff].copy()
        out["as_of_date"] = cutoff
        out = out.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)
    return out.sort_values(["team", "date"]).reset_index(drop=True)


def load_team_ratings_csv(
    path: str | Path,
    column_map: Mapping[str, str] | None = None,
    alias_map: Mapping[str, str] | None = None,
    as_of_date: str | None = None,
) -> pd.DataFrame:
    """Load team rating/ranking snapshots into canonical columns."""
    raw = pd.read_csv(path)
    if _looks_like_template(raw, path):
        raise ValueError("Team ratings input appears to contain template/example rows")

    effective_map = {**DEFAULT_COLUMN_MAP, **dict(column_map or {})}
    present_source_cols = [col for col in effective_map if col in raw.columns]
    renamed = raw[present_source_cols].rename(columns={col: effective_map[col] for col in present_source_cols})

    missing = REQUIRED_CANONICAL_COLUMNS - set(renamed.columns)
    if missing:
        raise ValueError(f"Missing required rating columns: {sorted(missing)}")

    out = renamed.copy()
    out["date"] = pd.to_datetime(out["date"], errors="raise").dt.date
    if "as_of_date" in out.columns:
        out["as_of_date"] = pd.to_datetime(out["as_of_date"], errors="coerce").dt.date
    out = normalize_team_columns(out, columns=("team",), alias_map=alias_map)
    if out.duplicated(["date", "team"]).any():
        duplicates = out.loc[out.duplicated(["date", "team"], keep=False), ["date", "team"]]
        raise ValueError(f"Duplicate rating snapshots for team/date: {duplicates.to_dict(orient='records')}")

    out["rating"] = pd.to_numeric(out["rating"], errors="raise")
    out["rating_rank"] = pd.to_numeric(out["rating_rank"], errors="raise").astype("Int64")
    out["source"] = out["source"].astype(str).str.strip().str.lower()
    invalid_sources = sorted(set(out["source"]) - ACCEPTED_RATING_SOURCES)
    if invalid_sources:
        raise ValueError(f"Unsupported rating sources: {invalid_sources}. Accepted: {sorted(ACCEPTED_RATING_SOURCES)}")
    if "rating_type" in out.columns:
        out["rating_type"] = out["rating_type"].astype(str).str.strip().str.lower()
    else:
        out["rating_type"] = out["source"]
    if "confederation" not in out.columns:
        out["confederation"] = pd.NA

    return _latest_rating_rows(out, as_of_date=as_of_date)
