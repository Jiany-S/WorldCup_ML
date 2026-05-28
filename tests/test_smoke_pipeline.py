from __future__ import annotations

import pandas as pd
import pytest

from wc26.features.match_features import build_match_features
from wc26.models.baseline import BaselinePoissonModel
from wc26.simulation.monte_carlo import simulate_group_stage, simulate_tournament
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels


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
    assert tournament["round_of_32_bracket"] is None


def test_full_tournament_simulation_returns_champion_rates() -> None:
    class ConstantModel:
        def predict_score_rates(self, team_a: str, team_b: str, neutral_site: bool = False) -> tuple[float, float]:
            return (1.4, 1.1) if team_a < team_b else (1.1, 1.4)

    groups = {label: [f"{label}{idx}" for idx in range(1, 5)] for label in group_labels()}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["lambda_a"] = 1.2
    fixtures["lambda_b"] = 0.9

    tournament = simulate_tournament(fixtures, n_sims=5, rng_seed=11, model=ConstantModel())

    assert tournament["round_of_32_bracket"] is not None
    assert tournament["full_knockout_bracket"] is not None
    assert tournament["last_knockout_results"] is not None
    assert len(tournament["last_knockout_results"]) == 32
    assert abs(tournament["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9


def test_tournament_rejects_non_positive_simulation_count() -> None:
    fixtures = pd.DataFrame([{"group": "A", "team_a": "A", "team_b": "B", "lambda_a": 1.0, "lambda_b": 1.0}])

    with pytest.raises(ValueError, match="n_sims must be positive"):
        simulate_tournament(fixtures, n_sims=0)
