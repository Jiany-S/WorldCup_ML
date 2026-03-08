"""Rolling-form feature helpers."""

from __future__ import annotations

import pandas as pd


def add_rolling_goal_form(matches: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """Add rolling goals-for/goals-against features for both teams in each match.

    Rolling values are computed from prior matches only (via shift),
    preventing target leakage.
    """
    required = {"date", "team_a", "team_b", "goals_a", "goals_b"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for rolling form: {sorted(missing)}")

    out = matches.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values("date").reset_index(drop=True)
    out["match_id"] = out.index

    team_a_rows = out[["match_id", "date", "team_a", "goals_a", "goals_b"]].rename(
        columns={"team_a": "team", "goals_a": "goals_for", "goals_b": "goals_against"}
    )
    team_a_rows["side"] = "a"

    team_b_rows = out[["match_id", "date", "team_b", "goals_b", "goals_a"]].rename(
        columns={"team_b": "team", "goals_b": "goals_for", "goals_a": "goals_against"}
    )
    team_b_rows["side"] = "b"

    long_df = pd.concat([team_a_rows, team_b_rows], ignore_index=True).sort_values(["team", "date", "match_id"])

    long_df["rolling_goals_for"] = long_df.groupby("team")["goals_for"].transform(
        lambda s: s.shift(1).rolling(window=window, min_periods=1).mean()
    )
    long_df["rolling_goals_against"] = long_df.groupby("team")["goals_against"].transform(
        lambda s: s.shift(1).rolling(window=window, min_periods=1).mean()
    )

    league_avg_goals = float(out[["goals_a", "goals_b"]].stack().mean())
    long_df["rolling_goals_for"] = long_df["rolling_goals_for"].fillna(league_avg_goals)
    long_df["rolling_goals_against"] = long_df["rolling_goals_against"].fillna(league_avg_goals)

    a_feats = long_df[long_df["side"] == "a"][
        ["match_id", "rolling_goals_for", "rolling_goals_against"]
    ].rename(
        columns={
            "rolling_goals_for": "rolling_goals_for_a",
            "rolling_goals_against": "rolling_goals_against_a",
        }
    )
    b_feats = long_df[long_df["side"] == "b"][
        ["match_id", "rolling_goals_for", "rolling_goals_against"]
    ].rename(
        columns={
            "rolling_goals_for": "rolling_goals_for_b",
            "rolling_goals_against": "rolling_goals_against_b",
        }
    )

    out = out.merge(a_feats, on="match_id", how="left").merge(b_feats, on="match_id", how="left")
    return out.drop(columns=["match_id"])
