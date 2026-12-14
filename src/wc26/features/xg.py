"""Transparent shot xG and team event-feature helpers."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from wc26.ingestion.events import EVENT_REQUIRED_COLUMNS
from wc26.utils.parsing import parse_bool


SHOT_OUTPUT_COLUMNS = [
    "match_id",
    "date",
    "team",
    "opponent",
    "player",
    "event_type",
    "period",
    "timestamp_seconds",
    "x",
    "y",
    "outcome",
    "body_part",
    "shot_type",
    "play_pattern",
    "source",
    "provider_event_id",
    "xg",
    "distance_to_goal",
    "shot_angle",
    "is_goal",
]
ROLLING_EVENT_FIELDS = [
    "xg_for_per90",
    "xg_against_per90",
    "shots_for_per90",
    "shots_against_per90",
    "goals_for_per90",
    "goals_against_per90",
    "xg_diff_per90",
    "avg_seconds_to_shot",
    "avg_seconds_to_goal",
    "directness_score",
    "event_source_coverage_score",
]
TEAM_EVENT_FEATURE_COLUMNS = ["date", "team", "event_matches", *ROLLING_EVENT_FIELDS]


def add_prior_event_edges(frame: pd.DataFrame) -> pd.DataFrame:
    """Derive signed covariates from paired rolling snapshots on the supplied frame."""
    for name, field, direction in (
        ("xg_diff_a_minus_b", "xg_diff_per90", 1),
        ("shot_volume_diff_a_minus_b", "shots_for_per90", 1),
        ("tempo_diff_a_minus_b", "avg_seconds_to_shot", -1),
        ("event_coverage_diff_a_minus_b", "event_source_coverage_score", 1),
    ):
        a, b = f"team_a_{field}", f"team_b_{field}"
        if a in frame and b in frame:
            frame[name] = direction * (frame[a] - frame[b])
    return frame


def distance_to_goal(x: object, y: object, *, goal_x: float = 120.0, goal_y: float = 40.0) -> float:
    """Return Euclidean distance from shot location to goal center."""
    return float(math.hypot(float(goal_x) - float(x), float(goal_y) - float(y)))


def shot_angle(x: object, y: object, *, goal_x: float = 120.0, goal_y_low: float = 36.0, goal_y_high: float = 44.0) -> float:
    """Return open angle to goal mouth in radians."""
    x_val = float(x)
    y_val = float(y)
    dx = max(float(goal_x) - x_val, 1e-6)
    angle_low = math.atan2(float(goal_y_low) - y_val, dx)
    angle_high = math.atan2(float(goal_y_high) - y_val, dx)
    return float(abs(angle_high - angle_low))


def _is_penalty(row: pd.Series) -> bool:
    text = " ".join(str(row.get(col, "")).lower() for col in ("shot_type", "play_pattern", "event_type"))
    return "penalty" in text


def _is_direct_free_kick(row: pd.Series) -> bool:
    text = " ".join(str(row.get(col, "")).lower() for col in ("shot_type", "play_pattern", "event_type"))
    return "free kick" in text or "free-kick" in text


def estimate_shot_xg(row: pd.Series) -> float:
    """Estimate shot xG with a documented logistic formula.

    Coefficients are deliberately simple: close distance and wide angle raise xG,
    headers and direct free kicks lower it, and penalties are fixed at 0.76.
    """
    if _is_penalty(row):
        return 0.76
    distance = distance_to_goal(row["x"], row["y"])
    angle = shot_angle(row["x"], row["y"])
    body_part = str(row.get("body_part", "")).lower()
    header = 1.0 if "head" in body_part else 0.0
    direct_free_kick = 1.0 if _is_direct_free_kick(row) else 0.0
    logit = -1.35 - 0.095 * distance + 1.15 * angle - 0.45 * header - 0.35 * direct_free_kick
    return float(np.clip(1.0 / (1.0 + math.exp(-logit)), 0.001, 0.95))


def _bool_series(values: pd.Series) -> pd.Series:
    return values.map(parse_bool).astype(bool)


def build_shots_with_xg(events: pd.DataFrame) -> pd.DataFrame:
    """Filter shot events and add transparent xG features."""
    missing = set(EVENT_REQUIRED_COLUMNS) - set(events.columns)
    if missing:
        raise ValueError(f"Missing event columns for xG build: {sorted(missing)}")

    working = events.copy()
    working["date"] = pd.to_datetime(working["date"], errors="raise").dt.date
    working["is_shot"] = _bool_series(working["is_shot"])
    working["is_goal"] = _bool_series(working["is_goal"])
    shots = working[working["is_shot"]].copy()
    if shots.empty:
        return pd.DataFrame(columns=SHOT_OUTPUT_COLUMNS)
    for col in ("shot_type", "play_pattern", "provider_event_id"):
        if col not in shots.columns:
            shots[col] = pd.NA
    shots["distance_to_goal"] = shots.apply(lambda row: distance_to_goal(row["x"], row["y"]), axis=1)
    shots["shot_angle"] = shots.apply(lambda row: shot_angle(row["x"], row["y"]), axis=1)
    shots["xg"] = shots.apply(estimate_shot_xg, axis=1)
    for col in SHOT_OUTPUT_COLUMNS:
        if col not in shots.columns:
            shots[col] = pd.NA
    return shots[SHOT_OUTPUT_COLUMNS].sort_values(["date", "match_id", "team", "timestamp_seconds"]).reset_index(drop=True)


def _match_team_base(events: pd.DataFrame) -> pd.DataFrame:
    base = events.copy()
    base["date"] = pd.to_datetime(base["date"], errors="raise").dt.date
    base["directness_component"] = (
        pd.to_numeric(base["end_x"], errors="coerce") - pd.to_numeric(base["x"], errors="coerce")
    ).clip(lower=0) / 120.0
    return (
        base.groupby(["match_id", "date", "team", "opponent"], as_index=False)
        .agg(directness_score=("directness_component", "mean"), event_count=("event_type", "size"))
        .reset_index(drop=True)
    )


def _match_team_shots(shots: pd.DataFrame) -> pd.DataFrame:
    if shots.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "team",
                "xg_for",
                "shots_for",
                "goals_for",
                "avg_seconds_to_shot",
                "avg_seconds_to_goal",
            ]
        )
    goals = shots.copy()
    goals["goal_seconds"] = np.where(goals["is_goal"].astype(bool), goals["timestamp_seconds"], np.nan)
    return (
        goals.groupby(["match_id", "team"], as_index=False)
        .agg(
            xg_for=("xg", "sum"),
            shots_for=("xg", "size"),
            goals_for=("is_goal", "sum"),
            avg_seconds_to_shot=("timestamp_seconds", "mean"),
            avg_seconds_to_goal=("goal_seconds", "mean"),
        )
        .reset_index(drop=True)
    )


def _with_against(match_team: pd.DataFrame, shots_for: pd.DataFrame) -> pd.DataFrame:
    out = match_team.merge(shots_for, on=["match_id", "team"], how="left")
    against = shots_for.rename(
        columns={
            "team": "opponent",
            "xg_for": "xg_against",
            "shots_for": "shots_against",
            "goals_for": "goals_against",
        }
    )[["match_id", "opponent", "xg_against", "shots_against", "goals_against"]]
    out = out.merge(against, on=["match_id", "opponent"], how="left")
    fill_cols = ["xg_for", "shots_for", "goals_for", "xg_against", "shots_against", "goals_against"]
    out[fill_cols] = out[fill_cols].fillna(0.0)
    return out


def build_team_event_features(
    events: pd.DataFrame,
    shots_with_xg: pd.DataFrame | None = None,
    *,
    window_matches: int = 5,
    end_date: str | None = None,
) -> pd.DataFrame:
    """Build leakage-safe rolling team event features from prior event matches."""
    if window_matches <= 0:
        raise ValueError("window_matches must be positive")
    missing = set(EVENT_REQUIRED_COLUMNS) - set(events.columns)
    if missing:
        raise ValueError(f"Missing event columns for team event features: {sorted(missing)}")
    working = events.copy()
    working["date"] = pd.to_datetime(working["date"], errors="raise")
    if end_date:
        cutoff = pd.to_datetime(end_date, errors="raise")
        working = working[working["date"] <= cutoff].copy()
    if working.empty:
        return pd.DataFrame(columns=TEAM_EVENT_FEATURE_COLUMNS)

    shots = build_shots_with_xg(working) if shots_with_xg is None else shots_with_xg.copy()
    if not shots.empty and end_date:
        shots["date"] = pd.to_datetime(shots["date"], errors="raise")
        shots = shots[shots["date"] <= pd.to_datetime(end_date, errors="raise")].copy()

    match_team = _with_against(_match_team_base(working), _match_team_shots(shots))
    match_team = match_team.sort_values(["team", "date", "match_id"]).reset_index(drop=True)
    rows: list[dict[str, object]] = []
    stat_cols = [
        "xg_for",
        "xg_against",
        "shots_for",
        "shots_against",
        "goals_for",
        "goals_against",
        "avg_seconds_to_shot",
        "avg_seconds_to_goal",
        "directness_score",
    ]
    for team, group in match_team.groupby("team", sort=False):
        group = group.sort_values(["date", "match_id"]).reset_index(drop=True)
        # A second fixture on the same calendar day has the same prior history.
        for idx, row in group.drop_duplicates("date", keep="first").iterrows():
            prior = group.iloc[max(0, idx - window_matches) : idx]
            event_matches = int(len(prior))
            values = {col: 0.0 for col in stat_cols}
            if event_matches:
                totals = prior[["xg_for", "xg_against", "shots_for", "shots_against", "goals_for", "goals_against"]].sum()
                values.update(
                    {
                        "xg_for": float(totals["xg_for"] / event_matches),
                        "xg_against": float(totals["xg_against"] / event_matches),
                        "shots_for": float(totals["shots_for"] / event_matches),
                        "shots_against": float(totals["shots_against"] / event_matches),
                        "goals_for": float(totals["goals_for"] / event_matches),
                        "goals_against": float(totals["goals_against"] / event_matches),
                        "avg_seconds_to_shot": float(prior["avg_seconds_to_shot"].dropna().mean())
                        if prior["avg_seconds_to_shot"].notna().any()
                        else 0.0,
                        "avg_seconds_to_goal": float(prior["avg_seconds_to_goal"].dropna().mean())
                        if prior["avg_seconds_to_goal"].notna().any()
                        else 0.0,
                        "directness_score": float(prior["directness_score"].dropna().mean())
                        if prior["directness_score"].notna().any()
                        else 0.0,
                    }
                )
            rows.append(
                {
                    "date": row["date"],
                    "team": team,
                    "event_matches": event_matches,
                    "xg_for_per90": values["xg_for"],
                    "xg_against_per90": values["xg_against"],
                    "shots_for_per90": values["shots_for"],
                    "shots_against_per90": values["shots_against"],
                    "goals_for_per90": values["goals_for"],
                    "goals_against_per90": values["goals_against"],
                    "xg_diff_per90": values["xg_for"] - values["xg_against"],
                    "avg_seconds_to_shot": values["avg_seconds_to_shot"],
                    "avg_seconds_to_goal": values["avg_seconds_to_goal"],
                    "directness_score": values["directness_score"],
                    "event_source_coverage_score": min(event_matches / window_matches, 1.0),
                }
            )

    return pd.DataFrame(rows, columns=TEAM_EVENT_FEATURE_COLUMNS).sort_values(["date", "team"]).reset_index(drop=True)
