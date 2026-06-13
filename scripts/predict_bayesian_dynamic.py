"""Generate posterior score-rate draws from the optional dynamic Bayesian model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.fit_bayesian_dynamic import _model_params, _section
from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _load_fixture_frame(path: str) -> pd.DataFrame:
    fixtures = load_csv_frame(path)
    if "date" in fixtures.columns:
        fixtures["date"] = pd.to_datetime(fixtures["date"])
    return fixtures


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for dynamic Bayesian posterior prediction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("bayesian_dynamic.yaml")))
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "bayesian_dynamic_posterior_draws.csv")))
    parser.add_argument("--draws", type=int, default=None)
    parser.add_argument("--tune", type=int, default=None)
    parser.add_argument("--chains", type=int, default=None)
    parser.add_argument("--target-accept", type=float, default=None)
    parser.add_argument("--posterior-draws", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Fit the dynamic Bayesian model and write posterior score-rate draws."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        model_cfg = _section(cfg, "bayesian_dynamic")
        posterior_cfg = _section(cfg, "posterior")
        artifact_cfg = _section(cfg, "artifacts")
        params = _model_params(args, model_cfg)
        posterior_draws = args.posterior_draws if args.posterior_draws is not None else int(posterior_cfg.get("draws", 30))
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = ensure_fixture_ids(_load_fixture_frame(args.fixtures))
        model = DynamicBayesianTeamModel(**params).fit(matches)
        draws = model.sample_score_rates(fixtures, n_draws=posterior_draws, random_seed=int(params["random_seed"]))
        write_csv_artifact(
            draws,
            args.output,
            artifact_type="bayesian_dynamic_posterior_draws",
            source_paths=[args.matches, args.fixtures],
            config_path=args.config,
            params={**params, "posterior_draws": posterior_draws},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        print(f"wrote {len(draws)} posterior score-rate rows to {Path(args.output).resolve()}")

    run_script("wc26.bayes.predict_dynamic", _run)


if __name__ == "__main__":
    main()
