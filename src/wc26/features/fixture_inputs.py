"""Build feature-ready fixture prediction inputs."""

from __future__ import annotations

import pandas as pd

from wc26.features.ratings import add_asof_ratings
from wc26.features.team_state import latest_team_state


def build_fixture_prediction_input(
    fixtures: pd.DataFrame,
    team_state_features: pd.DataFrame | None = None,
    ratings: pd.DataFrame | None = None,
    *,
    as_of_date: str | pd.Timestamp,
) -> pd.DataFrame:
    """Attach latest team-state and rating features to future fixture rows."""
    required = {"fixture_id", "stage", "team_a", "team_b", "neutral_site"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns for prediction input: {sorted(missing)}")

    out = fixtures.copy()
    if "date" not in out.columns:
        out["date"] = pd.to_datetime(as_of_date)
    else:
        out["date"] = pd.to_datetime(out["date"]).fillna(pd.to_datetime(as_of_date))
    out["feature_as_of_date"] = pd.to_datetime(as_of_date).date()

    if team_state_features is not None:
        latest = latest_team_state(team_state_features, as_of_date=as_of_date)
        state_cols = [
            col
            for col in ["rolling_goals_for", "rolling_goals_against", "opp_adjusted_attack", "opp_adjusted_defense"]
            if col in latest.columns
        ]
        out = _join_state(out, latest[["team", *state_cols]], team_col="team_a", suffix="a")
        out = _join_state(out, latest[["team", *state_cols]], team_col="team_b", suffix="b")

    if ratings is not None:
        # Bound the source by the forecast cutoff as well as the fixture date.
        available = ratings[pd.to_datetime(ratings["date"]) <= pd.Timestamp(as_of_date)]
        out = add_asof_ratings(out, available)
    return out.reset_index(drop=True)


def _join_state(fixtures: pd.DataFrame, state: pd.DataFrame, *, team_col: str, suffix: str) -> pd.DataFrame:
    renamed = state.rename(
        columns={
            "team": team_col,
            "rolling_goals_for": f"rolling_goals_for_{suffix}",
            "rolling_goals_against": f"rolling_goals_against_{suffix}",
            "opp_adjusted_attack": f"opp_adjusted_attack_{suffix}",
            "opp_adjusted_defense": f"opp_adjusted_defense_{suffix}",
        }
    )
    return fixtures.merge(renamed, on=team_col, how="left")
