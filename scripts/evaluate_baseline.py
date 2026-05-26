"""Run lightweight baseline-model evaluation on processed feature data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.evaluation import evaluate_outcome_probabilities
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for baseline evaluation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(ROOT / "data" / "processed" / "match_features.csv"),
        help="Input CSV of match features with scored outcomes.",
    )
    parser.add_argument(
        "--holdout-rows",
        type=int,
        default=5,
        help="Number of trailing rows to use as a simple holdout split.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run baseline evaluation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.input, parse_dates=["date"])
        result = evaluate_outcome_probabilities(matches, holdout_rows=args.holdout_rows)
        print(f"log_loss={result['log_loss']:.6f}")
        print(f"brier_score={result['brier_score']:.6f}")
        print(result["note"])

    run_script("wc26.evaluate", _run)


if __name__ == "__main__":
    main()
