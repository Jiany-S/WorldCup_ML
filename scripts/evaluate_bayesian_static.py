"""Run optional chronological backtests for the static Bayesian model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.evaluation.backtesting import run_chronological_backtest
from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    return dict(config.get(name, {}))


def _cutoff_dates(args: argparse.Namespace, cfg: dict[str, object]) -> list[str]:
    if args.cutoff_date:
        return list(args.cutoff_date)
    raw = cfg.get("cutoff_dates", [])
    if isinstance(raw, str):
        return [raw]
    return [str(value) for value in raw]


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Bayesian chronological evaluation."""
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
        "--predictions-output",
        default=str(data_dir("processed", "bayesian_static_backtest_predictions.csv")),
        help="Output CSV for backtest predictions.",
    )
    parser.add_argument(
        "--metrics-output",
        default=str(data_dir("processed", "bayesian_static_backtest_metrics.csv")),
        help="Output CSV for backtest metrics.",
    )
    parser.add_argument("--cutoff-date", action="append", help="Chronological cutoff date; can be repeated.")
    parser.add_argument("--draws", type=int, default=None, help="MCMC draws per chain.")
    parser.add_argument("--tune", type=int, default=None, help="MCMC tuning draws per chain.")
    parser.add_argument("--chains", type=int, default=None, help="Number of MCMC chains.")
    parser.add_argument("--target-accept", type=float, default=None, help="NUTS target acceptance rate.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run Bayesian chronological backtesting."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_static")
        backtest_cfg = _section(cfg, "backtest")
        artifact_cfg = _section(cfg, "artifacts")
        cutoff_dates = _cutoff_dates(args, backtest_cfg)
        if not cutoff_dates:
            raise ValueError("Provide at least one --cutoff-date or set backtest.cutoff_dates in config")
        draws = args.draws if args.draws is not None else int(model_cfg.get("draws", 50))
        tune = args.tune if args.tune is not None else int(model_cfg.get("tune", 50))
        chains = args.chains if args.chains is not None else int(model_cfg.get("chains", 1))
        target_accept = (
            args.target_accept if args.target_accept is not None else float(model_cfg.get("target_accept", 0.9))
        )
        random_seed = args.seed if args.seed is not None else int(model_cfg.get("random_seed", 42))
        matches = load_csv_frame(args.input, parse_dates=["date"])

        def _factory() -> BayesianStaticPoissonModel:
            return BayesianStaticPoissonModel(
                draws=draws,
                tune=tune,
                chains=chains,
                target_accept=target_accept,
                random_seed=random_seed,
            )

        result = run_chronological_backtest(matches, _factory, cutoff_dates)
        common_params = {
            "cutoff_dates": cutoff_dates,
            "draws": draws,
            "tune": tune,
            "chains": chains,
            "target_accept": target_accept,
            "random_seed": random_seed,
        }
        overwrite = parse_bool(artifact_cfg.get("overwrite", True))
        write_csv_artifact(
            result["predictions"],
            args.predictions_output,
            artifact_type="bayesian_static_backtest_predictions",
            source_paths=[args.input],
            config_path=args.config,
            params=common_params,
            overwrite=overwrite,
        )
        write_csv_artifact(
            result["metrics"],
            args.metrics_output,
            artifact_type="bayesian_static_backtest_metrics",
            source_paths=[args.predictions_output],
            config_path=args.config,
            params=common_params,
            overwrite=overwrite,
        )
        print(result["metrics"].to_string(index=False))

    run_script("wc26.bayes.evaluate_static", _run)


if __name__ == "__main__":
    main()
