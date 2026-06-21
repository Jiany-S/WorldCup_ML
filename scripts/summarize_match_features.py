"""Summarize match features and fixture-team historical coverage."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.summary import summarize_match_features
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for match-feature summaries."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--matches",
        default=str(ROOT / "data" / "processed" / "match_features.csv"),
        help="Path to match_features.csv.",
    )
    parser.add_argument(
        "--fixtures",
        default=str(ROOT / "data" / "processed" / "fixture_prediction_input.csv"),
        help="Optional fixture_prediction_input.csv for coverage checks.",
    )
    return parser


def _print_summary(summary: dict[str, object]) -> None:
    print(f"matches: {summary['matches']}")
    print(f"date range: {summary['date_min']} to {summary['date_max']}")
    print(f"latest match date: {summary['latest_match_date']}")
    print(f"teams: {summary['teams']}")
    competitions = summary["competitions"]
    if isinstance(competitions, list):
        shown = ", ".join(competitions[:20])
        suffix = f" (+{len(competitions) - 20} more)" if len(competitions) > 20 else ""
        print(f"competitions: {shown}{suffix}" if shown else "competitions: none")
    print(f"missing required counts: {summary['missing_required_counts']}")
    print(f"fixture teams: {summary['fixture_teams']}")
    missing = summary["fixture_teams_missing_from_history"]
    if isinstance(missing, list) and missing:
        print(f"fixture teams missing from history ({len(missing)}): {', '.join(missing)}")
    else:
        print("fixture team coverage: complete")


def main(argv: list[str] | None = None) -> None:
    """Run match-feature summary reporting."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixture_path = Path(args.fixtures)
        fixtures = load_csv_frame(fixture_path) if fixture_path.exists() else None
        _print_summary(summarize_match_features(matches, fixtures))

    run_script("wc26.summarize_match_features", _run)


if __name__ == "__main__":
    main()
