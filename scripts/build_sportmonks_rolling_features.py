"""Build leakage-safe rolling Sportmonks team features from fixture-team rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

ROLLING_COLUMNS = [
    "date",
    "team_id",
    "team_name",
    "prior_matches",
    "goals_for_per_match",
    "goals_against_per_match",
    "xg_for_per_match",
    "xg_against_per_match",
    "xg_diff_per_match",
    "shots_for_per_match",
    "shots_against_per_match",
    "shots_on_target_for_per_match",
    "shots_on_target_against_per_match",
    "possession_pct_avg",
    "corners_for_per_match",
    "corners_against_per_match",
    "cards_for_per_match",
    "cards_against_per_match",
    "pressure_for_per_match",
    "pressure_against_per_match",
    "lineup_coverage_rate",
    "xg_coverage_rate",
    "pressure_coverage_rate",
    "sportmonks_coverage_score",
    "leakage_safe",
    "source",
]

PER_MATCH_PAIRS = [
    ("goals_for", "goals_for_per_match"),
    ("goals_against", "goals_against_per_match"),
    ("xg_for", "xg_for_per_match"),
    ("xg_against", "xg_against_per_match"),
    ("shots_for", "shots_for_per_match"),
    ("shots_against", "shots_against_per_match"),
    ("shots_on_target_for", "shots_on_target_for_per_match"),
    ("shots_on_target_against", "shots_on_target_against_per_match"),
    ("corners_for", "corners_for_per_match"),
    ("corners_against", "corners_against_per_match"),
    ("pressure_for", "pressure_for_per_match"),
    ("pressure_against", "pressure_against_per_match"),
]


def build_rolling_features(
    team_match_features: str | Path,
    *,
    window_matches: int = 5,
    as_of_date: str = "2026-06-10",
) -> pd.DataFrame:
    """Build rolling features using strictly earlier matches only."""
    frame = pd.read_csv(team_match_features)
    if frame.empty:
        return pd.DataFrame(columns=ROLLING_COLUMNS)
    frame = frame.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame[frame["date"].notna()].copy()
    cutoff = pd.to_datetime(as_of_date)
    frame = frame[frame["date"] <= cutoff].copy()
    if frame.empty:
        return pd.DataFrame(columns=ROLLING_COLUMNS)
    for col in _numeric_columns():
        if col in frame.columns:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    for col in ("has_lineups", "has_xg", "has_pressure"):
        if col in frame.columns:
            frame[col] = frame[col].map(_bool_value).astype(float)

    rows: list[dict[str, object]] = []
    frame = frame.sort_values(["team_id", "date", "provider_fixture_id"])
    for _, match in frame.iterrows():
        team_id = match["team_id"]
        prior = frame[(frame["team_id"].eq(team_id)) & (frame["date"] < match["date"])].tail(window_matches)
        row = {
            "date": match["date"].date().isoformat(),
            "team_id": team_id,
            "team_name": match.get("team_name"),
            "prior_matches": int(len(prior)),
            "leakage_safe": True,
            "source": "sportmonks",
        }
        for source_col, output_col in PER_MATCH_PAIRS:
            row[output_col] = _mean(prior, source_col)
        row["xg_diff_per_match"] = _diff(row.get("xg_for_per_match"), row.get("xg_against_per_match"))
        row["possession_pct_avg"] = _mean(prior, "possession_pct_for")
        row["cards_for_per_match"] = _sum_mean(prior, ["yellow_cards_for", "red_cards_for"])
        row["cards_against_per_match"] = _sum_mean(prior, ["yellow_cards_against", "red_cards_against"])
        row["lineup_coverage_rate"] = _mean(prior, "has_lineups")
        row["xg_coverage_rate"] = _mean(prior, "has_xg")
        row["pressure_coverage_rate"] = _mean(prior, "has_pressure")
        row["sportmonks_coverage_score"] = _mean(prior, "sportmonks_coverage_score")
        rows.append(row)
    return pd.DataFrame(rows, columns=ROLLING_COLUMNS)


def _numeric_columns() -> list[str]:
    return [
        "goals_for",
        "goals_against",
        "xg_for",
        "xg_against",
        "shots_for",
        "shots_against",
        "shots_on_target_for",
        "shots_on_target_against",
        "possession_pct_for",
        "corners_for",
        "corners_against",
        "yellow_cards_for",
        "yellow_cards_against",
        "red_cards_for",
        "red_cards_against",
        "sportmonks_coverage_score",
        "pressure_for",
        "pressure_against",
    ]


def _mean(frame: pd.DataFrame, column: str) -> float | None:
    if frame.empty or column not in frame.columns:
        return None
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    if values.empty:
        return None
    return round(float(values.mean()), 6)


def _sum_mean(frame: pd.DataFrame, columns: list[str]) -> float | None:
    if frame.empty or any(col not in frame.columns for col in columns):
        return None
    values = frame[columns].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1).dropna()
    if values.empty:
        return None
    return round(float(values.mean()), 6)


def _diff(left: object, right: object) -> float | None:
    if left is None or right is None or pd.isna(left) or pd.isna(right):
        return None
    return round(float(left) - float(right), 6)


def _bool_value(value: object) -> bool:
    if value is None or pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y"}
    return bool(value)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks rolling feature building."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-match-features", default=str(data_dir("processed", "sportmonks_team_match_features.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_team_rolling_features.csv")))
    parser.add_argument("--window-matches", type=int, default=5)
    parser.add_argument("--as-of-date", default="2026-06-10")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write leakage-safe rolling Sportmonks features."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        features = build_rolling_features(
            args.team_match_features,
            window_matches=args.window_matches,
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            features,
            args.output,
            artifact_type="sportmonks_team_rolling_features",
            source_paths=[args.team_match_features],
            params={"window_matches": args.window_matches, "as_of_date": args.as_of_date},
            overwrite=True,
        )
        print(f"wrote Sportmonks rolling features to {Path(args.output).resolve()}")
        print(f"rolling rows: {len(features)}")
        print("leakage_safe: true; rolling windows use strictly earlier matches only")

    run_script("wc26.build_sportmonks_rolling_features", _run)


if __name__ == "__main__":
    main()
