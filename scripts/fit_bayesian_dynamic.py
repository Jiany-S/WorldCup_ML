"""Fit the optional dynamic Bayesian team-strength model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    return dict(config.get(name, {}))


def _model_params(args: argparse.Namespace, cfg: dict[str, object]) -> dict[str, object]:
    return {
        "draws": args.draws if args.draws is not None else int(cfg.get("draws", 30)),
        "tune": args.tune if args.tune is not None else int(cfg.get("tune", 30)),
        "chains": args.chains if args.chains is not None else int(cfg.get("chains", 1)),
        "target_accept": args.target_accept if args.target_accept is not None else float(cfg.get("target_accept", 0.9)),
        "random_seed": args.seed if args.seed is not None else int(cfg.get("random_seed", 42)),
        "time_frequency": str(cfg.get("time_frequency", "monthly")),
        "random_walk_sigma_prior": float(cfg.get("random_walk_sigma_prior", 0.25)),
        "covariate_beta_prior_sigma": float(cfg.get("covariate_beta_prior_sigma", 0.3)),
        "event_covariates_enabled": parse_bool(cfg.get("event_covariates_enabled", True)),
        "max_goals": int(cfg.get("max_goals", 10)),
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for dynamic Bayesian fitting."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("bayesian_dynamic.yaml")))
    parser.add_argument("--input", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "bayesian_dynamic_summary.csv")))
    parser.add_argument("--draws", type=int, default=None)
    parser.add_argument("--tune", type=int, default=None)
    parser.add_argument("--chains", type=int, default=None)
    parser.add_argument("--target-accept", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the dynamic Bayesian model and write a compact summary."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_dynamic")
        artifact_cfg = _section(cfg, "artifacts")
        params = _model_params(args, model_cfg)
        matches = load_csv_frame(args.input, parse_dates=["date"])
        model = DynamicBayesianTeamModel(**params).fit(matches)
        summary = model.posterior_summary_.reset_index(names="parameter")
        write_csv_artifact(
            summary,
            args.output,
            artifact_type="bayesian_dynamic_summary",
            source_paths=[args.input],
            config_path=args.config,
            params=params,
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        print(summary.to_string(index=False))

    run_script("wc26.bayes.fit_dynamic", _run)


if __name__ == "__main__":
    main()
