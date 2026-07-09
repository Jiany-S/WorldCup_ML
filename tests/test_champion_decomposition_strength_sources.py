from __future__ import annotations

import pandas as pd

from wc26.reporting.champion_decomposition import (
    champion_decomposition,
    combine_strength_sources,
    pairwise_strength_rank,
    suspicion_flags,
    team_strength_rank,
)


def test_pairwise_and_rating_fallback_scores_use_separate_columns() -> None:
    pairwise = pd.DataFrame(
        [
            {"team_a": "Spain", "team_b": "Argentina", "p_team_a_win": 0.5, "p_draw": 0.25},
            {"team_a": "Argentina", "team_b": "Spain", "p_team_a_win": 0.3, "p_draw": 0.25},
        ]
    )
    fixtures = pd.DataFrame([{"team_a": "Switzerland", "team_b": "Canada", "team_a_rating": 1953, "team_b_rating": 1905}])

    strength = combine_strength_sources(pairwise_strength_rank(pairwise), team_strength_rank(fixtures, pd.DataFrame()))
    switzerland = strength[strength["team"].eq("Switzerland")].iloc[0]

    assert pd.isna(switzerland["pairwise_strength_score"])
    assert switzerland["fallback_rating_strength_score"] == 1953
    assert switzerland["strength_source"] == "rating_fallback"
    assert pd.to_numeric(strength["pairwise_strength_score"], errors="coerce").dropna().between(0, 3).all()


def test_suspicion_flags_do_not_treat_rating_fallback_as_pairwise_rank() -> None:
    decomposition = pd.DataFrame(
        [
            {"team": "Fallback FC", "champion_rate": 0.10, "pairwise_strength_rank": pd.NA, "fallback_strength_rank": 40, "champion_given_final": 0.5},
            {"team": "Pairwise FC", "champion_rate": 0.09, "pairwise_strength_rank": 31, "champion_given_final": 0.5},
        ]
    )

    flags = suspicion_flags(decomposition, pd.DataFrame(), pd.DataFrame())

    assert "Fallback FC" not in set(flags["team"])
    assert "Pairwise FC" in set(flags["team"])


def test_champion_decomposition_keeps_swiss_rating_out_of_pairwise_score() -> None:
    stage = pd.DataFrame([{"team": "Switzerland", "champion_rate": 0.02, "reach_final_rate": 0.05}])
    strength = pd.DataFrame(
        [
            {
                "team": "Switzerland",
                "pairwise_strength_rank": pd.NA,
                "pairwise_strength_score": pd.NA,
                "fallback_strength_rank": 1,
                "fallback_rating_strength_score": 1953,
                "strength_source": "rating_fallback",
            }
        ]
    )

    out = champion_decomposition(stage, pd.DataFrame(), strength)

    assert pd.isna(out.loc[0, "pairwise_strength_score"])
    assert out.loc[0, "fallback_rating_strength_score"] == 1953
