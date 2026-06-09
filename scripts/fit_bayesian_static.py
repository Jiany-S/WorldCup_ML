"""Fit the optional static Bayesian Poisson model on processed match features."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    return dict(config.get(name, {}))


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Bayesian static fitting."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("bayesian_static.yaml")),
        help="Path to the optional Bayesian static config YAML.",
    )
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
    parser.add_argument("--draws", type=int, default=None, help="Posterior draws per chain.")
    parser.add_argument("--tune", type=int, default=None, help="Tuning draws per chain.")
    parser.add_argument("--chains", type=int, default=None, help="Number of MCMC chains.")
    parser.add_argument("--target-accept", type=float, default=None, help="NUTS target acceptance rate.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the static Bayesian model and write a compact summary."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_static")
        artifact_cfg = _section(cfg, "artifacts")
        draws = args.draws if args.draws is not None else int(model_cfg.get("draws", 50))
        tune = args.tune if args.tune is not None else int(model_cfg.get("tune", 50))
        chains = args.chains if args.chains is not None else int(model_cfg.get("chains", 1))
        target_accept = (
            args.target_accept if args.target_accept is not None else float(model_cfg.get("target_accept", 0.9))
        )
        random_seed = args.seed if args.seed is not None else int(model_cfg.get("random_seed", 42))
        matches = load_csv_frame(args.input, parse_dates=["date"])
        model = BayesianStaticPoissonModel(
            draws=draws,
            tune=tune,
            chains=chains,
            target_accept=target_accept,
            random_seed=random_seed,
        ).fit(matches)
        summary = model.posterior_summary_.reset_index(names="parameter")
        write_csv_artifact(
            summary,
            args.output,
            artifact_type="bayesian_static_summary",
            source_paths=[args.input],
            config_path=args.config,
            params={
                "draws": draws,
                "tune": tune,
                "chains": chains,
                "target_accept": target_accept,
                "random_seed": random_seed,
            },
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        print(summary.to_string(index=False))

    run_script("wc26.bayes.fit_static", _run)


if __name__ == "__main__":
    main()
