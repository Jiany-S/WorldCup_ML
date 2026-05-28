import pandas as pd

from wc26.features.match_features import build_match_features


def test_sanity_feature_builder_runs() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-10", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"date": "2025-01-11", "competition": "Friendly", "team_a": "C", "team_b": "D", "goals_a": 0, "goals_b": 0},
            {
                "date": "2025-01-12",
                "competition": "Friendly",
                "team_a": "A",
                "team_b": "C",
                "goals_a": 2,
                "goals_b": 1,
                "neutral_site": True,
                "source_match_id": "fixture-3",
            },
        ]
    )
    out = build_match_features(matches, rolling_window=2)
    assert len(out) == 3
    assert "match_id" in out.columns
    assert out["rolling_goals_for_a"].notna().all()
    assert "neutral_site" in out.columns
    assert "source_match_id" in out.columns
