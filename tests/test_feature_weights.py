from __future__ import annotations

import pandas as pd

from wc26.features.weights import add_match_importance_weights, add_recency_weights


def test_recency_weights_decay_for_older_matches() -> None:
    matches = pd.DataFrame({"date": ["2025-01-01", "2025-01-11"]})

    out = add_recency_weights(matches, as_of_date="2025-01-11", half_life_days=10)

    assert out.loc[1, "recency_weight"] == 1.0
    assert out.loc[0, "recency_weight"] < out.loc[1, "recency_weight"]


def test_match_importance_weights_use_defaults_for_unknown_values() -> None:
    matches = pd.DataFrame(
        [
            {"competition": "World Cup", "stage": "final"},
            {"competition": "Friendly", "stage": "unknown"},
        ]
    )

    out = add_match_importance_weights(
        matches,
        competition_weights={"World Cup": 2.0},
        stage_weights={"final": 1.5},
    )

    assert out.loc[0, "match_weight"] == 3.0
    assert out.loc[1, "match_weight"] == 1.0
