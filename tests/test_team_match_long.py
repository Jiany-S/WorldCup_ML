from __future__ import annotations

import pandas as pd
import pytest

from wc26.features.team_match_long import build_team_match_long


def test_team_match_long_creates_two_rows_per_scored_match() -> None:
    matches = pd.DataFrame(
        [
            {
                "match_id": "match_1",
                "date": "2025-03-21",
                "competition": "Friendly",
                "stage": "Group",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 2,
                "goals_b": 1,
                "neutral_site": True,
                "venue": "Example Stadium",
                "source": "test",
                "source_match_id": "src-1",
            }
        ]
    )

    out = build_team_match_long(matches)

    assert len(out) == 2
    assert out["match_id"].tolist() == ["match_1", "match_1"]
    assert out["team"].tolist() == ["United States", "Canada"]
    assert out["opponent"].tolist() == ["Canada", "United States"]
    assert out["is_team_a"].tolist() == [True, False]
    assert out["goals_for"].tolist() == [2, 1]
    assert out["goals_against"].tolist() == [1, 2]
    assert out["result"].tolist() == ["win", "loss"]
    assert out["venue"].tolist() == ["Example Stadium", "Example Stadium"]
    assert out["match_weight"].tolist() == [1.0, 1.0]


def test_team_match_long_supports_future_fixture_without_goals() -> None:
    fixtures = pd.DataFrame(
        [
            {
                "date": "2026-06-11",
                "competition": "FIFA World Cup",
                "team_a": "A1",
                "team_b": "A2",
                "neutral_site": True,
            }
        ]
    )

    out = build_team_match_long(fixtures)

    assert len(out) == 2
    assert out["match_id"].notna().all()
    assert out["goals_for"].isna().all()
    assert out["goals_against"].isna().all()
    assert out["result"].isna().all()


def test_team_match_long_rejects_partial_scores() -> None:
    matches = pd.DataFrame(
        [
            {
                "date": "2025-03-21",
                "competition": "Friendly",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 1,
            }
        ]
    )

    with pytest.raises(ValueError, match="goals_a and goals_b"):
        build_team_match_long(matches)


def test_team_match_long_requires_core_columns() -> None:
    with pytest.raises(ValueError, match="Missing columns"):
        build_team_match_long(pd.DataFrame([{"team_a": "A"}]))
