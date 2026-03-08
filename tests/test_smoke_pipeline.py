from __future__ import annotations

import pandas as pd

from wc26.features.match_features import build_match_features
from wc26.models.baseline import BaselinePoissonModel
from wc26.simulation.monte_carlo import simulate_group_stage, simulate_tournament
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures


def test_smoke_pipeline_end_to_end() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-10", "competition": "Friendly", "team_a": "United States", "team_b": "Mexico", "goals_a": 1, "goals_b": 1},
            {"date": "2025-01-11", "competition": "Friendly", "team_a": "Canada", "team_b": "Costa Rica", "goals_a": 2, "goals_b": 0},
            {"date": "2025-02-10", "competition": "Friendly", "team_a": "United States", "team_b": "Canada", "goals_a": 2, "goals_b": 1},
            {"date": "2025-02-11", "competition": "Friendly", "team_a": "Mexico", "team_b": "Costa Rica", "goals_a": 3, "goals_b": 0},
            {"date": "2025-03-10", "competition": "Friendly", "team_a": "Costa Rica", "team_b": "United States", "goals_a": 0, "goals_b": 1},
            {"date": "2025-03-11", "competition": "Friendly", "team_a": "Mexico", "team_b": "Canada", "goals_a": 1, "goals_b": 1},
        ]
    )

    features = build_match_features(matches, rolling_window=3)
    model = BaselinePoissonModel().fit(features)

    groups = {"A": ["United States", "Mexico", "Canada", "Costa Rica"]}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures[["lambda_a", "lambda_b"]] = fixtures.apply(
        lambda row: pd.Series(model.predict_score_rates(row["team_a"], row["team_b"])), axis=1
    )

    ranked_groups = simulate_group_stage(fixtures)
    assert "A" in ranked_groups
    assert len(ranked_groups["A"]) == 4

    tournament = simulate_tournament(fixtures, n_sims=50, rng_seed=7)
    qual = tournament["qualification_rates"]
    assert len(qual) == 4
    assert qual["qualify_rate"].between(0, 1).all()
