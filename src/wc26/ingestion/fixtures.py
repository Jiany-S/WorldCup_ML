"""2026 fixture/group configuration ingestion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from wc26.utils.ids import canonical_fixture_id
from wc26.utils.io import read_yaml
from wc26.utils.parsing import parse_bool


REQUIRED_FIXTURE_COLUMNS = {"stage", "team_a", "team_b"}


def load_fixture_csv(path: str | Path) -> pd.DataFrame:
    """Load future fixture rows from CSV and add stable fixture IDs."""
    fixtures = pd.read_csv(path)
    return normalize_fixture_frame(fixtures)


def load_fixture_config(path: str | Path) -> pd.DataFrame:
    """Load fixture rows from a YAML config with a top-level fixtures list."""
    cfg = read_yaml(path)
    if "fixtures" not in cfg or not isinstance(cfg["fixtures"], list):
        raise ValueError("Fixture config must include a top-level fixtures list")
    return normalize_fixture_frame(pd.DataFrame(cfg["fixtures"]))


def normalize_fixture_frame(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize future fixture rows."""
    missing = REQUIRED_FIXTURE_COLUMNS - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns: {sorted(missing)}")

    out = fixtures.copy()
    if "date" in out.columns:
        try:
            out["date"] = pd.to_datetime(out["date"], errors="raise").dt.date
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid fixture date values") from exc
    else:
        out["date"] = pd.NaT
    if "neutral_site" not in out.columns:
        out["neutral_site"] = True
    out["neutral_site"] = out["neutral_site"].map(parse_bool)

    for col in ["group", "venue", "match_no"]:
        if col not in out.columns:
            out[col] = None
    if "fixture_id" not in out.columns:
        out["fixture_id"] = out.apply(_fixture_id_for_row, axis=1)
    return out[
        ["fixture_id", "match_no", "date", "stage", "group", "team_a", "team_b", "neutral_site", "venue"]
    ].reset_index(drop=True)


def _fixture_id_for_row(row: pd.Series) -> str:
    return canonical_fixture_id(
        fixture_date=row.get("date"),
        stage=row.get("stage"),
        team_a=row.get("team_a"),
        team_b=row.get("team_b"),
        match_no=row.get("match_no"),
        group=row.get("group"),
    )
