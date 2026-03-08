"""Run Sprint 1 tournament simulation skeleton."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.baseline import BaselinePoissonModel
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels
from wc26.utils.io import read_yaml, write_csv
from wc26.utils.logging import get_logger
from wc26.utils.paths import config_dir, data_dir


def _build_placeholder_groups(seed_teams: list[str]) -> dict[str, list[str]]:
    all_teams = list(dict.fromkeys(seed_teams))
    extra_needed = max(0, NUM_TEAMS - len(all_teams))
    all_teams.extend([f"Placeholder_{i:02d}" for i in range(1, extra_needed + 1)])
    all_teams = all_teams[:NUM_TEAMS]

    labels = group_labels()
    return {label: all_teams[i * 4 : (i + 1) * 4] for i, label in enumerate(labels)}


def main() -> None:
    """Run baseline-model tournament simulation."""
    logger = get_logger("wc26.sim")
    sim_cfg = read_yaml(config_dir("simulation.yaml"))
    n_sims = int(sim_cfg["simulation"]["n_sims"])
    random_seed = int(sim_cfg["simulation"]["random_seed"])

    features = pd.read_csv(data_dir("processed", "match_features.csv"), parse_dates=["date"])
    model = BaselinePoissonModel().fit(features)

    groups = _build_placeholder_groups(sorted(set(features["team_a"]).union(set(features["team_b"]))))
    fixtures = create_round_robin_group_fixtures(groups)

    fixtures[["lambda_a", "lambda_b"]] = fixtures.apply(
        lambda row: pd.Series(model.predict_score_rates(row["team_a"], row["team_b"])), axis=1
    )

    result = simulate_tournament(fixtures, n_sims=n_sims, rng_seed=random_seed)
    out = result["qualification_rates"]
    out_path = data_dir("processed", "qualification_rates.csv")
    write_csv(out, out_path)

    logger.info("Completed %s simulations; wrote qualification rates to %s", n_sims, out_path)
    logger.info("Top 10 qualification rates:\n%s", out.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
