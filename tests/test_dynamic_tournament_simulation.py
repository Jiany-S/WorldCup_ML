from __future__ import annotations

import pandas as pd

from wc26.models.baseline import BaselinePoissonModel
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.dynamic_tournament import simulate_dynamic_tournament
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels


def _fixtures() -> pd.DataFrame:
    teams = [f"T{i:02d}" for i in range(1, 49)]
    groups = {label: teams[idx * 4 : (idx + 1) * 4] for idx, label in enumerate(group_labels())}
    return create_round_robin_group_fixtures(groups).assign(stage="group", neutral_site=True)


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "T01", "team_b": "T02", "goals_a": 2, "goals_b": 0},
            {"date": "2025-01-02", "team_a": "T03", "team_b": "T04", "goals_a": 1, "goals_b": 1},
            {"date": "2025-01-03", "team_a": "T05", "team_b": "T06", "goals_a": 0, "goals_b": 1},
            {"date": "2025-01-04", "team_a": "T07", "team_b": "T08", "goals_a": 3, "goals_b": 1},
        ]
    )


def test_dynamic_tournament_runs_and_traces() -> None:
    model = DynamicStrengthModel().fit(_matches())
    result = simulate_dynamic_tournament(_fixtures(), n_sims=3, rng_seed=4, model=model, collect_traces=True)

    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
    traces = result["path_traces"]
    assert traces is not None
    assert traces.groupby("sim_id")["champion"].sum().eq(1).all()


def test_normal_baseline_simulation_unaffected() -> None:
    fixtures = _fixtures()
    fixtures[["lambda_a", "lambda_b"]] = 1.2
    model = BaselinePoissonModel().fit(_matches())
    result = simulate_tournament(fixtures, n_sims=1, rng_seed=1, model=model)

    assert result["path_traces"] is None
