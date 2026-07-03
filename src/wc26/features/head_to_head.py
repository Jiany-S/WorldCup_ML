"""Head-to-head contextual features for fixture prediction rows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from wc26.features.time_decay import effective_sample_size, exponential_decay_weight, weighted_mean

H2H_COLUMNS = [
    "fixture_id",
    "team_a",
    "team_b",
    "h2h_matches",
    "h2h_effective_matches",
    "h2h_weighted_goal_diff_a",
    "h2h_weighted_goals_for_a",
    "h2h_weighted_goals_against_a",
    "h2h_weighted_xg_diff_a",
    "h2h_latest_match_date",
    "h2h_oldest_match_date_used",
    "h2h_mean_age_days_weighted",
    "h2h_recency_confidence",
    "h2h_signal_used",
    "h2h_log_adjustment_raw",
]


@dataclass(frozen=True)
class HeadToHeadConfig:
    """Controls low-impact head-to-head feature construction."""

    as_of_date: str = "2026-06-10"
    half_life_days: float = 730.0
    max_age_days: float = 1095.0
    min_effective_matches: float = 2.0
    max_log_adjustment: float = 0.035


def build_head_to_head_features(
    team_match_features: str | Path,
    fixture_input: str | Path,
    *,
    config: HeadToHeadConfig | None = None,
) -> pd.DataFrame:
    """Build low-impact H2H features for each fixture."""
    cfg = config or HeadToHeadConfig()
    team_matches = pd.read_csv(team_match_features) if Path(team_match_features).exists() else pd.DataFrame()
    fixtures = pd.read_csv(fixture_input)
    if fixtures.empty:
        return pd.DataFrame(columns=H2H_COLUMNS)
    if team_matches.empty:
        return pd.DataFrame([_neutral_row(row) for row in fixtures.to_dict("records")], columns=H2H_COLUMNS)

    matches = team_matches.copy()
    matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
    cutoff = pd.to_datetime(cfg.as_of_date)
    matches = matches[matches["date"].notna() & (matches["date"] < cutoff)].copy()
    matches["team_id_key"] = matches["team_id"].map(_id_text)
    matches["opponent_id_key"] = matches["opponent_team_id"].map(_id_text)
    for col in ["goals_for", "goals_against", "xg_for", "xg_against"]:
        if col in matches.columns:
            matches[col] = pd.to_numeric(matches[col], errors="coerce")

    rows = []
    for fixture in fixtures.to_dict("records"):
        rows.append(_fixture_h2h_row(matches, fixture, cfg))
    return pd.DataFrame(rows, columns=H2H_COLUMNS)


def merge_h2h_features(fixtures: pd.DataFrame, h2h: pd.DataFrame) -> pd.DataFrame:
    """Merge H2H columns onto fixture rows by fixture ID."""
    if h2h.empty:
        return fixtures.copy()
    keep = [col for col in H2H_COLUMNS if col not in {"team_a", "team_b"}]
    return fixtures.merge(h2h[keep], on="fixture_id", how="left")


def _fixture_h2h_row(matches: pd.DataFrame, fixture: dict[str, Any], cfg: HeadToHeadConfig) -> dict[str, Any]:
    team_a_id = _id_text(fixture.get("sportmonks_team_a_id"))
    team_b_id = _id_text(fixture.get("sportmonks_team_b_id"))
    if not team_a_id or not team_b_id:
        return _neutral_row(fixture)
    prior = matches[matches["team_id_key"].eq(team_a_id) & matches["opponent_id_key"].eq(team_b_id)].copy()
    if prior.empty:
        return _neutral_row(fixture)
    cutoff = pd.to_datetime(cfg.as_of_date)
    prior["age_days"] = (cutoff - prior["date"]).dt.days
    prior = prior[prior["age_days"].ge(0)].copy()
    prior["h2h_weight"] = [
        0.0 if age > cfg.max_age_days else exponential_decay_weight(age, cfg.half_life_days)
        for age in prior["age_days"]
    ]
    used = prior[prior["h2h_weight"].gt(0)].copy()
    if used.empty:
        return _neutral_row(fixture)

    weights = used["h2h_weight"].tolist()
    effective = effective_sample_size(weights)
    goal_diff = used["goals_for"] - used["goals_against"]
    xg_diff = used["xg_for"] - used["xg_against"] if {"xg_for", "xg_against"}.issubset(used.columns) else pd.Series(np.nan, index=used.index)
    weighted_goal_diff = weighted_mean(goal_diff, weights)
    weighted_xg_diff = weighted_mean(xg_diff, weights)
    mean_age = weighted_mean(used["age_days"], weights)
    recency_confidence = float(np.exp(-mean_age / cfg.half_life_days)) if not pd.isna(mean_age) else 0.0
    signal_used = bool(effective >= cfg.min_effective_matches)
    raw = 0.0
    if signal_used and not pd.isna(weighted_goal_diff):
        raw += float(weighted_goal_diff) * 0.018
    if signal_used and not pd.isna(weighted_xg_diff):
        raw += float(weighted_xg_diff) * 0.012
    raw = float(np.clip(raw, -cfg.max_log_adjustment, cfg.max_log_adjustment))
    return {
        "fixture_id": fixture.get("fixture_id"),
        "team_a": fixture.get("team_a"),
        "team_b": fixture.get("team_b"),
        "h2h_matches": int(len(used)),
        "h2h_effective_matches": round(float(effective), 6),
        "h2h_weighted_goal_diff_a": _round_or_none(weighted_goal_diff),
        "h2h_weighted_goals_for_a": _round_or_none(weighted_mean(used["goals_for"], weights)),
        "h2h_weighted_goals_against_a": _round_or_none(weighted_mean(used["goals_against"], weights)),
        "h2h_weighted_xg_diff_a": _round_or_none(weighted_xg_diff),
        "h2h_latest_match_date": used["date"].max().date().isoformat(),
        "h2h_oldest_match_date_used": used["date"].min().date().isoformat(),
        "h2h_mean_age_days_weighted": _round_or_none(mean_age),
        "h2h_recency_confidence": round(recency_confidence, 6),
        "h2h_signal_used": signal_used,
        "h2h_log_adjustment_raw": round(raw, 6),
    }


def _neutral_row(fixture: dict[str, Any]) -> dict[str, Any]:
    return {
        "fixture_id": fixture.get("fixture_id"),
        "team_a": fixture.get("team_a"),
        "team_b": fixture.get("team_b"),
        "h2h_matches": 0,
        "h2h_effective_matches": 0.0,
        "h2h_weighted_goal_diff_a": 0.0,
        "h2h_weighted_goals_for_a": 0.0,
        "h2h_weighted_goals_against_a": 0.0,
        "h2h_weighted_xg_diff_a": 0.0,
        "h2h_latest_match_date": "",
        "h2h_oldest_match_date_used": "",
        "h2h_mean_age_days_weighted": np.nan,
        "h2h_recency_confidence": 0.0,
        "h2h_signal_used": False,
        "h2h_log_adjustment_raw": 0.0,
    }


def _id_text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def _round_or_none(value: float) -> float | None:
    if pd.isna(value):
        return None
    return round(float(value), 6)

