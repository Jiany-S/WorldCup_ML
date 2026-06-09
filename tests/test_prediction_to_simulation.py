from __future__ import annotations

import pandas as pd

from wc26.simulation.monte_carlo import simulate_tournament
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

    result = simulate_tournament(predictions, n_sims=2, rng_seed=11, model=FakeProtocolModel())

    validate_stage_rates(result["stage_rates"])
    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
