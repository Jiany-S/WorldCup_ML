"""Team-level feature snapshots for dynamically generated fixtures."""

from __future__ import annotations

from typing import Any

import pandas as pd


TEAM_FEATURE_ALIASES: dict[str, tuple[str, ...]] = {
    "rating": ("team_{side}_rating", "rating_{side}", "{side}_rating"),
    "rating_rank": ("team_{side}_rating_rank", "rating_rank_{side}", "{side}_rating_rank"),
    "elo_rating": ("team_{side}_elo_rating", "elo_rating_{side}", "{side}_elo_rating"),
    "fifa_rank": ("team_{side}_fifa_rank", "fifa_rank_{side}", "{side}_fifa_rank"),
    "fifa_points": ("team_{side}_fifa_points", "fifa_points_{side}", "{side}_fifa_points"),
    "rolling_goals_for": ("rolling_goals_for_{side}", "team_{side}_rolling_goals_for"),
    "rolling_goals_against": ("rolling_goals_against_{side}", "team_{side}_rolling_goals_against"),
    "rolling_goal_diff": ("rolling_goal_diff_{side}", "team_{side}_rolling_goal_diff"),
    "xg_for": ("team_{side}_xg_for", "xg_for_{side}", "recent_xg_for_{side}"),
    "xg_against": ("team_{side}_xg_against", "xg_against_{side}", "recent_xg_against_{side}"),
    "shots_for": ("team_{side}_shots_for", "shots_for_{side}"),
    "tempo": ("team_{side}_tempo", "tempo_{side}"),
    "event_coverage": ("team_{side}_event_coverage", "event_coverage_{side}"),
    "data_coverage_score": ("team_{side}_data_coverage_score", "data_coverage_score_{side}"),
    "squad_quality": ("team_{side}_squad_quality", "squad_quality_{side}", "team_{side}_squad_quality_score"),
}


def latest_team_snapshots(*frames: pd.DataFrame) -> pd.DataFrame:
    """Return latest available team-level features from fixture-like frames."""
    rows: list[dict[str, Any]] = []
    for priority, frame in enumerate(frames):
        if frame is None or frame.empty:
            continue
        dates = pd.to_datetime(frame["date"], errors="coerce") if "date" in frame.columns else pd.Series(pd.NaT, index=frame.index)
        for idx, values in enumerate(frame.to_dict("records")):
            for side in ("a", "b"):
                team = values.get(f"team_{side}")
                if pd.isna(team) or str(team).strip() == "":
                    continue
                record: dict[str, Any] = {"team": str(team), "_priority": priority, "_date": dates.iloc[idx]}
                for feature, aliases in TEAM_FEATURE_ALIASES.items():
                    value = _value_from_aliases(values, aliases, side)
                    if value is not None:
                        record[feature] = value
                rows.append(record)
    if not rows:
        return pd.DataFrame(columns=["team"])
    long = pd.DataFrame(rows).sort_values(["team", "_priority", "_date"], ascending=[True, True, False], na_position="last")
    output_rows: list[dict[str, Any]] = []
    for team, frame in long.groupby("team", sort=True):
        out: dict[str, Any] = {"team": team}
        for feature in TEAM_FEATURE_ALIASES:
            values = pd.to_numeric(frame.get(feature), errors="coerce") if feature in frame.columns else pd.Series(dtype=float)
            valid = values.dropna()
            if not valid.empty:
                out[feature] = float(valid.iloc[0])
        output_rows.append(out)
    return pd.DataFrame(output_rows)


def context_for_team_pair(team_a: str, team_b: str, snapshots: pd.DataFrame) -> dict[str, Any]:
    """Build pairwise model context for an ordered team pair."""
    feature_map = snapshots.set_index("team").to_dict("index") if snapshots is not None and not snapshots.empty else {}
    a = feature_map.get(str(team_a), {})
    b = feature_map.get(str(team_b), {})
    context: dict[str, Any] = {"team_a": team_a, "team_b": team_b, "neutral_site": True}
    _add_pair_feature(context, a, b, "rating", "team_a_rating", "team_b_rating", "rating_diff")
    _add_pair_feature(context, a, b, "rating_rank", "team_a_rating_rank", "team_b_rating_rank", "rating_rank_diff")
    _add_pair_feature(context, a, b, "elo_rating", "team_a_elo_rating", "team_b_elo_rating", "elo_rating_diff")
    _add_pair_feature(context, a, b, "fifa_rank", "team_a_fifa_rank", "team_b_fifa_rank", "fifa_rank_diff")
    _add_pair_feature(context, a, b, "fifa_points", "team_a_fifa_points", "team_b_fifa_points", "fifa_points_diff")
    _add_pair_feature(context, a, b, "rolling_goals_for", "rolling_goals_for_a", "rolling_goals_for_b", "rolling_goals_for_diff")
    _add_pair_feature(context, a, b, "rolling_goals_against", "rolling_goals_against_a", "rolling_goals_against_b", "rolling_goals_against_diff")
    _add_pair_feature(context, a, b, "rolling_goal_diff", "rolling_goal_diff_a", "rolling_goal_diff_b", "rolling_goal_diff")
    _add_pair_feature(context, a, b, "xg_for", "team_a_xg_for", "team_b_xg_for", "xg_for_diff")
    _add_pair_feature(context, a, b, "xg_against", "team_a_xg_against", "team_b_xg_against", "xg_against_diff")
    if "xg_for" in a and "xg_for" in b:
        context["xg_diff_a_minus_b"] = float(a.get("xg_for", 0.0)) - float(b.get("xg_for", 0.0))
    _add_pair_feature(context, a, b, "shots_for", "team_a_shots_for", "team_b_shots_for", "shot_volume_diff")
    _add_pair_feature(context, a, b, "tempo", "team_a_tempo", "team_b_tempo", "tempo_diff")
    _add_pair_feature(context, a, b, "event_coverage", "team_a_event_coverage", "team_b_event_coverage", "event_coverage_diff")
    _add_pair_feature(context, a, b, "data_coverage_score", "team_a_data_coverage_score", "team_b_data_coverage_score", "data_coverage_diff")
    _add_pair_feature(context, a, b, "squad_quality", "team_a_squad_quality", "team_b_squad_quality", "squad_quality_diff")
    return context


def _add_pair_feature(context: dict[str, Any], a: dict[str, Any], b: dict[str, Any], feature: str, left: str, right: str, diff: str) -> None:
    value_a = _as_float(a.get(feature))
    value_b = _as_float(b.get(feature))
    if value_a is None or value_b is None:
        return
    context[left] = value_a
    context[right] = value_b
    context[diff] = value_a - value_b


def _value_from_aliases(values: dict[str, Any], aliases: tuple[str, ...], side: str) -> float | None:
    for template in aliases:
        value = _as_float(values.get(template.format(side=side)))
        if value is not None:
            return value
    return None


def _as_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if pd.notna(out) else None
