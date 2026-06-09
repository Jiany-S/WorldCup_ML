"""Generate posterior score-rate draws from the optional static Bayesian model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Bayesian posterior prediction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--matches",
        default=str(data_dir("processed", "match_features.csv")),
        help="Processed match features used to fit the Bayesian model.",
    )
    parser.add_argument(
        "--fixtures",
        default=str(data_dir("processed", "fixture_prediction_input.csv")),
        help="Feature-ready future fixtures.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("processed", "bayesian_static_posterior_draws.csv")),
        help="Output CSV for posterior score-rate draws.",
    )
    parser.add_argument("--draws", type=int, default=50, help="MCMC draws per chain.")
    parser.add_argument("--tune", type=int, default=50, help="MCMC tuning draws per chain.")
    parser.add_argument("--chains", type=int, default=1, help="Number of MCMC chains.")
    parser.add_argument("--posterior-draws", type=int, default=50, help="Posterior fixture draws to write.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the static Bayesian model and write posterior score-rate draws."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = ensure_fixture_ids(load_csv_frame(args.fixtures, parse_dates=["date"]))
        model = BayesianStaticPoissonModel(
            draws=args.draws,
            tune=args.tune,
            chains=args.chains,
            random_seed=args.seed,
        ).fit(matches)
        draws = model.sample_score_rates(fixtures, n_draws=args.posterior_draws, random_seed=args.seed)
        write_csv_artifact(
            draws,
            args.output,
            artifact_type="bayesian_static_posterior_draws",
            source_paths=[args.matches, args.fixtures],
            params={
                "draws": args.draws,
                "tune": args.tune,
                "chains": args.chains,
                "posterior_draws": args.posterior_draws,
                "random_seed": args.seed,
            },
        )
        print(f"wrote {len(draws)} posterior score-rate rows to {Path(args.output).resolve()}")

    run_script("wc26.bayes.predict_static", _run)


if __name__ == "__main__":
    main()
