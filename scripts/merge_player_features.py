"""Merge optional team-level player aggregates into match features."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for player-feature merging."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--player-aggregates", default=str(data_dir("processed", "player_feature_aggregates.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "match_features_player_enriched.csv")))
    parser.add_argument("--as-of-date", default=None)
    return parser


def _latest_aggregates(aggregates: pd.DataFrame, as_of_date: str | None) -> pd.DataFrame:
    working = aggregates.copy()
    working["as_of_date"] = pd.to_datetime(working["as_of_date"], errors="coerce")
    if as_of_date:
        cutoff = pd.to_datetime(as_of_date, errors="raise")
        working = working[working["as_of_date"] <= cutoff]
    return working.sort_values("as_of_date").groupby("team", as_index=False).tail(1)


def _prefixed(aggregates: pd.DataFrame, prefix: str, team_col: str) -> pd.DataFrame:
    rename = {col: f"{prefix}_{col}" for col in aggregates.columns if col not in {"team", "as_of_date"}}
    out = aggregates.rename(columns=rename).rename(columns={"team": team_col})
    return out.drop(columns=["as_of_date"], errors="ignore")


def main(argv: list[str] | None = None) -> None:
    """Run optional player-feature merging."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.merge_player_features")
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        aggregate_path = Path(args.player_aggregates)
        if not aggregate_path.exists():
            write_csv_artifact(
                matches,
                args.output,
                artifact_type="match_features_player_enriched",
                source_paths=[args.matches],
                params={"player_aggregates_missing": True, "as_of_date": args.as_of_date},
                overwrite=True,
            )
            print(f"player aggregates missing; copied match-only features to {Path(args.output).resolve()}")
            return

        aggregates = _latest_aggregates(load_csv_frame(aggregate_path, parse_dates=["as_of_date"]), args.as_of_date)
        team_a = _prefixed(aggregates, "team_a", "team_a")
        team_b = _prefixed(aggregates, "team_b", "team_b")
        enriched = matches.merge(team_a, on="team_a", how="left").merge(team_b, on="team_b", how="left")
        write_csv_artifact(
            enriched,
            args.output,
            artifact_type="match_features_player_enriched",
            source_paths=[args.matches, args.player_aggregates],
            params={"as_of_date": args.as_of_date},
            overwrite=True,
        )
        print(f"wrote player-enriched match features to {Path(args.output).resolve()}")
        logger.info("Wrote %s player-enriched rows to %s", len(enriched), Path(args.output).resolve())

    run_script("wc26.merge_player_features", _run)


if __name__ == "__main__":
    main()
