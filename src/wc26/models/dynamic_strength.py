"""Fast deterministic dynamic strength model."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.features.dynamic_fixture_inputs import build_dynamic_fixture_input, hydrate_dynamic_context
from wc26.features.dynamic_team_state import build_dynamic_team_state
from wc26.models.baseline import BaselinePoissonModel, _poisson_pmf
from wc26.utils.parsing import parse_bool


def _context_dict(context: pd.Series | dict[str, Any] | None) -> dict[str, Any]:
    if context is None:
        return {}
    if isinstance(context, pd.Series):
        return context.to_dict()
    return dict(context)


def _num(context: dict[str, Any], name: str, default: float = 0.0) -> float:
    value = context.get(name, default)
    if value is None or pd.isna(value):
        return default
    return float(value)


@dataclass
class DynamicStrengthModel:
    """Deterministic dynamic goal-rate model with optional xG/event context."""

    base_goal_rate: float | None = None
    home_advantage_log: float = math.log(1.05)
    attack_weight: float = 0.18
    defense_weight: float = 0.14
    chance_creation_weight: float = 0.10
    chance_prevention_weight: float = 0.10
    rating_weight: float = 0.10
    form_weight: float = 0.08
    xg_weight: float = 0.08
    uncertainty_shrinkage_weight: float = 0.10
    max_log_rate_adjustment: float = 0.45
    min_rate: float = 0.05
    max_rate: float = 4.50
    max_goals: int = 10
    low_event_coverage_shrinkage: float = 0.50
    use_xg_when_available: bool = True
    use_dynamic_state_when_available: bool = True
    model_name: str = "dynamic_strength_model"
    model_variant: str = "dynamic_v1"
    base_model: BaselinePoissonModel = field(default_factory=BaselinePoissonModel, init=False)
    team_state_: pd.DataFrame = field(default_factory=pd.DataFrame, init=False)
    team_state_lookup_: dict[str, dict[str, float]] = field(default_factory=dict, init=False)
    last_prediction_diagnostics_: dict[str, Any] = field(default_factory=dict, init=False)
    _fitted: bool = field(default=False, init=False)

    def fit(self, matches: pd.DataFrame) -> "DynamicStrengthModel":
        """Fit baseline rates and latest dynamic team states."""
        self.base_model.fit(matches)
        if self.base_goal_rate is None:
            self.base_goal_rate = self.base_model.global_goal_mean
        as_of = pd.to_datetime(matches["date"], errors="coerce").max() if "date" in matches.columns else pd.Timestamp.today()
        ratings = _ratings_from_match_features(matches)
        events = _events_from_match_features(matches)
        self.team_state_ = build_dynamic_team_state(matches, ratings=ratings, team_event_features=events, as_of_date=as_of)
        self.team_state_lookup_ = {
            str(row["team"]): {
                col: float(row[col])
                for col in self.team_state_.columns
                if col not in {"team", "as_of_date", "state_source"} and not pd.isna(row[col])
            }
            for row in self.team_state_.to_dict("records")
        }
        self._fitted = True
        return self

    def hydrate_context(
        self,
        team_a: str,
        team_b: str,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Hydrate missing dynamic side features for arbitrary fixtures."""
        hydrated = hydrate_dynamic_context(team_a, team_b, self.team_state_lookup_, context)
        hydrated["dynamic_context_source"] = "explicit" if _has_dynamic_context(context) else "hydrated"
        return hydrated

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals for an ordered fixture."""
        if not self._fitted:
            raise RuntimeError("DynamicStrengthModel must be fitted before prediction")
        lambda_a, lambda_b = self.base_model.predict_score_rates(team_a, team_b, neutral_site=True)
        ctx = self.hydrate_context(team_a, team_b, context) if self.use_dynamic_state_when_available else _context_dict(context)
        edge = self._log_edge(ctx)
        home = 0.0 if neutral_site else self.home_advantage_log
        log_a = float(np.clip(edge + home, -self.max_log_rate_adjustment, self.max_log_rate_adjustment))
        log_b = float(np.clip(-edge, -self.max_log_rate_adjustment, self.max_log_rate_adjustment))
        adjusted_a = float(np.clip(lambda_a * math.exp(log_a), self.min_rate, self.max_rate))
        adjusted_b = float(np.clip(lambda_b * math.exp(log_b), self.min_rate, self.max_rate))
        real_xg_used = self._real_xg_used(ctx)
        self.last_prediction_diagnostics_ = {
            "dynamic_log_adjustment_a": log_a,
            "dynamic_log_adjustment_b": log_b,
            "dynamic_context_source": ctx.get("dynamic_context_source", "none"),
            "xg_context_used": real_xg_used,
            "real_xg_context_used": real_xg_used,
            "pseudo_xg_fallback_used": self._pseudo_xg_fallback_used(ctx),
            "event_coverage_min": self._event_coverage_min(ctx),
            "uncertainty_adjustment": self._uncertainty_shrinkage(ctx),
        }
        return adjusted_a, adjusted_b

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized Poisson outcome probabilities."""
        lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        return self._outcome_probs_from_rates(lambda_a, lambda_b)

    def _outcome_probs_from_rates(self, lambda_a: float, lambda_b: float) -> dict[str, float]:
        """Return normalized Poisson outcome probabilities from precomputed rates."""
        goals = np.arange(0, self.max_goals + 1)
        p_a = _poisson_pmf(goals, lambda_a)
        p_b = _poisson_pmf(goals, lambda_b)
        score_matrix = np.outer(p_a, p_b)
        p_draw = float(np.trace(score_matrix))
        p_team_a_win = float(np.tril(score_matrix, k=-1).sum())
        p_team_b_win = float(np.triu(score_matrix, k=1).sum())
        total = p_team_a_win + p_draw + p_team_b_win
        if total <= 0:
            return {"team_a_win": 1 / 3, "draw": 1 / 3, "team_b_win": 1 / 3}
        return {"team_a_win": p_team_a_win / total, "draw": p_draw / total, "team_b_win": p_team_b_win / total}

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict fixture rows with dynamic diagnostics."""
        hydrated = build_dynamic_fixture_input(fixtures, self.team_state_) if self.use_dynamic_state_when_available else fixtures.copy()
        rows: list[dict[str, Any]] = []
        for row in hydrated.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", True))
            lambda_a, lambda_b = self.predict_score_rates(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
            diag = dict(self.last_prediction_diagnostics_)
            probs = self._outcome_probs_from_rates(lambda_a, lambda_b)
            rows.append(
                {
                    "fixture_id": context.get("fixture_id"),
                    "date": context.get("date"),
                    "stage": context.get("stage"),
                    "group": context.get("group"),
                    "team_a": context["team_a"],
                    "team_b": context["team_b"],
                    "neutral_site": neutral_site,
                    "lambda_a": lambda_a,
                    "lambda_b": lambda_b,
                    "p_team_a_win": probs["team_a_win"],
                    "p_draw": probs["draw"],
                    "p_team_b_win": probs["team_b_win"],
                    "model_name": self.model_name,
                    "model_variant": self.model_variant,
                    **diag,
                }
            )
        return pd.DataFrame(rows)

    def _log_edge(self, ctx: dict[str, Any]) -> float:
        xg_multiplier = self._xg_multiplier(ctx)
        raw = (
            self.attack_weight * _num(ctx, "dynamic_attack_edge")
            + self.defense_weight * _num(ctx, "dynamic_defense_edge")
            + self.chance_creation_weight * xg_multiplier * _num(ctx, "chance_creation_edge")
            + self.chance_prevention_weight * xg_multiplier * _num(ctx, "chance_prevention_edge")
            + self.rating_weight * _num(ctx, "rating_edge")
            + self.form_weight * _num(ctx, "form_edge")
            + self.xg_weight * xg_multiplier * (_num(ctx, "chance_creation_edge") + _num(ctx, "chance_prevention_edge")) / 2.0
        )
        return raw * self._uncertainty_shrinkage(ctx)

    def _xg_multiplier(self, ctx: dict[str, Any]) -> float:
        if not self.use_xg_when_available:
            return 0.0
        return float(np.clip(self._event_coverage_min(ctx), 0.0, 1.0))

    def _event_coverage_min(self, ctx: dict[str, Any]) -> float:
        return min(_num(ctx, "team_a_event_source_coverage_score", 0.0), _num(ctx, "team_b_event_source_coverage_score", 0.0))

    def _uncertainty_shrinkage(self, ctx: dict[str, Any]) -> float:
        uncertainty = max(_num(ctx, "team_a_uncertainty_score", 1.0), _num(ctx, "team_b_uncertainty_score", 1.0))
        return float(np.clip(1.0 - self.uncertainty_shrinkage_weight * uncertainty, 0.25, 1.0))

    def _real_xg_used(self, ctx: dict[str, Any]) -> bool:
        return bool(self.use_xg_when_available and self._event_coverage_min(ctx) > 0)

    def _pseudo_xg_fallback_used(self, ctx: dict[str, Any]) -> bool:
        has_chance_context = any(name in ctx for name in ("chance_creation_edge", "chance_prevention_edge"))
        return bool(self.use_xg_when_available and has_chance_context and self._event_coverage_min(ctx) <= 0)


def _has_dynamic_context(context: pd.Series | dict[str, Any] | None) -> bool:
    data = _context_dict(context)
    return any(key.startswith("team_a_") and key.endswith("_score") for key in data)


def _ratings_from_match_features(matches: pd.DataFrame) -> pd.DataFrame | None:
    if not {"team_a", "team_b"}.issubset(matches.columns):
        return None
    rating_pairs = [("rating_a", "rating_b"), ("team_a_rating", "team_b_rating")]
    rank_pairs = [("rating_rank_a", "rating_rank_b"), ("team_a_rating_rank", "team_b_rating_rank")]
    rating_pair = next((pair for pair in rating_pairs if set(pair).issubset(matches.columns)), None)
    rank_pair = next((pair for pair in rank_pairs if set(pair).issubset(matches.columns)), None)
    if rating_pair is None and rank_pair is None:
        return None
    rows = []
    for side, team_col in (("a", "team_a"), ("b", "team_b")):
        frame = pd.DataFrame({"team": matches[team_col], "date": matches.get("date")})
        if rating_pair:
            frame["rating"] = matches[rating_pair[0 if side == "a" else 1]]
        if rank_pair:
            frame["rating_rank"] = matches[rank_pair[0 if side == "a" else 1]]
        rows.append(frame)
    return pd.concat(rows, ignore_index=True)


def _events_from_match_features(matches: pd.DataFrame) -> pd.DataFrame | None:
    needed = {
        "team_a_xg_for_per90",
        "team_b_xg_for_per90",
        "team_a_xg_against_per90",
        "team_b_xg_against_per90",
    }
    if not needed.intersection(matches.columns):
        return None
    rows = []
    mapping = {
        "xg_for_per90": ("team_a_xg_for_per90", "team_b_xg_for_per90"),
        "xg_against_per90": ("team_a_xg_against_per90", "team_b_xg_against_per90"),
        "shots_for_per90": ("team_a_shots_for_per90", "team_b_shots_for_per90"),
        "shots_against_per90": ("team_a_shots_against_per90", "team_b_shots_against_per90"),
        "event_source_coverage_score": (
            "team_a_event_source_coverage_score",
            "team_b_event_source_coverage_score",
        ),
    }
    for side, team_col in (("a", "team_a"), ("b", "team_b")):
        frame = pd.DataFrame({"team": matches[team_col], "date": matches.get("date")})
        idx = 0 if side == "a" else 1
        for out_col, pair in mapping.items():
            if pair[idx] in matches.columns:
                frame[out_col] = matches[pair[idx]]
        rows.append(frame)
    return pd.concat(rows, ignore_index=True)
