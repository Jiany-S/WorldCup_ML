"""Rolling-form feature helpers."""

from __future__ import annotations

import pandas as pd


def prior_goal_mean(rows: pd.DataFrame, field: str, window: int) -> pd.Series:
    """Use the last games before today in a team/date-sorted long frame."""
    day = pd.to_datetime(rows["date"]).dt.normalize()
    goals = pd.to_numeric(rows[field], errors="coerce")
    rolling = goals.groupby(rows["team"]).transform(
        lambda s: s.shift(1).rolling(window=window, min_periods=1).mean()
    )
    # Every match for a team on one day sees the state before that day's first game.
    # Fill debuts before broadcasting so groupby.first cannot select a later score.
    history = goals.groupby(day).agg(["sum", "count"]).cumsum().shift()
    prior = (history["sum"] / history["count"]).fillna(1.0)
    filled = rolling.fillna(day.map(prior))
    return filled.groupby([rows["team"], day]).transform("first")


def add_rolling_goal_form(matches: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """Add rolling goals-for/goals-against features for both teams in each match.

    Each team's matches on the same date share one pre-day state.
    """
    required = {"date", "team_a", "team_b", "goals_a", "goals_b"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for rolling form: {sorted(missing)}")

    out = matches.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values("date").reset_index(drop=True)
    out["_row_id"] = out.index

    team_a_rows = out[["_row_id", "date", "team_a", "goals_a", "goals_b"]].rename(
        columns={"team_a": "team", "goals_a": "goals_for", "goals_b": "goals_against"}
    )
    team_a_rows["side"] = "a"

    team_b_rows = out[["_row_id", "date", "team_b", "goals_b", "goals_a"]].rename(
        columns={"team_b": "team", "goals_b": "goals_for", "goals_a": "goals_against"}
    )
    team_b_rows["side"] = "b"

    long_df = pd.concat([team_a_rows, team_b_rows], ignore_index=True).sort_values(["team", "date", "_row_id"])

    long_df["rolling_goals_for"] = prior_goal_mean(long_df, "goals_for", window)
    long_df["rolling_goals_against"] = prior_goal_mean(long_df, "goals_against", window)

    a_feats = long_df[long_df["side"] == "a"][
        ["_row_id", "rolling_goals_for", "rolling_goals_against"]
    ].rename(
        columns={
            "rolling_goals_for": "rolling_goals_for_a",
            "rolling_goals_against": "rolling_goals_against_a",
        }
    )
    b_feats = long_df[long_df["side"] == "b"][
        ["_row_id", "rolling_goals_for", "rolling_goals_against"]
    ].rename(
        columns={
            "rolling_goals_for": "rolling_goals_for_b",
            "rolling_goals_against": "rolling_goals_against_b",
        }
    )

    out = out.merge(a_feats, on="_row_id", how="left").merge(b_feats, on="_row_id", how="left")
    return out.drop(columns=["_row_id"])
