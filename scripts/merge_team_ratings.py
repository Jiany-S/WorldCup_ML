"""Merge optional team ratings into match features without changing match-only defaults."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.player_data import COVERAGE_COLUMNS
from wc26.features.ratings import historical_rating_keys
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


RATING_OUTPUT_COLUMNS = [
    "rating_a",
    "rating_b",
    "rating_rank_a",
    "rating_rank_b",
    "rating_diff",
    "rating_rank_diff",
    "team_a_rating",
    "team_b_rating",
    "team_a_rating_rank",
    "team_b_rating_rank",
    "rating_diff_a_minus_b",
    "rating_rank_diff_a_minus_b",
]


def _coverage_row(
    entity_type: str,
    entity_name: str,
    expected: list[str],
    present: list[str],
    missing: list[str],
    notes: str,
) -> dict[str, object]:
    score = 1.0 - (len(missing) / len(expected) if expected else 0.0)
    return {
        "entity_type": entity_type,
        "entity_name": entity_name,
        "source": "team_ratings",
        "expected_fields": "|".join(expected),
        "present_fields": "|".join(present),
        "missing_fields": "|".join(missing),
        "coverage_score": round(score, 4),
        "blocking_for_report": bool(missing),
        "notes": notes,
    }


def _fixture_teams(fixtures: pd.DataFrame | None) -> set[str]:
    if fixtures is None or not {"team_a", "team_b"}.issubset(fixtures.columns):
        return set()
    return set(fixtures["team_a"].dropna().astype(str)) | set(fixtures["team_b"].dropna().astype(str))


def _latest_static_ratings(ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    cutoff = pd.to_datetime(as_of_date, errors="raise")
    working = ratings.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    working = working[working["date"] <= cutoff]
    return working.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)


def _merge_static(matches: pd.DataFrame, ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    latest = _latest_static_ratings(ratings, as_of_date)
    cols = ["team", "rating", "rating_rank"]
    team_a = latest[cols].rename(
        columns={"team": "team_a", "rating": "team_a_rating", "rating_rank": "team_a_rating_rank"}
    )
    team_b = latest[cols].rename(
        columns={"team": "team_b", "rating": "team_b_rating", "rating_rank": "team_b_rating_rank"}
    )
    return matches.merge(team_a, on="team_a", how="left").merge(team_b, on="team_b", how="left")


def _asof_one_side(matches: pd.DataFrame, ratings: pd.DataFrame, team_col: str, prefix: str) -> pd.DataFrame:
    left = matches.reset_index(drop=True).reset_index(names="_row_id")
    left["date"] = pd.to_datetime(left["date"], errors="coerce").dt.as_unit("ns")
    right = ratings[["date", "team", "rating", "rating_rank"]].copy()
    right = right.rename(columns={"team": team_col})
    parts = []
    for team, team_rows in left.groupby(team_col, sort=False):
        team_ratings = right[right[team_col] == team].sort_values("date")
        if team_ratings.empty:
            missing = team_rows[["_row_id"]].copy()
            missing[f"{prefix}_rating"] = pd.NA
            missing[f"{prefix}_rating_rank"] = pd.NA
            parts.append(missing)
            continue
        merged = pd.merge_asof(
            team_rows.sort_values("date"),
            team_ratings.sort_values("date"),
            on="date",
            by=team_col,
            direction="backward",
        )
        parts.append(
            merged[["_row_id", "rating", "rating_rank"]].rename(
                columns={"rating": f"{prefix}_rating", "rating_rank": f"{prefix}_rating_rank"}
            )
        )
    return left.merge(pd.concat(parts, ignore_index=True), on="_row_id", how="left").drop(columns=["_row_id"])


def merge_team_ratings(matches: pd.DataFrame, ratings: pd.DataFrame, as_of_date: str | None = None) -> pd.DataFrame:
    """Merge team ratings into match rows using static cutoff or historical as-of joins."""
    required_matches = {"date", "team_a", "team_b"}
    required_ratings = {"date", "team", "rating", "rating_rank"}
    missing_matches = required_matches - set(matches.columns)
    missing_ratings = required_ratings - set(ratings.columns)
    if missing_matches:
        raise ValueError(f"Missing match columns for rating merge: {sorted(missing_matches)}")
    if missing_ratings:
        raise ValueError(f"Missing rating columns for rating merge: {sorted(missing_ratings)}")

    if as_of_date:
        out = _merge_static(matches, ratings, as_of_date)
    else:
        history = historical_rating_keys(ratings)
        out = _asof_one_side(matches, history, "team_a", "team_a")
        out = _asof_one_side(out, history, "team_b", "team_b")
    out["rating_a"] = out["team_a_rating"]
    out["rating_b"] = out["team_b_rating"]
    out["rating_rank_a"] = out["team_a_rating_rank"]
    out["rating_rank_b"] = out["team_b_rating_rank"]
    out["rating_diff_a_minus_b"] = out["team_a_rating"] - out["team_b_rating"]
    out["rating_rank_diff_a_minus_b"] = out["team_a_rating_rank"] - out["team_b_rating_rank"]
    out["rating_diff"] = out["rating_diff_a_minus_b"]
    out["rating_rank_diff"] = out["rating_rank_diff_a_minus_b"]
    for col in RATING_OUTPUT_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out


def rating_coverage_report(
    *,
    ratings: pd.DataFrame,
    fixtures: pd.DataFrame | None = None,
    as_of_date: str | None = None,
) -> pd.DataFrame:
    """Build coverage rows for fixture-team rating availability."""
    fixture_teams = _fixture_teams(fixtures)
    if not fixture_teams:
        return pd.DataFrame(columns=list(COVERAGE_COLUMNS))
    available = _latest_static_ratings(ratings, as_of_date)["team"] if as_of_date else ratings["team"]
    available_teams = set(available.dropna().astype(str))
    missing = sorted(fixture_teams - available_teams)
    present = sorted(fixture_teams & available_teams)
    return pd.DataFrame(
        [
            _coverage_row(
                "fixture_team_rating_coverage",
                "world_cup_2026",
                sorted(fixture_teams),
                present,
                missing,
                "fixture teams missing team ratings" if missing else "ratings cover all fixture teams",
            )
        ],
        columns=list(COVERAGE_COLUMNS),
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for rating merges."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--ratings", default=str(data_dir("interim", "team_ratings_canonical.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--fixture-output", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "data_coverage_report.csv")))
    parser.add_argument("--as-of-date", default=None)
    parser.add_argument(
        "--fixture-as-of-date",
        default=None,
        help="Optional static cutoff for future fixture ratings. Defaults to --as-of-date or fixture-date as-of joins.",
    )
    parser.add_argument("--skip-fixture-output", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run the team-rating merge."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        ratings = load_csv_frame(args.ratings, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures) if Path(args.fixtures).exists() else None
        fixture_as_of_date = args.fixture_as_of_date or args.as_of_date
        rated = merge_team_ratings(matches, ratings, as_of_date=args.as_of_date)
        rated_fixtures = (
            merge_team_ratings(fixtures, ratings, as_of_date=fixture_as_of_date)
            if fixtures is not None and not args.skip_fixture_output
            else None
        )
        coverage = rating_coverage_report(ratings=ratings, fixtures=fixtures, as_of_date=fixture_as_of_date)
        write_csv_artifact(
            rated,
            args.output,
            artifact_type="match_features_rated",
            source_paths=[args.matches, args.ratings],
            params={"as_of_date": args.as_of_date},
            overwrite=True,
        )
        if rated_fixtures is not None:
            write_csv_artifact(
                rated_fixtures,
                args.fixture_output,
                artifact_type="fixture_prediction_input_rated",
                source_paths=[args.fixtures, args.ratings],
                params={"fixture_as_of_date": fixture_as_of_date},
                overwrite=True,
            )
        write_csv_artifact(
            coverage,
            args.coverage_output,
            artifact_type="data_coverage_report",
            source_paths=[args.ratings, args.fixtures],
            params={"fixture_as_of_date": fixture_as_of_date},
            overwrite=True,
        )
        missing_count = int(coverage["missing_fields"].astype(str).str.len().gt(0).sum()) if not coverage.empty else 0
        print(f"wrote rated match features to {Path(args.output).resolve()}")
        if rated_fixtures is not None:
            print(f"wrote rated fixture prediction input to {Path(args.fixture_output).resolve()}")
        print(f"wrote rating coverage report to {Path(args.coverage_output).resolve()}")
        print(f"rating coverage rows with missing teams: {missing_count}")

    run_script("wc26.merge_team_ratings", _run)


if __name__ == "__main__":
    main()
