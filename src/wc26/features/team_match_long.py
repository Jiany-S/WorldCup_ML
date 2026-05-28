"""Team-match long table construction."""

from __future__ import annotations

import pandas as pd

from wc26.utils.ids import canonical_match_id


REQUIRED_COLUMNS = ["date", "competition", "team_a", "team_b"]
OUTPUT_COLUMNS = [
    "match_id",
    "date",
    "competition",
    "stage",
    "team",
    "opponent",
    "is_team_a",
    "goals_for",
    "goals_against",
    "xg_for",
    "xg_against",
    "result",
    "neutral_site",
    "venue",
    "source",
    "source_match_id",
    "match_weight",
]


def _result_for(goals_for: object, goals_against: object) -> str | None:
    if pd.isna(goals_for) and pd.isna(goals_against):
        return None
    if pd.isna(goals_for) or pd.isna(goals_against):
        raise ValueError("goals_a and goals_b must both be set or both be missing")
    if float(goals_for) > float(goals_against):
        return "win"
    if float(goals_for) < float(goals_against):
        return "loss"
    return "draw"


def _match_id_for(row: pd.Series) -> str:
    if "match_id" in row.index and not pd.isna(row["match_id"]) and str(row["match_id"]).strip():
        return str(row["match_id"]).strip()
    return canonical_match_id(
        match_date=row["date"],
        competition=row["competition"],
        team_a=row["team_a"],
        team_b=row["team_b"],
        source=row.get("source"),
        source_match_id=row.get("source_match_id"),
    )


def _match_weight_for(row: pd.Series, default_match_weight: float) -> float:
    value = row.get("match_weight", default_match_weight)
    if pd.isna(value):
        return float(default_match_weight)
    return float(value)


def build_team_match_long(matches: pd.DataFrame, default_match_weight: float = 1.0) -> pd.DataFrame:
    """Convert canonical match rows into one row per team per match."""
    missing = set(REQUIRED_COLUMNS) - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for team-match long build: {sorted(missing)}")

    rows: list[dict[str, object]] = []
    for row in matches.copy().itertuples(index=False):
        record = pd.Series(row._asdict())
        if record["team_a"] == record["team_b"]:
            raise ValueError("team_a and team_b must differ")

        goals_a = record.get("goals_a")
        goals_b = record.get("goals_b")
        xg_a = record.get("xg_a")
        xg_b = record.get("xg_b")
        match_id = _match_id_for(record)
        base_context = {
            "match_id": match_id,
            "date": record["date"],
            "competition": record["competition"],
            "stage": record.get("stage"),
            "neutral_site": record.get("neutral_site", True),
            "venue": record.get("venue"),
            "source": record.get("source"),
            "source_match_id": record.get("source_match_id"),
            "match_weight": _match_weight_for(record, default_match_weight),
        }
        rows.append(
            {
                **base_context,
                "team": record["team_a"],
                "opponent": record["team_b"],
                "is_team_a": True,
                "goals_for": goals_a,
                "goals_against": goals_b,
                "xg_for": xg_a,
                "xg_against": xg_b,
                "result": _result_for(goals_a, goals_b),
            }
        )
        rows.append(
            {
                **base_context,
                "team": record["team_b"],
                "opponent": record["team_a"],
                "is_team_a": False,
                "goals_for": goals_b,
                "goals_against": goals_a,
                "xg_for": xg_b,
                "xg_against": xg_a,
                "result": _result_for(goals_b, goals_a),
            }
        )

    if not rows:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)
    return (
        pd.DataFrame(rows)[OUTPUT_COLUMNS]
        .sort_values(["date", "match_id", "is_team_a"], ascending=[True, True, False])
        .reset_index(drop=True)
    )
