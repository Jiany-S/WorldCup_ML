"""Create an optional Sportmonks-enriched fixture input without overwriting the base file."""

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

MERGE_EXCLUDE_COLUMNS = {"date", "team_id", "team_name", "source"}


def merge_sportmonks_features(
    rolling_features: str | Path,
    fixture_input: str | Path,
    *,
    as_of_date: str = "2026-06-10",
) -> pd.DataFrame:
    """Merge latest pre-cutoff Sportmonks rolling rows onto team_a/team_b fixtures by exact team name."""
    fixtures = pd.read_csv(fixture_input)
    rolling = pd.read_csv(rolling_features) if Path(rolling_features).exists() else pd.DataFrame()
    enriched = fixtures.copy()
    if rolling.empty:
        return _attach_empty_coverage(enriched)

    rolling = rolling.copy()
    rolling["date"] = pd.to_datetime(rolling["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date)
    rolling = rolling[rolling["date"].notna() & (rolling["date"] <= cutoff)].copy()
    rolling["merge_team_name"] = rolling["team_name"].map(_match_key)
    latest = rolling.sort_values(["merge_team_name", "date"]).groupby("merge_team_name", as_index=False).tail(1)

    for side_col, side_prefix in (("team_a", "team_a"), ("team_b", "team_b")):
        enriched["merge_team_name"] = enriched[side_col].map(_match_key)
        side = latest.rename(columns={col: f"sportmonks_{side_prefix}_{col}" for col in latest.columns if col not in {"merge_team_name"}})
        enriched = enriched.merge(side, on="merge_team_name", how="left")
        coverage_col = f"sportmonks_{side_prefix}_coverage_score"
        source_col = f"sportmonks_{side_prefix}_source"
        if f"sportmonks_{side_prefix}_sportmonks_coverage_score" in enriched.columns:
            enriched[coverage_col] = pd.to_numeric(
                enriched[f"sportmonks_{side_prefix}_sportmonks_coverage_score"], errors="coerce"
            ).fillna(0.0)
        else:
            enriched[coverage_col] = 0.0
        enriched[source_col] = enriched[f"sportmonks_{side_prefix}_source"].fillna("missing") if f"sportmonks_{side_prefix}_source" in enriched.columns else "missing"
        enriched = enriched.drop(columns=["merge_team_name"])
    return enriched


def _attach_empty_coverage(enriched: pd.DataFrame) -> pd.DataFrame:
    for side in ("team_a", "team_b"):
        enriched[f"sportmonks_{side}_coverage_score"] = 0.0
        enriched[f"sportmonks_{side}_source"] = "missing"
    return enriched


def _match_key(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).casefold().strip().split())


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for optional Sportmonks feature merging."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_team_rolling_features.csv")))
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_enriched.csv")))
    parser.add_argument("--as-of-date", default="2026-06-10")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write an optional Sportmonks-enriched fixture input."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        enriched = merge_sportmonks_features(
            args.rolling_features,
            args.fixture_input,
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            enriched,
            args.output,
            artifact_type="fixture_prediction_input_sportmonks_enriched",
            source_paths=[args.rolling_features, args.fixture_input],
            params={"as_of_date": args.as_of_date, "merge_key": "exact_team_name"},
            overwrite=True,
        )
        print(f"wrote Sportmonks-enriched fixture input to {Path(args.output).resolve()}")
        print(f"rows: {len(enriched)}")
        print(f"base fixture input was not overwritten: {Path(args.fixture_input).resolve()}")

    run_script("wc26.merge_sportmonks_features", _run)


if __name__ == "__main__":
    main()
