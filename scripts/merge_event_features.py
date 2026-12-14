"""Merge optional event/xG team features into match and fixture rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


EVENT_TEAM_FEATURE_COLUMNS = [
    "xg_for_per90",
    "xg_against_per90",
    "shots_for_per90",
    "shots_against_per90",
    "goals_for_per90",
    "goals_against_per90",
    "xg_diff_per90",
    "avg_seconds_to_shot",
    "avg_seconds_to_goal",
    "directness_score",
    "event_source_coverage_score",
]
EVENT_DIFF_COLUMNS = [
    "xg_diff_a_minus_b",
    "shot_volume_diff_a_minus_b",
    "tempo_diff_a_minus_b",
    "event_coverage_diff_a_minus_b",
]


def _latest_static(features: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    cutoff = pd.to_datetime(as_of_date, errors="raise")
    working = features.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    working = working[working["date"] <= cutoff]
    return working.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)


def _rename_feature_cols(frame: pd.DataFrame, team_col: str, suffix: str) -> pd.DataFrame:
    rename = {"team": team_col}
    rename.update({col: f"team_{suffix}_{col}" for col in EVENT_TEAM_FEATURE_COLUMNS})
    return frame[["team", *EVENT_TEAM_FEATURE_COLUMNS]].rename(columns=rename)


def _merge_static(rows: pd.DataFrame, features: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    latest = _latest_static(features, as_of_date)
    left = _rename_feature_cols(latest, "team_a", "a")
    right = _rename_feature_cols(latest, "team_b", "b")
    return rows.merge(left, on="team_a", how="left").merge(right, on="team_b", how="left")


def _asof_one_side(rows: pd.DataFrame, features: pd.DataFrame, team_col: str, suffix: str) -> pd.DataFrame:
    left = rows.reset_index(names="_row_id").copy()
    left["date"] = pd.to_datetime(left["date"], errors="coerce").dt.as_unit("ns")
    right = features[["date", "team", *EVENT_TEAM_FEATURE_COLUMNS]].copy()
    right["date"] = pd.to_datetime(right["date"], errors="coerce").dt.as_unit("ns")
    right = right.rename(columns={"team": team_col})
    parts = []
    for team, team_rows in left.groupby(team_col, sort=False):
        team_features = right[right[team_col] == team].sort_values("date")
        if team_features.empty:
            missing = team_rows[["_row_id"]].copy()
            for col in EVENT_TEAM_FEATURE_COLUMNS:
                missing[f"team_{suffix}_{col}"] = pd.NA
            parts.append(missing)
            continue
        merged = pd.merge_asof(
            team_rows.sort_values("date"),
            team_features.sort_values("date"),
            on="date",
            by=team_col,
            direction="backward",
        )
        parts.append(
            merged[["_row_id", *EVENT_TEAM_FEATURE_COLUMNS]].rename(
                columns={col: f"team_{suffix}_{col}" for col in EVENT_TEAM_FEATURE_COLUMNS}
            )
        )
    return left.merge(pd.concat(parts, ignore_index=True), on="_row_id", how="left").drop(columns=["_row_id"])


def merge_event_features(rows: pd.DataFrame, team_event_features: pd.DataFrame, as_of_date: str | None = None) -> pd.DataFrame:
    """Merge latest available team event features into ordered team A/team B rows."""
    required_rows = {"date", "team_a", "team_b"}
    required_features = {"date", "team", *EVENT_TEAM_FEATURE_COLUMNS}
    missing_rows = required_rows - set(rows.columns)
    missing_features = required_features - set(team_event_features.columns)
    if missing_rows:
        raise ValueError(f"Missing row columns for event merge: {sorted(missing_rows)}")
    if missing_features:
        raise ValueError(f"Missing team event feature columns: {sorted(missing_features)}")

    out = _merge_static(rows, team_event_features, as_of_date) if as_of_date else _asof_one_side(rows, team_event_features, "team_a", "a")
    if not as_of_date:
        out = _asof_one_side(out, team_event_features, "team_b", "b")
    out["xg_diff_a_minus_b"] = out["team_a_xg_diff_per90"] - out["team_b_xg_diff_per90"]
    out["shot_volume_diff_a_minus_b"] = out["team_a_shots_for_per90"] - out["team_b_shots_for_per90"]
    out["tempo_diff_a_minus_b"] = out["team_b_avg_seconds_to_shot"] - out["team_a_avg_seconds_to_shot"]
    out["event_coverage_diff_a_minus_b"] = (
        out["team_a_event_source_coverage_score"] - out["team_b_event_source_coverage_score"]
    )
    for col in EVENT_DIFF_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for event-feature merges."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--team-event-features", default=str(data_dir("processed", "team_event_features.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "match_features_event_enriched.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--fixture-output", default=str(data_dir("processed", "fixture_prediction_input_event_enriched.csv")))
    parser.add_argument("--fixture-as-of-date", default="2026-06-10")
    parser.add_argument("--as-of-date", default=None)
    parser.add_argument("--skip-fixture-output", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run optional event feature merging."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        team_event_features = load_csv_frame(args.team_event_features, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures, parse_dates=["date"]) if Path(args.fixtures).exists() else None
        enriched = merge_event_features(matches, team_event_features, as_of_date=args.as_of_date)
        enriched_fixtures = (
            merge_event_features(fixtures, team_event_features, as_of_date=args.fixture_as_of_date)
            if fixtures is not None and not args.skip_fixture_output
            else None
        )
        write_csv_artifact(
            enriched,
            args.output,
            artifact_type="match_features_event_enriched",
            source_paths=[args.matches, args.team_event_features],
            params={"as_of_date": args.as_of_date},
            overwrite=True,
        )
        if enriched_fixtures is not None:
            write_csv_artifact(
                enriched_fixtures,
                args.fixture_output,
                artifact_type="fixture_prediction_input_event_enriched",
                source_paths=[args.fixtures, args.team_event_features],
                params={"fixture_as_of_date": args.fixture_as_of_date},
                overwrite=True,
            )
        print(f"wrote event-enriched match features to {Path(args.output).resolve()}")
        if enriched_fixtures is not None:
            print(f"wrote event-enriched fixture input to {Path(args.fixture_output).resolve()}")

    run_script("wc26.merge_event_features", _run)


if __name__ == "__main__":
    main()
