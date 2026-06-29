"""Dynamic team-state features for deterministic World Cup modeling."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


DYNAMIC_TEAM_STATE_COLUMNS = [
    "team",
    "as_of_date",
    "matches_available",
    "rating",
    "rating_rank",
    "rating_score",
    "recent_points_per_match",
    "recent_goal_diff_per_match",
    "recent_goals_for_per_match",
    "recent_goals_against_per_match",
    "recent_xg_for_per90",
    "recent_xg_against_per90",
    "recent_xg_diff_per90",
    "recent_shots_for_per90",
    "recent_shots_against_per90",
    "event_source_coverage_score",
    "attack_score",
    "defense_score",
    "chance_creation_score",
    "chance_prevention_score",
    "finishing_score",
    "tempo_score",
    "form_score",
    "overall_strength_score",
    "uncertainty_score",
    "state_source",
]


def build_dynamic_team_state(
    matches: pd.DataFrame,
    ratings: pd.DataFrame | None = None,
    team_event_features: pd.DataFrame | None = None,
    *,
    as_of_date: str | pd.Timestamp,
    rolling_windows: tuple[int, ...] = (3, 5, 10),
    rating_weight: float = 0.35,
    results_weight: float = 0.30,
    xg_weight: float = 0.25,
    coverage_weight: float = 0.10,
) -> pd.DataFrame:
    """Build leakage-safe dynamic team states as of a cutoff date."""
    cutoff = pd.to_datetime(as_of_date)
    if not rolling_windows:
        raise ValueError("rolling_windows must not be empty")
    window = max(int(value) for value in rolling_windows)
    long = _match_long_before(matches, cutoff)
    teams = _all_teams(long, ratings, team_event_features)
    if not teams:
        return pd.DataFrame(columns=DYNAMIC_TEAM_STATE_COLUMNS)

    global_defaults = _global_defaults(long)
    rating_table = _latest_ratings(ratings, cutoff)
    event_table = _latest_event_features(team_event_features, cutoff)
    rows: list[dict[str, object]] = []
    for team in teams:
        team_matches = long[long["team"].eq(team)].sort_values("date").tail(window)
        match_count = int(len(team_matches))
        recent = _recent_result_features(team_matches, global_defaults)
        event = event_table.get(team, {})
        rating = rating_table.get(team, {})
        row = {
            "team": team,
            "as_of_date": cutoff.date(),
            "matches_available": match_count,
            "rating": rating.get("rating", np.nan),
            "rating_rank": rating.get("rating_rank", np.nan),
            **recent,
            "recent_xg_for_per90": float(event.get("xg_for_per90", recent["recent_goals_for_per_match"])),
            "recent_xg_against_per90": float(event.get("xg_against_per90", recent["recent_goals_against_per_match"])),
            "recent_shots_for_per90": float(event.get("shots_for_per90", recent["recent_goals_for_per_match"] * 8.0)),
            "recent_shots_against_per90": float(
                event.get("shots_against_per90", recent["recent_goals_against_per_match"] * 8.0)
            ),
            "event_source_coverage_score": float(event.get("event_source_coverage_score", 0.0)),
        }
        row["recent_xg_diff_per90"] = float(row["recent_xg_for_per90"]) - float(row["recent_xg_against_per90"])
        rows.append(row)

    out = pd.DataFrame(rows)
    out["rating_score"] = _score_rating(out)
    out["attack_score"] = _blend_scores(
        [
            _percentile(out["recent_goals_for_per_match"]),
            _percentile(out["recent_xg_for_per90"]),
            _percentile(out["recent_shots_for_per90"]),
            out["rating_score"],
        ],
        [0.35, 0.30, 0.15, 0.20],
    )
    out["defense_score"] = _blend_scores(
        [
            _inverse_percentile(out["recent_goals_against_per_match"]),
            _inverse_percentile(out["recent_xg_against_per90"]),
            _inverse_percentile(out["recent_shots_against_per90"]),
            out["rating_score"],
        ],
        [0.35, 0.30, 0.15, 0.20],
    )
    out["chance_creation_score"] = _blend_scores(
        [_percentile(out["recent_xg_for_per90"]), _percentile(out["recent_shots_for_per90"])],
        [0.65, 0.35],
    )
    out["chance_prevention_score"] = _blend_scores(
        [_inverse_percentile(out["recent_xg_against_per90"]), _inverse_percentile(out["recent_shots_against_per90"])],
        [0.65, 0.35],
    )
    out["finishing_score"] = _percentile(out["recent_goals_for_per_match"] - out["recent_xg_for_per90"])
    out["tempo_score"] = _percentile(out["recent_shots_for_per90"] + out["recent_shots_against_per90"])
    out["form_score"] = _blend_scores(
        [_percentile(out["recent_points_per_match"]), _percentile(out["recent_goal_diff_per_match"])],
        [0.60, 0.40],
    )
    coverage = out["event_source_coverage_score"].clip(0.0, 1.0)
    dynamic_component = _blend_scores(
        [out["attack_score"], out["defense_score"], out["form_score"]],
        [0.35, 0.35, 0.30],
    )
    xg_component = _blend_scores(
        [out["chance_creation_score"], out["chance_prevention_score"]],
        [0.50, 0.50],
    )
    total_weight = rating_weight + results_weight + xg_weight * coverage + coverage_weight
    out["overall_strength_score"] = (
        rating_weight * out["rating_score"]
        + results_weight * dynamic_component
        + xg_weight * coverage * xg_component
        + coverage_weight * coverage
    ) / total_weight.replace(0, np.nan).fillna(1.0)
    match_coverage = (out["matches_available"] / float(window)).clip(0.0, 1.0)
    out["uncertainty_score"] = (1.0 - (0.70 * match_coverage + 0.30 * coverage)).clip(0.0, 1.0)
    out["state_source"] = np.where(coverage.gt(0), "ratings+results+xg", "ratings+results")
    out.loc[out["rating"].isna(), "state_source"] = out.loc[out["rating"].isna(), "state_source"].str.replace(
        "ratings+", "", regex=False
    )
    return out[DYNAMIC_TEAM_STATE_COLUMNS].sort_values("team").reset_index(drop=True)


def _match_long_before(matches: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    required = {"date", "team_a", "team_b", "goals_a", "goals_b"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing match columns for dynamic team state: {sorted(missing)}")
    clean = matches.dropna(subset=["goals_a", "goals_b"]).copy()
    clean["date"] = pd.to_datetime(clean["date"], errors="coerce")
    clean = clean[clean["date"].le(cutoff)].copy()
    rows = []
    for row in clean.itertuples(index=False):
        for team, opponent, goals_for, goals_against in (
            (row.team_a, row.team_b, row.goals_a, row.goals_b),
            (row.team_b, row.team_a, row.goals_b, row.goals_a),
        ):
            gf = float(goals_for)
            ga = float(goals_against)
            rows.append(
                {
                    "date": row.date,
                    "team": str(team),
                    "opponent": str(opponent),
                    "goals_for": gf,
                    "goals_against": ga,
                    "points": 3.0 if gf > ga else 1.0 if gf == ga else 0.0,
                    "goal_diff": gf - ga,
                }
            )
    return pd.DataFrame(rows)


def _all_teams(
    long: pd.DataFrame,
    ratings: pd.DataFrame | None,
    team_event_features: pd.DataFrame | None,
) -> list[str]:
    teams: set[str] = set(long["team"].astype(str)) if not long.empty else set()
    for frame in (ratings, team_event_features):
        if frame is not None and "team" in frame.columns:
            teams.update(frame["team"].dropna().astype(str))
    return sorted(teams)


def _global_defaults(long: pd.DataFrame) -> dict[str, float]:
    if long.empty:
        return {
            "goals_for": 1.2,
            "goals_against": 1.2,
            "points": 1.0,
            "goal_diff": 0.0,
        }
    return {
        "goals_for": float(long["goals_for"].mean()),
        "goals_against": float(long["goals_against"].mean()),
        "points": float(long["points"].mean()),
        "goal_diff": float(long["goal_diff"].mean()),
    }


def _recent_result_features(team_matches: pd.DataFrame, defaults: dict[str, float]) -> dict[str, float]:
    if team_matches.empty:
        return {
            "recent_points_per_match": defaults["points"],
            "recent_goal_diff_per_match": defaults["goal_diff"],
            "recent_goals_for_per_match": defaults["goals_for"],
            "recent_goals_against_per_match": defaults["goals_against"],
        }
    return {
        "recent_points_per_match": float(team_matches["points"].mean()),
        "recent_goal_diff_per_match": float(team_matches["goal_diff"].mean()),
        "recent_goals_for_per_match": float(team_matches["goals_for"].mean()),
        "recent_goals_against_per_match": float(team_matches["goals_against"].mean()),
    }


def _latest_ratings(ratings: pd.DataFrame | None, cutoff: pd.Timestamp) -> dict[str, dict[str, float]]:
    if ratings is None or ratings.empty or "team" not in ratings.columns:
        return {}
    working = ratings.copy()
    if "date" in working.columns:
        working["date"] = pd.to_datetime(working["date"], errors="coerce")
        working = working[working["date"].le(cutoff)].copy()
        working = working.sort_values(["team", "date"])
    rating_col = _first_existing(working, ["rating", "team_rating", "elo", "rating_a", "team_a_rating"])
    rank_col = _first_existing(working, ["rating_rank", "team_rating_rank", "rank", "rating_rank_a", "team_a_rating_rank"])
    out: dict[str, dict[str, float]] = {}
    for team, group in working.groupby("team"):
        row = group.tail(1).iloc[0]
        out[str(team)] = {
            "rating": float(row[rating_col]) if rating_col and not pd.isna(row[rating_col]) else np.nan,
            "rating_rank": float(row[rank_col]) if rank_col and not pd.isna(row[rank_col]) else np.nan,
        }
    return out


def _latest_event_features(team_event_features: pd.DataFrame | None, cutoff: pd.Timestamp) -> dict[str, dict[str, float]]:
    if team_event_features is None or team_event_features.empty or "team" not in team_event_features.columns:
        return {}
    working = team_event_features.copy()
    if "date" in working.columns:
        working["date"] = pd.to_datetime(working["date"], errors="coerce")
        working = working[working["date"].le(cutoff)].sort_values(["team", "date"])
    out: dict[str, dict[str, float]] = {}
    for team, group in working.groupby("team"):
        row = group.tail(1).iloc[0]
        out[str(team)] = {
            col: float(row[col])
            for col in [
                "xg_for_per90",
                "xg_against_per90",
                "shots_for_per90",
                "shots_against_per90",
                "event_source_coverage_score",
            ]
            if col in row.index and not pd.isna(row[col])
        }
    return out


def _first_existing(frame: pd.DataFrame, names: Iterable[str]) -> str | None:
    for name in names:
        if name in frame.columns:
            return name
    return None


def _score_rating(frame: pd.DataFrame) -> pd.Series:
    if frame["rating"].notna().any():
        return _percentile(frame["rating"])
    if frame["rating_rank"].notna().any():
        return _inverse_percentile(frame["rating_rank"])
    return pd.Series([0.5] * len(frame), index=frame.index)


def _percentile(values: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    if not numeric.notna().any():
        return pd.Series([0.5] * len(values), index=values.index)
    filled = numeric.fillna(float(numeric.median()))
    if filled.nunique() <= 1:
        return pd.Series([0.5] * len(values), index=values.index)
    return filled.rank(method="average", pct=True).clip(0.0, 1.0)


def _inverse_percentile(values: pd.Series) -> pd.Series:
    return 1.0 - _percentile(values) + (1.0 / max(len(values), 1))


def _blend_scores(series: list[pd.Series], weights: list[float]) -> pd.Series:
    if len(series) != len(weights):
        raise ValueError("series and weights lengths differ")
    total = float(sum(weights)) or 1.0
    out = sum(s.astype(float) * w for s, w in zip(series, weights)) / total
    return out.clip(0.0, 1.0)
