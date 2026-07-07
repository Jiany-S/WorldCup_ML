from __future__ import annotations

import numpy as np
import pandas as pd

from scripts.run_final_pipeline import (
    _champion_decomposition,
    _opponent_frequencies_from_traces,
    _suspicion_flags,
)
from wc26.simulation.monte_carlo import penalty_shootout_probability
from wc26.simulation.rules_2026 import empty_group_table, rank_group_table


def test_penalty_probability_is_mild_not_lambda_ratio_dominated() -> None:
    p = penalty_shootout_probability(3.0, 0.5, alpha=0.15)
    raw_ratio = 3.0 / 3.5

    assert 0.55 < p < 0.60
    assert p < raw_ratio
    assert penalty_shootout_probability(10.0, 0.1, alpha=1.0) <= 0.60
    assert penalty_shootout_probability(0.1, 10.0, alpha=1.0) >= 0.40
    assert penalty_shootout_probability(1.0, 1.0) == 0.5
    assert penalty_shootout_probability(None, None) == 0.5


def test_random_lot_tiebreak_is_seeded_reproducible_and_not_alphabetical() -> None:
    table = empty_group_table(["A", "B", "C", "D"])
    first = rank_group_table(table, rng=np.random.default_rng(7))["team"].tolist()
    second = rank_group_table(table, rng=np.random.default_rng(7))["team"].tolist()

    assert first == second
    assert first != ["A", "B", "C", "D"]


def test_path_frequency_and_decomposition_schema() -> None:
    fixtures = pd.DataFrame(
        [
            {"group": "A", "team_a": "A", "team_b": "B"},
            {"group": "A", "team_a": "A", "team_b": "C"},
            {"group": "A", "team_a": "B", "team_b": "C"},
        ]
    )
    traces = pd.DataFrame(
        [
            {"sim_id": 0, "model_variant": "m", "team": "A", "round_of_32_opponent": "B", "round_of_16_opponent": None, "quarter_final_opponent": None, "semi_final_opponent": None, "final_opponent": None},
            {"sim_id": 1, "model_variant": "m", "team": "A", "round_of_32_opponent": "C", "round_of_16_opponent": None, "quarter_final_opponent": None, "semi_final_opponent": None, "final_opponent": None},
        ]
    )
    freq = _opponent_frequencies_from_traces(traces, fixtures, num_sims=2, model_variant="m")
    stage = pd.DataFrame(
        [{"team": "A", "qualify_rate": 1.0, "reach_quarter_final_rate": 0.5, "reach_semi_final_rate": 0.2, "reach_final_rate": 0.1, "champion_rate": 0.04}]
    )
    strength = pd.DataFrame([{"team": "A", "strength_value": 1.0, "pairwise_strength_rank": 1}])
    decomposition = _champion_decomposition(stage, freq, strength)

    assert {"model_variant", "team", "round", "opponent", "frequency_given_reached_round"} <= set(freq.columns)
    assert {"champion_given_final", "average_knockout_path_difficulty", "pairwise_strength_rank", "path_advantage_score"} <= set(decomposition.columns)


def test_suspicion_flags_schema_and_no_odds_requirement() -> None:
    decomposition = pd.DataFrame(
        [
            {"team": "A", "champion_rate": 0.2, "reach_final_rate": 0.3, "champion_given_final": 0.67, "pairwise_strength_rank": 30},
            {"team": "B", "champion_rate": 0.01, "reach_final_rate": 0.1, "champion_given_final": 0.1, "pairwise_strength_rank": 1},
        ]
    )
    flags = _suspicion_flags(decomposition, pd.DataFrame(), pd.DataFrame())

    assert {"flag", "team", "severity", "details"} == set(flags.columns)
    assert "high_champion_outside_top25_strength" in set(flags["flag"])
