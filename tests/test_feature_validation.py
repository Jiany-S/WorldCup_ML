from __future__ import annotations

import pandas as pd
import pytest

from wc26.features.validation import validate_no_future_dates, validate_probability_columns


def test_validate_no_future_dates_passes_for_prior_features() -> None:
    frame = pd.DataFrame([{"date": "2025-01-10", "rating_as_of_date": "2025-01-01"}])

    validate_no_future_dates(frame)


def test_validate_no_future_dates_rejects_future_features() -> None:
    frame = pd.DataFrame([{"date": "2025-01-10", "rating_as_of_date": "2025-01-20"}])

    with pytest.raises(ValueError, match="future-dated"):
        validate_no_future_dates(frame)


def test_validate_probability_columns_rejects_bad_sums() -> None:
    frame = pd.DataFrame([{"p_team_a_win": 0.5, "p_draw": 0.5, "p_team_b_win": 0.5}])

    with pytest.raises(ValueError, match="sum to 1"):
        validate_probability_columns(frame)
