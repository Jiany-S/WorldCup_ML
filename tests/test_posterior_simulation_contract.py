from __future__ import annotations

import pandas as pd
import pytest

from wc26.simulation.posterior import validate_posterior_score_rate_draws


def test_valid_posterior_draws_table_passes_validation() -> None:
    draws = pd.DataFrame(
        [
            {"fixture_id": "f1", "draw_id": 1, "lambda_a": 1.2, "lambda_b": 0.9},
            {"fixture_id": "f1", "draw_id": 0, "lambda_a": 1.1, "lambda_b": 1.0},
        ]
    )

    out = validate_posterior_score_rate_draws(draws)

    assert out["draw_id"].tolist() == [0, 1]


def test_missing_posterior_draw_columns_fail_clearly() -> None:
    with pytest.raises(ValueError, match="Missing posterior draw columns"):
        validate_posterior_score_rate_draws(pd.DataFrame([{"fixture_id": "f1"}]))
