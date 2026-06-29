from __future__ import annotations

import math

import numpy as np
import pandas as pd

from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.dynamic_match import simulate_dynamic_match


def _model() -> DynamicStrengthModel:
    return DynamicStrengthModel().fit(_matches())


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 3, "goals_b": 0},
            {"date": "2025-02-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2025-03-01", "team_a": "B", "team_b": "A", "goals_a": 0, "goals_b": 2},
        ]
    )


def test_dynamic_match_deterministic_with_seed_and_valid() -> None:
    model = _model()
    a = simulate_dynamic_match("A", "B", model, rng=np.random.default_rng(1), knockout=True, include_trace=True)
    b = simulate_dynamic_match("A", "B", model, rng=np.random.default_rng(1), knockout=True, include_trace=True)

    assert a["goals_a"] == b["goals_a"]
    assert a["winner"] is not None
    assert a["shots_a"] >= 0
    assert a["game_state_trace"]


def test_non_knockout_can_draw_and_stronger_team_average() -> None:
    model = _model()
    goals_a = []
    goals_b = []
    for seed in range(20):
        result = simulate_dynamic_match("A", "B", model, rng=np.random.default_rng(seed), knockout=False)
        goals_a.append(result["goals_a"])
        goals_b.append(result["goals_b"])
    assert sum(goals_a) / len(goals_a) >= sum(goals_b) / len(goals_b)


def test_dynamic_match_respects_neutral_site_context() -> None:
    model = DynamicStrengthModel(home_advantage_log=math.log(1.5)).fit(_matches())

    neutral = simulate_dynamic_match(
        "A",
        "B",
        model,
        context={"neutral_site": True},
        rng=np.random.default_rng(7),
        knockout=False,
    )
    non_neutral = simulate_dynamic_match(
        "A",
        "B",
        model,
        context={"neutral_site": False},
        rng=np.random.default_rng(7),
        knockout=False,
    )

    assert non_neutral["lambda_a"] > neutral["lambda_a"]
