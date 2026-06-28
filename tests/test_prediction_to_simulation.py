from __future__ import annotations

import numpy as np
import pandas as pd

from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.simulation.monte_carlo import simulate_knockout_bracket, simulate_tournament
from wc26.simulation.outputs import validate_stage_rates
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels


class FakeProtocolModel:
    def fit(self, matches: pd.DataFrame) -> "FakeProtocolModel":
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, object] | None = None,
    ) -> tuple[float, float]:
        return 1.4, 1.0

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, object] | None = None,
    ) -> dict[str, float]:
        return {"team_a_win": 0.5, "draw": 0.25, "team_b_win": 0.25}


def test_prediction_table_can_drive_group_stage_and_protocol_model_drives_knockout() -> None:
    teams = [f"T{i:02d}" for i in range(1, NUM_TEAMS + 1)]
    groups = {label: teams[i * 4 : (i + 1) * 4] for i, label in enumerate(group_labels())}
    predictions = create_round_robin_group_fixtures(groups)
    predictions[["p_team_a_win", "p_draw", "p_team_b_win"]] = pd.DataFrame(
        [[0.45, 0.25, 0.30]] * len(predictions),
        index=predictions.index,
    )

    result = simulate_tournament(
        predictions,
        n_sims=2,
        rng_seed=11,
        model=FakeProtocolModel(),
        collect_traces=True,
        model_variant="fake",
    )

    validate_stage_rates(result["stage_rates"])
    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
    traces = result["path_traces"]
    assert traces is not None
    assert len(traces) == NUM_TEAMS * 2
    assert {"fake"} == set(traces["model_variant"])
    assert len(traces[traces["champion"].astype(bool)]) == 2

    default_result = simulate_tournament(predictions, n_sims=1, rng_seed=11, model=FakeProtocolModel())
    assert default_result["path_traces"] is None


def test_feature_baseline_hydrates_generated_knockout_context() -> None:
    training = pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 2,
                "goals_b": 0,
                "team_a_rating": 1800,
                "team_b_rating": 1200,
                "team_a_rating_rank": 2,
                "team_b_rating_rank": 80,
                "rolling_goals_for_a": 2.0,
                "rolling_goals_for_b": 0.8,
                "rolling_goals_against_a": 0.7,
                "rolling_goals_against_b": 1.8,
            },
            {
                "date": "2025-02-01",
                "team_a": "B",
                "team_b": "A",
                "goals_a": 0,
                "goals_b": 1,
                "team_a_rating": 1200,
                "team_b_rating": 1800,
                "team_a_rating_rank": 80,
                "team_b_rating_rank": 2,
                "rolling_goals_for_a": 0.8,
                "rolling_goals_for_b": 2.0,
                "rolling_goals_against_a": 1.8,
                "rolling_goals_against_b": 0.7,
            },
        ]
    )
    model = FeatureAwareBaselineModel().fit(training)
    bracket = pd.DataFrame(
        [
            {
                "match_no": 1,
                "stage": "final",
                "date": "2026-07-19",
                "venue": "Test Venue",
                "team_a": "A",
                "team_b": "B",
                "team_a_slot": "A",
                "team_b_slot": "B",
            }
        ]
    )

    simulate_knockout_bracket(bracket, model=model, rng=np.random.default_rng(1))

    assert model.last_hydration_source_ == "hydrated"
    assert model.last_hydrated_context_["rating_diff"] == 600
