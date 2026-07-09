from __future__ import annotations

import pandas as pd

from wc26.data.training_universe import TrainingUniverseConfig
from wc26.models.training_universe_wrapper import TrainingUniverseModelWrapper


class RecordingModel:
    def __init__(self) -> None:
        self.fit_rows: pd.DataFrame | None = None
        self.sample_weight: pd.Series | None = None

    def fit(self, matches: pd.DataFrame, sample_weight: pd.Series | None = None) -> "RecordingModel":
        self.fit_rows = matches.copy()
        self.sample_weight = sample_weight.copy() if sample_weight is not None else None
        return self

    def predict_score_rates(self, *args, **kwargs) -> tuple[float, float]:
        return 1.0, 1.0

    def predict_match_outcome_probs(self, *args, **kwargs) -> dict[str, float]:
        return {"team_a_win": 1 / 3, "draw": 1 / 3, "team_b_win": 1 / 3}


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2020-01-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0, "competition": "Friendly"},
            {"date": "2022-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "competition": "Friendly"},
        ]
    )


def test_training_universe_wrapper_uses_split_local_max_date_for_decay() -> None:
    wrapper = TrainingUniverseModelWrapper(
        RecordingModel,
        TrainingUniverseConfig(enabled=True, use_time_decay=True, half_life_days=365, exclude_non_fifa_teams=False, exclude_low_relevance_competitions=False),
    )
    train = _matches().iloc[[0]]

    wrapper.fit(train)

    assert str(wrapper.last_fit_as_of_date_.date()) == "2020-01-01"
    assert wrapper.model.fit_rows["date"].max() == "2020-01-01"
    assert wrapper.model.sample_weight is not None


def test_training_universe_wrapper_full_fit_uses_full_frame_max_date() -> None:
    wrapper = TrainingUniverseModelWrapper(
        RecordingModel,
        TrainingUniverseConfig(enabled=True, use_time_decay=True, half_life_days=365, exclude_non_fifa_teams=False, exclude_low_relevance_competitions=False),
    )

    wrapper.fit(_matches())

    assert str(wrapper.last_fit_as_of_date_.date()) == "2022-01-01"
    assert len(wrapper.model.fit_rows) == 2
