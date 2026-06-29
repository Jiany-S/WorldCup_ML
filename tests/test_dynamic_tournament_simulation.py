from __future__ import annotations

import pandas as pd

from wc26.models.baseline import BaselinePoissonModel
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.dynamic_tournament import _sort_group_fixture_rows, simulate_dynamic_tournament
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
    assert result["dynamic_state_traces"] is None


def test_normal_baseline_simulation_unaffected() -> None:
    fixtures = _fixtures()
    fixtures[["lambda_a", "lambda_b"]] = 1.2
    model = BaselinePoissonModel().fit(_matches())
    result = simulate_tournament(fixtures, n_sims=1, rng_seed=1, model=model)

    assert result["path_traces"] is None


def test_dynamic_tournament_state_trace_collection_and_state_isolation() -> None:
    model = DynamicStrengthModel().fit(_matches())
    original_lookup = {team: values.copy() for team, values in model.team_state_lookup_.items()}
    result = simulate_dynamic_tournament(
        _fixtures(),
        n_sims=2,
        rng_seed=4,
        model=model,
        collect_state_traces=True,
    )

    traces = result["dynamic_state_traces"]
    assert traces is not None
    assert {
        "sim_id",
        "model_variant",
        "match_no",
        "stage",
        "team",
        "opponent",
        "pre_attack_score",
        "post_attack_score",
        "pre_defense_score",
        "post_defense_score",
        "pre_form_score",
        "post_form_score",
        "xg_for",
        "xg_against",
        "goals_for",
        "goals_against",
        "state_update_weight",
    }.issubset(traces.columns)
    assert model.team_state_lookup_ == original_lookup


def test_dynamic_group_fixture_rows_sort_before_updates() -> None:
    shuffled = pd.DataFrame(
        [
            {"fixture_id": "m3", "date": "2026-06-13", "match_no": 3, "team_a": "A", "team_b": "B"},
            {"fixture_id": "m1", "date": "2026-06-11", "match_no": 1, "team_a": "A", "team_b": "C"},
            {"fixture_id": "m2", "date": "2026-06-12", "match_no": 2, "team_a": "B", "team_b": "C"},
        ]
    )

    sorted_rows = _sort_group_fixture_rows(shuffled)

    assert list(sorted_rows["fixture_id"]) == ["m1", "m2", "m3"]
