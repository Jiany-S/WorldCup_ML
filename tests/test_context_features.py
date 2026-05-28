from __future__ import annotations

import pandas as pd

from wc26.features.context import add_host_context, add_team_context


def test_add_team_context_is_noop_when_context_missing() -> None:
    matches = pd.DataFrame([{"team_a": "USA", "team_b": "B"}])

    out = add_team_context(matches, None)

    assert out.equals(matches)


def test_add_team_context_joins_confederations() -> None:
    matches = pd.DataFrame([{"team_a": "USA", "team_b": "Mexico"}])
    context = pd.DataFrame(
        [
            {"team": "United States", "confederation": "CONCACAF"},
            {"team": "Mexico", "confederation": "CONCACAF"},
        ]
    )

    out = add_team_context(matches, context)

    assert out.loc[0, "confederation_a"] == "CONCACAF"
    assert out.loc[0, "confederation_b"] == "CONCACAF"


def test_add_host_context_joins_by_venue() -> None:
    matches = pd.DataFrame([{"venue": "Example Stadium"}])
    context = pd.DataFrame([{"venue": "Example Stadium", "country": "Canada"}])

    out = add_host_context(matches, context)

    assert out.loc[0, "host_country"] == "Canada"
