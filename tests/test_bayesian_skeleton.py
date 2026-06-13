from __future__ import annotations

import pandas as pd
import pytest

from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel


def test_dynamic_bayesian_model_instantiates_and_validates_input() -> None:
    model = DynamicBayesianTeamModel()

    with pytest.raises(ValueError, match="Missing columns"):
        model.fit(pd.DataFrame())
