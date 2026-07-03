"""Build model-derived fair odds from fixture predictions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.odds.fair_odds import build_fair_odds
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def _prediction_path(path: str | Path) -> Path:
    requested = Path(path)
    if requested.exists():
        return requested
    fallback = requested.with_name("final_fixture_predictions.csv")
    if fallback.exists():
        return fallback
    raise FileNotFoundError(f"Missing predictions file: {requested}")


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", default=str(data_dir("processed", "team_strength_smoke", "final_fixture_predictions.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "team_strength_smoke", "fair_odds.csv")))
    parser.add_argument("--margin-pct", type=float, default=6.0)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write model-derived fair odds."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        predictions_path = _prediction_path(args.predictions)
        predictions = pd.read_csv(predictions_path)
        odds = build_fair_odds(predictions, margin_pct=args.margin_pct)
        write_csv_artifact(
            odds,
            args.output,
            artifact_type="model_derived_fair_odds",
            source_paths=[predictions_path],
            params={"margin_pct": args.margin_pct, "note": "model-derived fair odds, not bookmaker odds"},
            overwrite=True,
        )
        print(f"wrote model-derived fair odds to {Path(args.output).resolve()}")
        print(f"rows: {len(odds)}")
        print("note: odds are model-derived fair prices, not bookmaker odds")

    run_script("wc26.build_model_fair_odds", _run)


if __name__ == "__main__":
    main()
