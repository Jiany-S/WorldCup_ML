"""Local OpenFootball World Cup snapshot normalization."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns
from wc26.utils.parsing import parse_bool


DEFAULT_TOURNAMENTS = (1986, 1990, 1994, 1998, 2002, 2006, 2010, 2014, 2018, 2022)
REQUIRED_RAW_COLUMNS = ("tournament_year", "date", "stage", "team_a", "team_b", "goals_a", "goals_b")
OUTPUT_COLUMNS = [
    "tournament_year",
    "date",
    "stage",
    "group",
    "team_a",
    "team_b",
    "goals_a",
    "goals_b",
    "neutral_site",
    "source",
    "source_match_id",
]


def _empty_world_cup_matches() -> pd.DataFrame:
    return pd.DataFrame(columns=OUTPUT_COLUMNS)


def _clean_optional_text(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _source_match_id(row: pd.Series, source: str) -> str:
    existing = _clean_optional_text(row.get("source_match_id"))
    if existing:
        return existing
    parts = [source, row.get("tournament_year"), row.get("date"), row.get("stage"), row.get("team_a"), row.get("team_b")]
    digest = hashlib.sha1("|".join("" if pd.isna(part) else str(part) for part in parts).encode("utf-8")).hexdigest()[:16]
    return f"{source}_{digest}"


def _parse_neutral(value: object) -> bool:
    if pd.isna(value) or str(value).strip() == "":
        return True
    return parse_bool(value)


def _candidate_files(raw_dir: Path, tournaments: Iterable[int]) -> list[Path]:
    candidates = [raw_dir / "world_cup_matches_raw.csv"]
    for year in tournaments:
        candidates.extend(
            [
                raw_dir / f"{year}.csv",
                raw_dir / f"worldcup_{year}.csv",
                raw_dir / f"world_cup_{year}.csv",
            ]
        )
    return candidates


def normalize_world_cup_matches(
    raw: pd.DataFrame,
    *,
    tournaments: Iterable[int] = DEFAULT_TOURNAMENTS,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_worldcup",
) -> pd.DataFrame:
    """Normalize local World Cup result rows into the world_cup_matches contract."""
    missing = [col for col in REQUIRED_RAW_COLUMNS if col not in raw.columns]
    if missing:
        raise ValueError(f"Missing required World Cup raw columns: {missing}")

    working = raw.copy()
    working["tournament_year"] = pd.to_numeric(working["tournament_year"], errors="coerce").astype("Int64")
    working["date"] = pd.to_datetime(working["date"], errors="coerce").dt.date
    working["goals_a"] = pd.to_numeric(working["goals_a"], errors="coerce")
    working["goals_b"] = pd.to_numeric(working["goals_b"], errors="coerce")
    if "group" not in working.columns:
        working["group"] = None
    if "neutral_site" in working.columns:
        working["neutral_site"] = working["neutral_site"].map(_parse_neutral)
    else:
        working["neutral_site"] = True
    if "source_match_id" not in working.columns:
        working["source_match_id"] = None

    required_non_null = ["tournament_year", "date", "stage", "team_a", "team_b", "goals_a", "goals_b"]
    working = working.dropna(subset=required_non_null).copy()
    working = working[working["tournament_year"].astype(int).isin({int(year) for year in tournaments})]
    working["stage"] = working["stage"].astype(str).str.strip()
    working["group"] = working["group"].map(_clean_optional_text)
    working["team_a"] = working["team_a"].astype(str).str.strip()
    working["team_b"] = working["team_b"].astype(str).str.strip()
    working = working[(working["stage"] != "") & (working["team_a"] != "") & (working["team_b"] != "")]
    working["goals_a"] = working["goals_a"].astype(int)
    working["goals_b"] = working["goals_b"].astype(int)
    working = normalize_team_columns(working, columns=("team_a", "team_b"), alias_map=alias_map)
    working["source"] = source
    working["source_match_id"] = working.apply(lambda row: _source_match_id(row, source), axis=1)

    if working.empty:
        return _empty_world_cup_matches()
    return working[OUTPUT_COLUMNS].sort_values(["tournament_year", "date", "source_match_id"]).reset_index(drop=True)


def load_openfootball_worldcup_snapshot(
    raw_dir: str | Path,
    *,
    tournaments: Iterable[int] = DEFAULT_TOURNAMENTS,
    allow_missing: bool = False,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_worldcup",
) -> pd.DataFrame:
    """Load local World Cup snapshots, preferring a normalized fallback CSV."""
    raw_path = Path(raw_dir)
    files = [path for path in _candidate_files(raw_path, tournaments) if path.exists()]
    if not files:
        message = (
            f"Missing OpenFootball World Cup snapshot under {raw_path}. "
            "Place world_cup_matches_raw.csv there or per-year CSV files such as 2022.csv."
        )
        if allow_missing:
            return _empty_world_cup_matches()
        raise FileNotFoundError(message)

    frames = [pd.read_csv(path) for path in files]
    raw = pd.concat(frames, ignore_index=True)
    return normalize_world_cup_matches(raw, tournaments=tournaments, alias_map=alias_map, source=source)
