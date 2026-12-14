"""Regression checks on match-day information and dated forecasts."""

import pandas as pd
import pytest

from wc26.features.fixture_inputs import build_fixture_prediction_input
from wc26.features.match_features import build_match_features
from wc26.features.team_match_long import build_team_match_long
from wc26.features.team_state import add_team_state_features


def _games(goals: int) -> pd.DataFrame:
    return pd.DataFrame(
        [
            ("one", "2025-01-01", "A", "B", 2, 1),
            ("two", "2025-01-02", "A", "C", goals, 0),
            ("three", "2025-01-02", "A", "D", 1, 0),
            ("four", "2025-01-03", "A", "D", 2, 0),
        ],
        columns=["match_id", "date", "team_a", "team_b", "goals_a", "goals_b"],
    ).assign(competition="Friendly")


@pytest.mark.parametrize("long_format", [False, True])
def test_rolling_features_ignore_current_and_later_results(long_format):
    def features(goals):
        if long_format:
            state = add_team_state_features(build_team_match_long(_games(goals)))
            return state.set_index(["match_id", "team"]).filter(regex="rolling_|opp_adjusted").sort_index()
        return build_match_features(_games(goals)).set_index("match_id").filter(regex="rolling_").sort_index()

    before, after = features(0), features(8)
    pd.testing.assert_frame_equal(before.loc[["one", "two", "three"]], after.loc[["one", "two", "three"]])
    assert not before.loc[["four"]].equals(after.loc[["four"]])
    if long_format:
        assert before.at[("three", "A"), "rolling_goals_for"] == 2
    else:
        assert before.at["three", "rolling_goals_for_a"] == 2


def test_early_forecast_freezes_ratings_before_future_fixture():
    fixture = pd.DataFrame([{
        "fixture_id": "f", "stage": "group", "team_a": "A", "team_b": "B",
        "neutral_site": True, "date": "2025-01-10",
    }])
    ratings = pd.DataFrame([
        ("2025-01-01", "A", 1500), ("2025-01-01", "B", 1500),
        ("2025-01-02", "A", 1510), ("2025-01-05", "A", 1600),
    ], columns=["date", "team", "rating"]).assign(rating_type="elo_internal")
    frozen = build_fixture_prediction_input(fixture, ratings=ratings, as_of_date="2025-01-02")
    assert frozen.rating_a.iat[0] == 1510
    assert frozen.date.iat[0] == pd.Timestamp("2025-01-10")
