"""Team-state feature construction from team-match long rows."""

from __future__ import annotations

import pandas as pd


REQUIRED_COLUMNS = {"match_id", "date", "team", "opponent", "goals_for", "goals_against"}


def add_team_state_features(team_match_long: pd.DataFrame, rolling_window: int = 5) -> pd.DataFrame:
    """Add leakage-safe rolling and opponent-adjusted team-state features."""
    missing = REQUIRED_COLUMNS - set(team_match_long.columns)
    if missing:
        raise ValueError(f"Missing columns for team-state features: {sorted(missing)}")
    if rolling_window <= 0:
        raise ValueError("rolling_window must be positive")

    out = team_match_long.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values(["team", "date", "match_id"]).reset_index(drop=True)

    scored_for = pd.to_numeric(out["goals_for"], errors="coerce")
    scored_against = pd.to_numeric(out["goals_against"], errors="coerce")
    global_for = float(scored_for.mean()) if scored_for.notna().any() else 0.0
    global_against = float(scored_against.mean()) if scored_against.notna().any() else 0.0

    out["rolling_goals_for"] = out.groupby("team")["goals_for"].transform(
        lambda s: pd.to_numeric(s, errors="coerce").shift(1).rolling(rolling_window, min_periods=1).mean()
    )
    out["rolling_goals_against"] = out.groupby("team")["goals_against"].transform(
        lambda s: pd.to_numeric(s, errors="coerce").shift(1).rolling(rolling_window, min_periods=1).mean()
    )
    out["rolling_goals_for"] = out["rolling_goals_for"].fillna(global_for)
    out["rolling_goals_against"] = out["rolling_goals_against"].fillna(global_against)

    opponent_state = out[["match_id", "team", "rolling_goals_for", "rolling_goals_against"]].rename(
        columns={
            "team": "opponent",
            "rolling_goals_for": "opponent_rolling_goals_for",
            "rolling_goals_against": "opponent_rolling_goals_against",
        }
    )
    out = out.merge(opponent_state, on=["match_id", "opponent"], how="left")
    out["opponent_rolling_goals_for"] = out["opponent_rolling_goals_for"].fillna(global_for)
    out["opponent_rolling_goals_against"] = out["opponent_rolling_goals_against"].fillna(global_against)
    out["opp_adjusted_attack"] = out["rolling_goals_for"] - out["opponent_rolling_goals_against"]
    out["opp_adjusted_defense"] = out["opponent_rolling_goals_for"] - out["rolling_goals_against"]
    result = out.sort_values(["date", "match_id", "team"]).reset_index(drop=True)
    result.attrs["rolling_window"] = rolling_window
    return result


def latest_team_state(team_state_features: pd.DataFrame, as_of_date: str | pd.Timestamp) -> pd.DataFrame:
    """Return the latest post-match feature state per team at or before an as-of date."""
    required = {"date", "team"}
    missing = required - set(team_state_features.columns)
    if missing:
        raise ValueError(f"Missing columns for latest team state: {sorted(missing)}")

    cutoff = pd.to_datetime(as_of_date)
    eligible = team_state_features.copy()
    eligible["date"] = pd.to_datetime(eligible["date"])
    eligible = eligible[eligible["date"] <= cutoff].sort_values(["team", "date", "match_id"])
    if eligible.empty:
        return pd.DataFrame(columns=["as_of_date", *team_state_features.columns])

    if {"goals_for", "goals_against", "rolling_goals_for", "rolling_goals_against"}.issubset(eligible.columns):
        rolling_window = _infer_rolling_window(eligible)
        eligible["rolling_goals_for"] = eligible.groupby("team")["goals_for"].transform(
            lambda s: pd.to_numeric(s, errors="coerce").rolling(rolling_window, min_periods=1).mean()
        )
        eligible["rolling_goals_against"] = eligible.groupby("team")["goals_against"].transform(
            lambda s: pd.to_numeric(s, errors="coerce").rolling(rolling_window, min_periods=1).mean()
        )
        if {"opponent_rolling_goals_for", "opponent_rolling_goals_against", "opponent"}.issubset(eligible.columns):
            current_state = eligible[["match_id", "team", "rolling_goals_for", "rolling_goals_against"]].rename(
                columns={
                    "team": "opponent",
                    "rolling_goals_for": "opponent_rolling_goals_for",
                    "rolling_goals_against": "opponent_rolling_goals_against",
                }
            )
            eligible = eligible.drop(columns=["opponent_rolling_goals_for", "opponent_rolling_goals_against"]).merge(
                current_state,
                on=["match_id", "opponent"],
                how="left",
            )
        if {"opp_adjusted_attack", "opponent_rolling_goals_against"}.issubset(eligible.columns):
            eligible["opp_adjusted_attack"] = eligible["rolling_goals_for"] - eligible["opponent_rolling_goals_against"]
        if {"opp_adjusted_defense", "opponent_rolling_goals_for"}.issubset(eligible.columns):
            eligible["opp_adjusted_defense"] = eligible["opponent_rolling_goals_for"] - eligible["rolling_goals_against"]

    latest = eligible.groupby("team", as_index=False).tail(1).reset_index(drop=True)
    latest.insert(0, "as_of_date", cutoff.date())
    return latest


def _infer_rolling_window(team_state_features: pd.DataFrame) -> int:
    """Infer a safe rolling window from the existing feature frame."""
    window = team_state_features.attrs.get("rolling_window")
    if window is not None:
        return int(window)
    if team_state_features.empty:
        return 1
    return int(team_state_features.groupby("team").size().max())
