"""Run optional chronological backtests for the dynamic Bayesian model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.fit_bayesian_dynamic import _model_params, _section
from wc26.evaluation.backtesting import run_chronological_backtest
from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _cutoff_dates(args: argparse.Namespace, cfg: dict[str, object]) -> list[str]:
    if args.cutoff_date:
        return list(args.cutoff_date)
    raw = cfg.get("cutoff_dates", [])
    if isinstance(raw, str):
        return [raw]
    return [str(value) for value in raw]


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for dynamic Bayesian chronological evaluation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("bayesian_dynamic.yaml")))
    parser.add_argument("--input", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--predictions-output", default=str(data_dir("processed", "bayesian_dynamic_backtest_predictions.csv")))
    parser.add_argument("--metrics-output", default=str(data_dir("processed", "bayesian_dynamic_backtest_metrics.csv")))
    parser.add_argument("--cutoff-date", action="append")
    parser.add_argument("--draws", type=int, default=None)
    parser.add_argument("--tune", type=int, default=None)
    parser.add_argument("--chains", type=int, default=None)
    parser.add_argument("--target-accept", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run dynamic Bayesian chronological backtesting."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_dynamic")
        backtest_cfg = _section(cfg, "backtest")
        artifact_cfg = _section(cfg, "artifacts")
        cutoff_dates = _cutoff_dates(args, backtest_cfg)
        if not cutoff_dates:
            raise ValueError("Provide at least one --cutoff-date or set backtest.cutoff_dates in config")
        params = _model_params(args, model_cfg)
        matches = load_csv_frame(args.input, parse_dates=["date"])

        def _factory() -> DynamicBayesianTeamModel:
            return DynamicBayesianTeamModel(**params)

        result = run_chronological_backtest(matches, _factory, cutoff_dates)
        overwrite = parse_bool(artifact_cfg.get("overwrite", True))
        write_csv_artifact(
            result["predictions"],
            args.predictions_output,
            artifact_type="bayesian_dynamic_backtest_predictions",
            source_paths=[args.input],
            config_path=args.config,
            params={**params, "cutoff_dates": cutoff_dates},
            overwrite=overwrite,
        )
        write_csv_artifact(
            result["metrics"],
            args.metrics_output,
            artifact_type="bayesian_dynamic_backtest_metrics",
            source_paths=[args.predictions_output],
            config_path=args.config,
            params={**params, "cutoff_dates": cutoff_dates},
            overwrite=overwrite,
        )
        print(result["metrics"].to_string(index=False))

    run_script("wc26.bayes.evaluate_dynamic", _run)


if __name__ == "__main__":
    main()
