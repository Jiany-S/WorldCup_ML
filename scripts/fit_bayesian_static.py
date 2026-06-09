"""Fit the optional static Bayesian Poisson model on processed match features."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Bayesian static fitting."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(data_dir("processed", "match_features.csv")),
        help="Input CSV of processed match features.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("processed", "bayesian_static_summary.csv")),
        help="Output CSV for a compact posterior summary.",
    )
    parser.add_argument("--draws", type=int, default=50, help="Posterior draws per chain.")
    parser.add_argument("--tune", type=int, default=50, help="Tuning draws per chain.")
    parser.add_argument("--chains", type=int, default=1, help="Number of MCMC chains.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the static Bayesian model and write a compact summary."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.input, parse_dates=["date"])
        model = BayesianStaticPoissonModel(
            draws=args.draws,
            tune=args.tune,
            chains=args.chains,
            random_seed=args.seed,
        ).fit(matches)
        summary = model.posterior_summary_.reset_index(names="parameter")
        write_csv_artifact(
            summary,
            args.output,
            artifact_type="bayesian_static_summary",
            source_paths=[args.input],
            params={"draws": args.draws, "tune": args.tune, "chains": args.chains, "random_seed": args.seed},
        )
        print(summary.to_string(index=False))

    run_script("wc26.bayes.fit_static", _run)


if __name__ == "__main__":
    main()
