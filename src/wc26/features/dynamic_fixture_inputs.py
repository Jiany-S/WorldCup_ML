"""Hydrate fixtures with dynamic team-state features."""

from __future__ import annotations

import pandas as pd


DYNAMIC_SIDE_FEATURES = [
    "attack_score",
    "defense_score",
    "chance_creation_score",
    "chance_prevention_score",
    "form_score",
    "rating_score",
    "overall_strength_score",
    "uncertainty_score",
    "event_source_coverage_score",
]

DYNAMIC_EDGE_COLUMNS = {
    "dynamic_attack_edge": ("attack_score", "attack_score"),
    "dynamic_defense_edge": ("defense_score", "defense_score"),
    "chance_creation_edge": ("chance_creation_score", "chance_creation_score"),
    "chance_prevention_edge": ("chance_prevention_score", "chance_prevention_score"),
    "form_edge": ("form_score", "form_score"),
    "rating_edge": ("rating_score", "rating_score"),
    "overall_strength_edge": ("overall_strength_score", "overall_strength_score"),
    "uncertainty_edge": ("uncertainty_score", "uncertainty_score"),
    "event_coverage_edge": ("event_source_coverage_score", "event_source_coverage_score"),
}


def build_dynamic_fixture_input(fixtures: pd.DataFrame, team_state: pd.DataFrame) -> pd.DataFrame:
    """Attach side-specific dynamic team-state columns and edge features."""
    required = {"team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns for dynamic hydration: {sorted(missing)}")
    if "team" not in team_state.columns:
        raise ValueError("team_state must include `team`")
    out = fixtures.copy()
    state = team_state[["team", *[col for col in DYNAMIC_SIDE_FEATURES if col in team_state.columns]]].copy()
    out = _join_state(out, state, team_col="team_a", prefix="team_a")
    out = _join_state(out, state, team_col="team_b", prefix="team_b")
    out = add_dynamic_edge_columns(out)
    return out


def add_dynamic_edge_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Add dynamic edge columns to an already side-hydrated frame."""
    out = frame.copy()
    for edge, (feature_a, feature_b) in DYNAMIC_EDGE_COLUMNS.items():
        col_a = f"team_a_{feature_a}"
        col_b = f"team_b_{feature_b}"
        if col_a in out.columns and col_b in out.columns:
            out[edge] = pd.to_numeric(out[col_a], errors="coerce") - pd.to_numeric(out[col_b], errors="coerce")
    return out


def hydrate_dynamic_context(
    team_a: str,
    team_b: str,
    team_state_lookup: dict[str, dict[str, float]],
    context: pd.Series | dict[str, object] | None = None,
) -> dict[str, object]:
    """Hydrate a generated team-vs-team context from a team-state lookup."""
    data = dict(context) if context is not None and not isinstance(context, pd.Series) else (
        context.to_dict() if isinstance(context, pd.Series) else {}
    )
    for side, team in (("team_a", team_a), ("team_b", team_b)):
        features = team_state_lookup.get(str(team), {})
        for feature in DYNAMIC_SIDE_FEATURES:
            col = f"{side}_{feature}"
            if col not in data or pd.isna(data[col]):
                data[col] = float(features.get(feature, 0.5 if feature != "uncertainty_score" else 1.0))
    for edge, (feature_a, feature_b) in DYNAMIC_EDGE_COLUMNS.items():
        col_a = f"team_a_{feature_a}"
        col_b = f"team_b_{feature_b}"
        if col_a in data and col_b in data:
            data[edge] = _numeric(data[col_a]) - _numeric(data[col_b])
    return data


def _numeric(value: object, default: float = 0.0) -> float:
    if value is None or pd.isna(value):
        return default
    return float(value)


def _join_state(fixtures: pd.DataFrame, state: pd.DataFrame, *, team_col: str, prefix: str) -> pd.DataFrame:
    renamed = state.rename(columns={"team": team_col, **{col: f"{prefix}_{col}" for col in state.columns if col != "team"}})
    return fixtures.merge(renamed, on=team_col, how="left")
