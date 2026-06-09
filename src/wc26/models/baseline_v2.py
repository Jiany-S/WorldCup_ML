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


@dataclass
class FeatureAwareBaselineModel:
    """Baseline v2 that adjusts Poisson rates with engineered feature rows."""

    base_model: BaselinePoissonModel = field(default_factory=BaselinePoissonModel)
    form_weight: float = 0.12
    defense_weight: float = 0.08
    rating_weight: float = 0.15
    rank_weight: float = 0.01
    max_log_adjustment: float = 0.7
    model_name: str = "feature_aware_baseline_v2"

    def fit(self, matches: pd.DataFrame) -> "FeatureAwareBaselineModel":
        """Fit the underlying Poisson baseline on scored historical rows."""
        self.base_model.fit(matches)
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals using base rates plus optional fixture features."""
        lambda_a, lambda_b = self.base_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site)
        if context is None:
            return lambda_a, lambda_b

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
