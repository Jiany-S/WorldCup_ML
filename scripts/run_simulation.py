"""Run Sprint 1 tournament simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.baseline import BaselinePoissonModel
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _build_placeholder_groups(seed_teams: list[str], placeholder_prefix: str = "Placeholder") -> dict[str, list[str]]:
    all_teams = list(dict.fromkeys(seed_teams))
    extra_needed = max(0, NUM_TEAMS - len(all_teams))
    all_teams.extend([f"{placeholder_prefix}_{i:02d}" for i in range(1, extra_needed + 1)])
    all_teams = all_teams[:NUM_TEAMS]

    labels = group_labels()
    return {label: all_teams[i * 4 : (i + 1) * 4] for i, label in enumerate(labels)}


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for simulation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("simulation.yaml")),
        help="Path to the simulation config YAML.",
    )
    parser.add_argument(
        "--input",
        default=str(data_dir("processed", "match_features.csv")),
        help="Input CSV of processed match features.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("processed", "qualification_rates.csv")),
        help="Output CSV for qualification rates.",
    )
    parser.add_argument(
        "--fixtures",
        default=None,
        help="Optional fixture_prediction_input.csv override. Uses configured real fixtures when available.",
    )
    parser.add_argument("--n-sims", type=int, default=None, help="Override simulation count.")
    parser.add_argument("--seed", type=int, default=None, help="Override RNG seed.")
    return parser


def _load_real_fixtures(path: Path, default_neutral_site: bool) -> pd.DataFrame:
    fixtures = load_csv_frame(path, parse_dates=["date"] if path.exists() else None)
    required = {"group", "team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Fixture file missing simulation columns: {sorted(missing)}")
    out = fixtures.copy()
    if "stage" in out.columns:
        out = out[out["stage"].astype(str).str.lower().eq("group")].copy()
    if out.empty:
        raise ValueError(f"Fixture file has no group-stage rows: {path}")
    if "neutral_site" not in out.columns:
        out["neutral_site"] = default_neutral_site
    return out.reset_index(drop=True)


def _build_simulation_fixtures(
    *,
    features: pd.DataFrame,
    fixture_path: Path,
    default_neutral_site: bool,
    allow_placeholder_fixtures: bool,
    placeholder_prefix: str,
) -> tuple[pd.DataFrame, str]:
    if fixture_path.exists():
        return _load_real_fixtures(fixture_path, default_neutral_site=default_neutral_site), f"real fixtures: {fixture_path}"
    if not allow_placeholder_fixtures:
        raise FileNotFoundError(
            f"Missing fixture input for simulation: {fixture_path}. "
            "Provide data/processed/fixture_prediction_input.csv or enable placeholder fallback in simulation config."
        )

    groups = _build_placeholder_groups(
        sorted(set(features["team_a"]).union(set(features["team_b"]))),
        placeholder_prefix=placeholder_prefix,
    )
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["neutral_site"] = default_neutral_site
    return fixtures, "placeholder fixtures"


def main(argv: list[str] | None = None) -> None:
    """Run baseline-model tournament simulation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.sim")
        sim_cfg = load_yaml_config(args.config)
        artifact_cfg = dict(sim_cfg.get("artifacts", {}))
        n_sims = args.n_sims if args.n_sims is not None else int(sim_cfg["simulation"]["n_sims"])
        random_seed = args.seed if args.seed is not None else int(sim_cfg["simulation"]["random_seed"])
        model_cfg = dict(sim_cfg.get("baseline_model", {}))
        group_cfg = dict(sim_cfg.get("placeholder_groups", {}))
        fixture_cfg = dict(sim_cfg.get("fixtures", {}))
        fixture_path = Path(args.fixtures or fixture_cfg.get("path", data_dir("processed", "fixture_prediction_input.csv")))
        if not fixture_path.is_absolute():
            fixture_path = ROOT / fixture_path

        features = load_csv_frame(args.input, parse_dates=["date"])
        model = BaselinePoissonModel(**model_cfg).fit(features)

        fixtures, fixture_note = _build_simulation_fixtures(
            features=features,
            fixture_path=fixture_path,
            default_neutral_site=parse_bool(fixture_cfg.get("neutral_site", True)),
            allow_placeholder_fixtures=parse_bool(fixture_cfg.get("allow_placeholder_fixtures", True)),
            placeholder_prefix=str(group_cfg.get("team_prefix", "Placeholder")),
        )
        fixtures[["lambda_a", "lambda_b"]] = fixtures.apply(
            lambda row: pd.Series(
                model.predict_score_rates(row["team_a"], row["team_b"], neutral_site=parse_bool(row["neutral_site"]))
            ),
            axis=1,
        )

        result = simulate_tournament(fixtures, n_sims=n_sims, rng_seed=random_seed, model=model)
        out = result["stage_rates"]
        out_path = Path(args.output)
        write_csv_artifact(
            out,
            out_path,
            artifact_type="simulation_stage_rates",
            source_paths=[args.input, fixture_path],
            config_path=args.config,
            params={"n_sims": n_sims, "random_seed": random_seed, "fixtures": fixture_note},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        champion_suffix = str(artifact_cfg.get("champion_rates_suffix", "champion_rates"))
        champion_out_path = out_path.with_name(f"{out_path.stem}_{champion_suffix}.csv")
        write_csv_artifact(
            result["champion_rates"],
            champion_out_path,
            artifact_type="simulation_champion_rates",
            source_paths=[out_path],
            config_path=args.config,
            params={"n_sims": n_sims, "random_seed": random_seed},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )

        logger.info("Simulation fixtures: %s", fixture_note)
        logger.info("Completed %s simulations; wrote stage rates to %s", n_sims, out_path.resolve())
        logger.info("Wrote champion rates to %s", champion_out_path.resolve())
        logger.info("Top 10 champion rates:\n%s", result["champion_rates"].head(10).to_string(index=False))

    run_script("wc26.sim", _run)


if __name__ == "__main__":
    main()
