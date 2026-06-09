from __future__ import annotations

import pandas as pd
import pytest

from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel


def test_bayesian_skeleton_instantiates_and_defers_inference() -> None:
    model = DynamicBayesianTeamModel()

    with pytest.raises(NotImplementedError, match="Sprint 3"):
        model.fit(pd.DataFrame())
