from __future__ import annotations

import pandas as pd
import pytest

from wc26.features.time_index import add_time_period_index, latest_period_at_or_before


def test_add_time_period_index_orders_months_chronologically() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-03-01", "team_a": "A"},
            {"date": "2025-01-15", "team_a": "B"},
            {"date": "2025-02-10", "team_a": "C"},
            {"date": "2025-01-20", "team_a": "D"},
        ]
    )

    out = add_time_period_index(matches, freq="monthly")

    assert out["time_period"].tolist() == ["2025-03", "2025-01", "2025-02", "2025-01"]
    assert out["time_period_index"].tolist() == [2, 0, 1, 0]


def test_latest_period_at_or_before_excludes_future_dates() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-15", "team_a": "A"},
            {"date": "2025-03-01", "team_a": "B"},
        ]
    )

    period, idx = latest_period_at_or_before(matches, "2025-02-01", freq="M")

    assert period == "2025-01"
    assert idx == 0


def test_latest_period_at_or_before_requires_history() -> None:
    matches = pd.DataFrame([{"date": "2025-03-01", "team_a": "A"}])

    with pytest.raises(ValueError, match="No fitted period"):
        latest_period_at_or_before(matches, "2025-01-01")
