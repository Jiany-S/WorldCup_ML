"""Generate posterior score-rate draws from the optional static Bayesian model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    return dict(config.get(name, {}))


def _load_fixture_frame(path: str) -> pd.DataFrame:
    fixtures = load_csv_frame(path)
    if "date" in fixtures.columns:
        fixtures["date"] = pd.to_datetime(fixtures["date"])
    return fixtures


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Bayesian posterior prediction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("bayesian_static.yaml")),
        help="Path to the optional Bayesian static config YAML.",
    )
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
    parser.add_argument("--draws", type=int, default=None, help="MCMC draws per chain.")
    parser.add_argument("--tune", type=int, default=None, help="MCMC tuning draws per chain.")
    parser.add_argument("--chains", type=int, default=None, help="Number of MCMC chains.")
    parser.add_argument("--target-accept", type=float, default=None, help="NUTS target acceptance rate.")
    parser.add_argument("--posterior-draws", type=int, default=None, help="Posterior fixture draws to write.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the static Bayesian model and write posterior score-rate draws."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_static")
        posterior_cfg = _section(cfg, "posterior")
        artifact_cfg = _section(cfg, "artifacts")
        draws = args.draws if args.draws is not None else int(model_cfg.get("draws", 50))
        tune = args.tune if args.tune is not None else int(model_cfg.get("tune", 50))
        chains = args.chains if args.chains is not None else int(model_cfg.get("chains", 1))
        target_accept = (
            args.target_accept if args.target_accept is not None else float(model_cfg.get("target_accept", 0.9))
        )
        posterior_draws = (
            args.posterior_draws if args.posterior_draws is not None else int(posterior_cfg.get("draws", 50))
        )
        random_seed = args.seed if args.seed is not None else int(model_cfg.get("random_seed", 42))
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = ensure_fixture_ids(_load_fixture_frame(args.fixtures))
        model = BayesianStaticPoissonModel(
            draws=draws,
            tune=tune,
            chains=chains,
            target_accept=target_accept,
            random_seed=random_seed,
        ).fit(matches)
        posterior = model.sample_score_rates(fixtures, n_draws=posterior_draws, random_seed=random_seed)
        write_csv_artifact(
            posterior,
            args.output,
            artifact_type="bayesian_static_posterior_draws",
            source_paths=[args.matches, args.fixtures],
            config_path=args.config,
            params={
                "draws": draws,
                "tune": tune,
                "chains": chains,
                "target_accept": target_accept,
                "posterior_draws": posterior_draws,
                "random_seed": random_seed,
            },
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        print(f"wrote {len(posterior)} posterior score-rate rows to {Path(args.output).resolve()}")

    run_script("wc26.bayes.predict_static", _run)


if __name__ == "__main__":
    main()
