"""Ingestion helpers for free historical international results CSV files."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns
from wc26.schemas.match import MatchRecord
from wc26.utils.parsing import parse_bool


REQUIRED_COLUMNS = ("date", "home_team", "away_team", "home_score", "away_score")
OPTIONAL_COLUMNS = ("tournament", "competition", "city", "country", "venue", "neutral", "source_match_id")
OUTPUT_COLUMNS = [
    "match_id",
    "date",
    "competition",
    "tournament",
    "city",
    "country",
    "team_a",
    "team_b",
    "goals_a",
    "goals_b",
    "neutral_site",
    "venue",
    "stage",
    "source",
    "source_match_id",
]


def _clean_optional_text(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _venue_from_row(row: pd.Series) -> str | None:
    venue = row.get("venue")
    if pd.notna(venue) and str(venue).strip():
        return str(venue).strip()
    parts = [row.get("city"), row.get("country")]
    text_parts = [str(part).strip() for part in parts if pd.notna(part) and str(part).strip()]
    return ", ".join(text_parts) if text_parts else None


def _parse_neutral(value: object) -> bool:
    if pd.isna(value) or str(value).strip() == "":
        return False
    return parse_bool(value)


def _source_match_id(row: pd.Series, source: str) -> str:
    existing = _clean_optional_text(row.get("source_match_id"))
    if existing:
        return existing
    parts = [
        source,
        row.get("date"),
        row.get("team_a"),
        row.get("team_b"),
        row.get("goals_a"),
        row.get("goals_b"),
        row.get("tournament"),
        row.get("city"),
        row.get("country"),
    ]
    digest = hashlib.sha1("|".join("" if pd.isna(part) else str(part) for part in parts).encode("utf-8")).hexdigest()[:16]
    return f"{source}_{digest}"


def normalize_international_results(
    raw: pd.DataFrame,
    *,
    alias_map: Mapping[str, str] | None = None,
    source: str = "international_results_csv",
    start_date: str | None = None,
    end_date: str | None = None,
    include_all_history: bool = False,
) -> pd.DataFrame:
    """Normalize common international results columns into canonical match rows.

    Rows with missing dates, teams, or scores are dropped before schema validation.
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in raw.columns]
    if missing:
        raise ValueError(f"Missing required international results columns: {missing}")

    working = raw.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce").dt.date
    working["goals_a"] = pd.to_numeric(working["home_score"], errors="coerce")
    working["goals_b"] = pd.to_numeric(working["away_score"], errors="coerce")
    working["team_a"] = working["home_team"]
    working["team_b"] = working["away_team"]

    if "tournament" in working.columns:
        working["tournament"] = working["tournament"].map(_clean_optional_text)
        working["competition"] = working["tournament"].fillna("International")
    elif "competition" not in working.columns:
        working["tournament"] = "International"
        working["competition"] = "International"
    else:
        working["competition"] = working["competition"].map(_clean_optional_text).fillna("International")
        working["tournament"] = working["competition"]

    if "neutral" in working.columns:
        working["neutral_site"] = working["neutral"].map(_parse_neutral)
    else:
        working["neutral_site"] = False

    for col in ("city", "country"):
        if col not in working.columns:
            working[col] = None
        working[col] = working[col].map(_clean_optional_text)
    working["venue"] = working.apply(_venue_from_row, axis=1)
    working["source"] = source
    if "source_match_id" not in working.columns:
        working["source_match_id"] = None
    if "stage" not in working.columns:
        working["stage"] = None

    required_non_null = ["date", "team_a", "team_b", "goals_a", "goals_b", "competition"]
    working = working.dropna(subset=required_non_null).copy()
    working["team_a"] = working["team_a"].astype(str).str.strip()
    working["team_b"] = working["team_b"].astype(str).str.strip()
    working["competition"] = working["competition"].astype(str).str.strip()
    working = working[(working["team_a"] != "") & (working["team_b"] != "") & (working["competition"] != "")]
    working["goals_a"] = working["goals_a"].astype(int)
    working["goals_b"] = working["goals_b"].astype(int)
    working = normalize_team_columns(working, columns=("team_a", "team_b"), alias_map=alias_map)
    working["source_match_id"] = working.apply(lambda row: _source_match_id(row, source), axis=1)

    if not include_all_history and start_date:
        start = pd.to_datetime(start_date, errors="raise").date()
        working = working[working["date"] >= start]
    if end_date:
        end = pd.to_datetime(end_date, errors="raise").date()
        working = working[working["date"] <= end]

    validated_rows: list[dict[str, object]] = []
    for row in working.to_dict(orient="records"):
        record = MatchRecord(
            date=row["date"],
            competition=row["competition"],
            team_a=row["team_a"],
            team_b=row["team_b"],
            goals_a=row["goals_a"],
            goals_b=row["goals_b"],
            neutral_site=row["neutral_site"],
            venue=row["venue"],
            stage=row["stage"],
            source=row["source"],
            source_match_id=row["source_match_id"],
        )
        record_dict = record.model_dump()
        record_dict["tournament"] = row["tournament"]
        record_dict["city"] = row["city"]
        record_dict["country"] = row["country"]
        validated_rows.append(record_dict)

    if not validated_rows:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)
    return pd.DataFrame(validated_rows)[OUTPUT_COLUMNS].sort_values("date").reset_index(drop=True)


def load_international_results_csv(
    path: str | Path,
    *,
    alias_map: Mapping[str, str] | None = None,
    source: str = "international_results_csv",
    start_date: str | None = None,
    end_date: str | None = None,
    include_all_history: bool = False,
) -> pd.DataFrame:
    """Load and normalize a free historical international results CSV."""
    return normalize_international_results(
        pd.read_csv(path),
        alias_map=alias_map,
        source=source,
        start_date=start_date,
        end_date=end_date,
        include_all_history=include_all_history,
    )
