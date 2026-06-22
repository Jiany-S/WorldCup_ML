"""Summarize match, fixture, and optional player-data coverage."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.player_data import COVERAGE_COLUMNS, empty_coverage_report
from wc26.features.summary import summarize_match_features
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def _row(
    entity_type: str,
    entity_name: str,
    source: str,
    expected: list[str],
    present: list[str],
    missing: list[str],
    score: float,
    blocking: bool,
    notes: str,
) -> dict[str, object]:
    return {
        "entity_type": entity_type,
        "entity_name": entity_name,
        "source": source,
        "expected_fields": "|".join(expected),
        "present_fields": "|".join(present),
        "missing_fields": "|".join(missing),
        "coverage_score": round(float(score), 4),
        "blocking_for_report": bool(blocking),
        "notes": notes,
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for data coverage summaries."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--ratings", default=None, help="Optional canonical team ratings CSV.")
    parser.add_argument("--player-aggregates", default=None)
    parser.add_argument("--player-coverage", default=str(data_dir("processed", "data_coverage_report.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "data_coverage_report.csv")))
    parser.add_argument("--pre-tournament-cutoff", default="2026-06-10")
    return parser


def _fixture_teams(fixtures: pd.DataFrame) -> set[str]:
    return set(fixtures["team_a"].dropna().astype(str)) | set(fixtures["team_b"].dropna().astype(str))


def _latest_fixture_date(fixtures: pd.DataFrame) -> pd.Timestamp | None:
    if "date" not in fixtures.columns:
        return None
    dates = pd.to_datetime(fixtures["date"], errors="coerce").dropna()
    return dates.min() if not dates.empty else None


def main(argv: list[str] | None = None) -> None:
    """Run data coverage summary reporting."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures)
        summary = summarize_match_features(matches, fixtures)
        fixture_teams = _fixture_teams(fixtures)
        latest_match_date = pd.to_datetime(summary["latest_match_date"]) if summary["latest_match_date"] else None
        first_fixture_date = _latest_fixture_date(fixtures)
        cutoff_date = pd.to_datetime(args.pre_tournament_cutoff, errors="raise") if args.pre_tournament_cutoff else None
        leakage_reference = cutoff_date or first_fixture_date
        leakage = bool(latest_match_date is not None and leakage_reference is not None and latest_match_date > leakage_reference)
        cutoff_label = args.pre_tournament_cutoff or (
            str(first_fixture_date.date()) if first_fixture_date is not None else ""
        )
        rows = [
            _row(
                "match_history",
                "all",
                "match_features",
                ["date", "team_a", "team_b", "goals_a", "goals_b"],
                ["date", "team_a", "team_b", "goals_a", "goals_b"],
                [],
                1.0,
                False,
                f"{summary['matches']} match rows from {summary['date_min']} to {summary['date_max']}",
            ),
            _row(
                "fixture_team_match_history",
                "world_cup_2026",
                "match_features",
                sorted(fixture_teams),
                sorted(fixture_teams - set(summary["fixture_teams_missing_from_history"])),
                list(summary["fixture_teams_missing_from_history"]),
                1.0 - (len(summary["fixture_teams_missing_from_history"]) / len(fixture_teams) if fixture_teams else 0.0),
                bool(summary["fixture_teams_missing_from_history"]),
                "fixture teams missing match history" if summary["fixture_teams_missing_from_history"] else "match history covers fixture teams",
            ),
            _row(
                "pre_tournament_cutoff_safety",
                "world_cup_2026",
                "match_features",
                [cutoff_label],
                [str(latest_match_date.date()) if latest_match_date is not None else ""],
                ["latest_match_date_after_cutoff"] if leakage else [],
                0.0 if leakage else 1.0,
                leakage,
                (
                    "latest match date is after pre-tournament cutoff; run is leaky for pre-tournament prediction"
                    if leakage
                    else "match history is pre-tournament safe for configured cutoff"
                ),
            ),
        ]

        ratings_path = Path(args.ratings) if args.ratings else None
        if ratings_path and ratings_path.exists():
            ratings = load_csv_frame(ratings_path, parse_dates=["date"])
            if args.pre_tournament_cutoff:
                cutoff = pd.to_datetime(args.pre_tournament_cutoff, errors="raise")
                ratings_available = ratings[pd.to_datetime(ratings["date"], errors="coerce") <= cutoff]
            else:
                ratings_available = ratings
            rating_teams = set(ratings_available.get("team", pd.Series(dtype=str)).dropna().astype(str))
            missing_rating_teams = sorted(fixture_teams - rating_teams)
            rows.append(
                _row(
                    "fixture_team_rating_coverage",
                    "world_cup_2026",
                    "team_ratings",
                    sorted(fixture_teams),
                    sorted(fixture_teams & rating_teams),
                    missing_rating_teams,
                    1.0 - (len(missing_rating_teams) / len(fixture_teams) if fixture_teams else 0.0),
                    bool(missing_rating_teams),
                    "fixture teams missing ratings" if missing_rating_teams else "ratings cover all fixture teams",
                )
            )
        elif ratings_path:
            rows.append(
                _row(
                    "fixture_team_rating_coverage",
                    "world_cup_2026",
                    "team_ratings",
                    sorted(fixture_teams),
                    [],
                    sorted(fixture_teams),
                    0.0,
                    True,
                    f"rating file missing: {ratings_path}",
                )
            )

        aggregate_path = Path(args.player_aggregates) if args.player_aggregates else None
        if aggregate_path and aggregate_path.exists():
            aggregates = load_csv_frame(aggregate_path, parse_dates=["as_of_date"])
            aggregate_teams = set(aggregates["team"].dropna().astype(str)) if "team" in aggregates.columns else set()
            missing_player_teams = sorted(fixture_teams - aggregate_teams)
            coverage_scores = (
                pd.to_numeric(aggregates["source_coverage_score"], errors="coerce").fillna(0.0)
                if "source_coverage_score" in aggregates.columns
                else pd.Series([0.0] * len(aggregates), index=aggregates.index)
            )
            poor_coverage_teams = sorted(
                aggregates.loc[coverage_scores < 0.7, "team"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )
            rows.append(
                _row(
                    "fixture_team_player_aggregates",
                    "world_cup_2026",
                    "player_feature_aggregates",
                    sorted(fixture_teams),
                    sorted(fixture_teams & aggregate_teams),
                    missing_player_teams,
                    1.0 - (len(missing_player_teams) / len(fixture_teams) if fixture_teams else 0.0),
                    False,
                    "player aggregates are optional; missing teams disable player-enriched claims",
                )
            )
            rows.append(
                _row(
                    "poor_player_coverage",
                    "world_cup_2026",
                    "player_feature_aggregates",
                    sorted(aggregate_teams),
                    sorted(aggregate_teams - set(poor_coverage_teams)),
                    poor_coverage_teams,
                    1.0 - (len(poor_coverage_teams) / len(aggregate_teams) if aggregate_teams else 0.0),
                    False,
                    "teams below source_coverage_score 0.70",
                )
            )
            for fields, label in ((["total_xg_last_5_seasons", "total_xa_last_5_seasons"], "xg_xa"), (["ucl_minutes_last_5_seasons", "uel_minutes_last_5_seasons"], "ucl_uel")):
                present_fields = [field for field in fields if field in aggregates.columns and aggregates[field].notna().any()]
                rows.append(
                    _row(
                        f"{label}_coverage",
                        "world_cup_2026",
                        "player_feature_aggregates",
                        fields,
                        present_fields,
                        sorted(set(fields) - set(present_fields)),
                        len(present_fields) / len(fields),
                        False,
                        f"optional {label.replace('_', '/')} fields",
                    )
                )
        else:
            rows.append(
                _row(
                    "fixture_team_player_aggregates",
                    "world_cup_2026",
                    "player_feature_aggregates",
                    sorted(fixture_teams),
                    [],
                    sorted(fixture_teams),
                    0.0,
                    False,
                    "player aggregate file missing; match-only report can still run",
                )
            )

        player_coverage_path = Path(args.player_coverage)
        report = pd.DataFrame(rows, columns=list(COVERAGE_COLUMNS))
        if player_coverage_path.exists():
            existing = load_csv_frame(player_coverage_path)
            new_types = set(report["entity_type"].astype(str))
            existing = existing.reindex(columns=list(COVERAGE_COLUMNS))
            existing = existing[~existing["entity_type"].astype(str).isin(new_types)]
            report = pd.concat([report, existing], ignore_index=True)
        elif report.empty:
            report = empty_coverage_report()

        write_csv_artifact(
            report,
            args.output,
            artifact_type="data_coverage_report",
            source_paths=[
                path
                for path in [args.matches, args.fixtures, args.ratings, args.player_aggregates, args.player_coverage]
                if path
            ],
            params={"pre_tournament_cutoff": args.pre_tournament_cutoff, "ratings": args.ratings},
            overwrite=True,
        )

        match_safe = not bool(summary["fixture_teams_missing_from_history"])
        pre_tournament_safe = not leakage
        rating_safe_rows = report[report["entity_type"].eq("fixture_team_rating_coverage")]
        rating_safe = rating_safe_rows.empty or not rating_safe_rows["missing_fields"].astype(str).str.len().gt(0).any()
        player_safe = not report[
            report["entity_type"].isin(["fixture_team_player_aggregates", "poor_player_coverage"])
        ]["missing_fields"].astype(str).str.len().gt(0).any()
        print(f"match rows: {summary['matches']}")
        print(f"date range: {summary['date_min']} to {summary['date_max']}")
        print(f"teams in match history: {summary['teams']}")
        print(f"fixture teams missing match history: {len(summary['fixture_teams_missing_from_history'])}")
        print(f"latest match date: {summary['latest_match_date']}")
        print(f"pre-tournament cutoff: {args.pre_tournament_cutoff}")
        print(f"match-only pre-tournament safe: {str(match_safe and pre_tournament_safe).lower()}")
        print(f"rating-enriched safe: {str(match_safe and pre_tournament_safe and rating_safe).lower()}")
        print(f"player-enriched safe: {str(player_safe).lower()}")
        print(f"wrote coverage report to {Path(args.output).resolve()}")

    run_script("wc26.summarize_data_coverage", _run)


if __name__ == "__main__":
    main()
