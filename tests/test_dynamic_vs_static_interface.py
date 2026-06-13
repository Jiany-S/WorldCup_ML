from __future__ import annotations

import pandas as pd
import pytest

from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.models.bayesian_static import BayesianStaticPoissonModel


def test_dynamic_model_exposes_protocol_methods() -> None:
    model = DynamicBayesianTeamModel()

    assert callable(model.fit)
    assert callable(model.predict_score_rates)
    assert callable(model.predict_match_outcome_probs)
    assert callable(model.sample_score_rates)
    assert hasattr(BayesianStaticPoissonModel(), "sample_score_rates")


def test_dynamic_model_unfitted_prediction_raises_clear_error() -> None:
    model = DynamicBayesianTeamModel()

    with pytest.raises(RuntimeError, match="must be fitted"):
        model.predict_score_rates("A", "B")


def test_dynamic_model_requires_date_for_fit() -> None:
    model = DynamicBayesianTeamModel()
    matches = pd.DataFrame([{"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0}])

    with pytest.raises(ValueError, match="Missing columns"):
        model.fit(matches)
