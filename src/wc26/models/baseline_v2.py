"""Feature-aware baseline model for Sprint 2 prediction interfaces."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline import BaselinePoissonModel, _poisson_pmf
from wc26.utils.parsing import parse_bool


def _context_value(context: pd.Series | dict[str, Any] | None, name: str) -> Any:
    if context is None:
        return None
    if isinstance(context, pd.Series):
        return context.get(name)
    return context.get(name)


def _numeric_context(context: pd.Series | dict[str, Any] | None, name: str, default: float = 0.0) -> float:
    value = _context_value(context, name)
    if value is None or pd.isna(value):
        return default
    return float(value)


TEAM_FEATURE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("team_a_rating", "team_b_rating", "rating"),
    ("team_a_rating_rank", "team_b_rating_rank", "rating_rank"),
    ("rolling_goals_for_a", "rolling_goals_for_b", "rolling_goals_for"),
    ("rolling_goals_against_a", "rolling_goals_against_b", "rolling_goals_against"),
    ("team_a_xg_for_per90", "team_b_xg_for_per90", "xg_for_per90"),
    ("team_a_xg_against_per90", "team_b_xg_against_per90", "xg_against_per90"),
    ("team_a_xg_diff_per90", "team_b_xg_diff_per90", "xg_diff_per90"),
    ("team_a_shots_for_per90", "team_b_shots_for_per90", "shots_for_per90"),
    ("team_a_avg_seconds_to_shot", "team_b_avg_seconds_to_shot", "avg_seconds_to_shot"),
    ("team_a_event_source_coverage_score", "team_b_event_source_coverage_score", "event_source_coverage_score"),
)


def _to_context_dict(context: pd.Series | dict[str, Any] | None) -> dict[str, Any]:
    if context is None:
        return {}
    if isinstance(context, pd.Series):
        return context.to_dict()
    return dict(context)


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _has_context_value(context: dict[str, Any], name: str) -> bool:
    return name in context and not _is_missing(context[name])


def _set_missing_numeric(context: dict[str, Any], name: str, value: Any) -> bool:
    if _has_context_value(context, name) or _is_missing(value):
        return False
    context[name] = float(value)
    return True


@dataclass
class FeatureAwareBaselineModel:
    """Baseline v2 that adjusts Poisson rates with engineered feature rows."""

    base_model: BaselinePoissonModel = field(default_factory=BaselinePoissonModel)
    form_weight: float = 0.10
    defense_weight: float = 0.06
    rating_weight: float = 0.08
    rank_weight: float = 0.0
    max_log_adjustment: float = 0.35
    model_name: str = "feature_aware_baseline_v2"
    team_feature_lookup_: dict[str, dict[str, float]] = field(default_factory=dict, init=False)
    last_hydration_source_: str = field(default="none", init=False)
    last_hydrated_context_: dict[str, Any] = field(default_factory=dict, init=False, repr=False)

    def fit(self, matches: pd.DataFrame) -> "FeatureAwareBaselineModel":
        """Fit the underlying Poisson baseline on scored historical rows."""
        self.base_model.fit(matches)
        self._build_team_feature_lookup(matches)
        return self

    def _build_team_feature_lookup(self, matches: pd.DataFrame) -> None:
        """Store the latest available side-specific features per team."""
        self.team_feature_lookup_.clear()
        if matches.empty or not {"team_a", "team_b"}.issubset(matches.columns):
            return

        working = matches.copy()
        if "date" in working.columns:
            working["_feature_sort_date"] = pd.to_datetime(working["date"], errors="coerce")
            working = working.sort_values("_feature_sort_date", na_position="first")

        for row in working.to_dict("records"):
            self._update_team_features_from_row(str(row["team_a"]), row, side="a")
            self._update_team_features_from_row(str(row["team_b"]), row, side="b")

    def _update_team_features_from_row(self, team: str, row: dict[str, Any], *, side: str) -> None:
        if not team or team == "nan":
            return
        lookup = self.team_feature_lookup_.setdefault(team, {})
        for col_a, col_b, feature_name in TEAM_FEATURE_SPECS:
            col = col_a if side == "a" else col_b
            value = row.get(col)
            if not _is_missing(value):
                lookup[feature_name] = float(value)

    def hydrate_context(
        self,
        team_a: str,
        team_b: str,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Fill missing team covariates for arbitrary team-vs-team rows.

        Explicit context values are preserved. Missing side columns and derived
        diffs are filled from the latest fitted team-feature lookup when
        available, which lets generated knockout rows use the same covariates as
        group-stage fixture rows.
        """
        hydrated = _to_context_dict(context)
        explicit = any(
            _has_context_value(hydrated, col)
            for col in [
                "team_a_rating",
                "team_b_rating",
                "rating_diff",
                "team_a_rating_rank",
                "team_b_rating_rank",
                "rating_rank_diff",
                "rolling_goals_for_a",
                "rolling_goals_for_b",
                "rolling_goals_against_a",
                "rolling_goals_against_b",
            ]
        )
        filled = False
        features_a = self.team_feature_lookup_.get(str(team_a), {})
        features_b = self.team_feature_lookup_.get(str(team_b), {})

        for col_a, col_b, feature_name in TEAM_FEATURE_SPECS:
            filled = _set_missing_numeric(hydrated, col_a, features_a.get(feature_name)) or filled
            filled = _set_missing_numeric(hydrated, col_b, features_b.get(feature_name)) or filled

        filled = self._fill_derived_context(hydrated) or filled
        source = "explicit+hydrated" if explicit and filled else "explicit" if explicit else "hydrated" if filled else "none"
        hydrated["feature_context_source"] = source
        self.last_hydration_source_ = source
        self.last_hydrated_context_ = dict(hydrated)
        return hydrated

    def _fill_derived_context(self, context: dict[str, Any]) -> bool:
        filled = False
        filled = self._fill_diff(context, "rating_diff", "team_a_rating", "team_b_rating") or filled
        filled = self._fill_diff(context, "rating_rank_diff", "team_a_rating_rank", "team_b_rating_rank") or filled
        filled = self._fill_diff(context, "xg_diff_a_minus_b", "team_a_xg_diff_per90", "team_b_xg_diff_per90") or filled
        filled = self._fill_diff(
            context,
            "shot_volume_diff_a_minus_b",
            "team_a_shots_for_per90",
            "team_b_shots_for_per90",
        ) or filled
        if not _has_context_value(context, "tempo_diff_a_minus_b") and _has_context_value(
            context, "team_a_avg_seconds_to_shot"
        ) and _has_context_value(context, "team_b_avg_seconds_to_shot"):
            context["tempo_diff_a_minus_b"] = float(context["team_b_avg_seconds_to_shot"]) - float(
                context["team_a_avg_seconds_to_shot"]
            )
            filled = True
        filled = self._fill_diff(
            context,
            "event_coverage_diff_a_minus_b",
            "team_a_event_source_coverage_score",
            "team_b_event_source_coverage_score",
        ) or filled
        return filled

    @staticmethod
    def _fill_diff(context: dict[str, Any], output: str, left: str, right: str) -> bool:
        if _has_context_value(context, output):
            return False
        if not (_has_context_value(context, left) and _has_context_value(context, right)):
            return False
        context[output] = float(context[left]) - float(context[right])
        return True

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals using base rates plus optional fixture features."""
        lambda_a, lambda_b = self.base_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site)
        if context is None and not self.team_feature_lookup_:
            return lambda_a, lambda_b
        context = self.hydrate_context(team_a, team_b, context)

        form_edge = _numeric_context(context, "rolling_goals_for_a") - _numeric_context(
            context, "rolling_goals_for_b"
        )
        defense_edge = _numeric_context(context, "rolling_goals_against_b") - _numeric_context(
            context, "rolling_goals_against_a"
        )
        rating_edge = _numeric_context(context, "rating_diff") / 400.0
        rank_edge = -_numeric_context(context, "rating_rank_diff")

        log_adjustment = (
            self.form_weight * form_edge
            + self.defense_weight * defense_edge
            + self.rating_weight * rating_edge
            + self.rank_weight * rank_edge
        )
        log_adjustment = float(np.clip(log_adjustment, -self.max_log_adjustment, self.max_log_adjustment))

        adjusted_a = max(lambda_a * math.exp(log_adjustment), self.base_model.min_rate)
        adjusted_b = max(lambda_b * math.exp(-log_adjustment), self.base_model.min_rate)
        return adjusted_a, adjusted_b

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized outcome probabilities from adjusted Poisson rates."""
        lambda_a, lambda_b = self.predict_score_rates(
            team_a,
            team_b,
            neutral_site=neutral_site,
            context=context,
        )
        goals = np.arange(0, self.base_model.max_goals + 1)
        p_a = _poisson_pmf(goals, lambda_a)
        p_b = _poisson_pmf(goals, lambda_b)
        score_matrix = np.outer(p_a, p_b)
        p_draw = float(np.trace(score_matrix))
        p_team_a_win = float(np.tril(score_matrix, k=-1).sum())
        p_team_b_win = float(np.triu(score_matrix, k=1).sum())
        total = p_team_a_win + p_draw + p_team_b_win
        if total <= 0:
            return {"team_a_win": 1 / 3, "draw": 1 / 3, "team_b_win": 1 / 3}
        return {
            "team_a_win": p_team_a_win / total,
            "draw": p_draw / total,
            "team_b_win": p_team_b_win / total,
        }

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict rates and outcome probabilities for feature-ready fixture rows."""
        required = {"team_a", "team_b"}
        missing = required - set(fixtures.columns)
        if missing:
            raise ValueError(f"Missing fixture columns for prediction: {sorted(missing)}")

        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", False))
            lambda_a, lambda_b = self.predict_score_rates(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
            probs = self.predict_match_outcome_probs(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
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
                }
            )
        return pd.DataFrame(rows)
