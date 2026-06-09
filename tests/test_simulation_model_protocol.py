from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from wc26.simulation.monte_carlo import simulate_group_stage, simulate_tournament
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels


@dataclass
class FakeProtocolModel:
    contexts: list[dict[str, Any]] = field(default_factory=list)

    def fit(self, matches: pd.DataFrame) -> "FakeProtocolModel":
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        self.contexts.append(dict(context) if context is not None else {})
        return 1.4, 1.0

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        return {"team_a_win": 0.5, "draw": 0.25, "team_b_win": 0.25}


def _full_fixture_frame() -> pd.DataFrame:
    teams = [f"T{i:02d}" for i in range(1, NUM_TEAMS + 1)]
    groups = {label: teams[i * 4 : (i + 1) * 4] for i, label in enumerate(group_labels())}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["neutral_site"] = True
    return fixtures


def test_group_stage_uses_protocol_model_and_passes_context() -> None:
    fixtures = pd.DataFrame(
        [
            {"group": "A", "team_a": "A1", "team_b": "A2", "neutral_site": "False", "venue": "V1"},
            {"group": "A", "team_a": "A3", "team_b": "A4", "neutral_site": "False", "venue": "V1"},
        ]
    )
    model = FakeProtocolModel()

    simulate_group_stage(fixtures, model=model)

    assert model.contexts[0]["venue"] == "V1"


def test_full_tournament_runs_with_protocol_model() -> None:
    result = simulate_tournament(_full_fixture_frame(), n_sims=2, rng_seed=7, model=FakeProtocolModel())

    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
    assert result["diagnostics"]["full_tournament"] is True
