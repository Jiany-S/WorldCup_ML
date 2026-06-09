"""Run Monte Carlo simulation from static Bayesian posterior score-rate draws."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.simulation.posterior import simulate_tournament_from_posterior_draws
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
    """Build the CLI parser for posterior-draw tournament simulation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("bayesian_static.yaml")),
        help="Path to the optional Bayesian static config YAML.",
    )
    parser.add_argument(
        "--fixtures",
        default=str(data_dir("processed", "fixture_prediction_input.csv")),
        help="Feature-ready fixtures used for posterior draws.",
    )
    parser.add_argument(
        "--posterior-draws",
        default=str(data_dir("processed", "bayesian_static_posterior_draws.csv")),
        help="Posterior score-rate draw CSV.",
    )
    parser.add_argument(
        "--stage-output",
        default=str(data_dir("processed", "bayesian_static_stage_rates.csv")),
        help="Output CSV for stage rates.",
    )
    parser.add_argument(
        "--champion-output",
        default=str(data_dir("processed", "bayesian_static_champion_rates.csv")),
        help="Output CSV for champion rates.",
    )
    parser.add_argument(
        "--diagnostics-output",
        default=str(data_dir("processed", "bayesian_static_simulation_diagnostics.csv")),
        help="Output CSV for simulation diagnostics.",
    )
    parser.add_argument("--n-sims", type=int, default=None, help="Number of tournament simulations.")
    parser.add_argument("--seed", type=int, default=None, help="Simulation random seed.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run posterior-draw tournament simulation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = load_yaml_config(args.config)
        sim_cfg = _section(cfg, "simulation")
        artifact_cfg = _section(cfg, "artifacts")
        n_sims = args.n_sims if args.n_sims is not None else int(sim_cfg.get("n_sims", 100))
        rng_seed = args.seed if args.seed is not None else int(sim_cfg.get("rng_seed", 42))
        fixtures = _load_fixture_frame(args.fixtures)
        posterior_draws = load_csv_frame(args.posterior_draws)
        result = simulate_tournament_from_posterior_draws(
            fixtures,
            posterior_draws,
            n_sims=n_sims,
            rng_seed=rng_seed,
        )
        overwrite = parse_bool(artifact_cfg.get("overwrite", True))
        params = {"n_sims": n_sims, "rng_seed": rng_seed}
        write_csv_artifact(
            result["stage_rates"],
            args.stage_output,
            artifact_type="bayesian_static_simulation_stage_rates",
            source_paths=[args.fixtures, args.posterior_draws],
            config_path=args.config,
            params=params,
            overwrite=overwrite,
        )
        write_csv_artifact(
            result["champion_rates"],
            args.champion_output,
            artifact_type="bayesian_static_simulation_champion_rates",
            source_paths=[args.stage_output],
            config_path=args.config,
            params=params,
            overwrite=overwrite,
        )
        diagnostics = pd.DataFrame([result["diagnostics"]])
        write_csv_artifact(
            diagnostics,
            args.diagnostics_output,
            artifact_type="bayesian_static_simulation_diagnostics",
            source_paths=[args.stage_output, args.champion_output],
            config_path=args.config,
            params=params,
            overwrite=overwrite,
        )
        print(diagnostics.to_string(index=False))

    run_script("wc26.bayes.simulate_static", _run)


if __name__ == "__main__":
    main()
