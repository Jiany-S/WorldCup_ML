"""Calibration-oriented ensemble over baseline and experimental team-strength models."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline import _poisson_pmf
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel
from wc26.models.sportmonks_enrichment import SportmonksEnrichedBaselineModel
from wc26.utils.parsing import parse_bool


@dataclass
class CalibratedEnsembleModel:
    """Blend baseline and experimental Sportmonks/team-strength rates conservatively."""

    baseline_model: FeatureAwareBaselineModel = field(default_factory=FeatureAwareBaselineModel)
    team_strength_model: TeamStrengthModel = field(default_factory=TeamStrengthModel)
    sportmonks_model: SportmonksEnrichedBaselineModel | None = None
    baseline_weight: float = 0.65
    team_strength_weight: float = 0.35
    sportmonks_weight: float = 0.0
    edge_shrinkage: float = 0.85
    max_log_edge: float = 0.30
    min_rate: float = 0.2
    max_goals: int = 10
    model_name: str = "calibrated_ensemble"
    model_variant: str = "calibrated_ensemble_v1"
    last_diagnostics_: dict[str, float] = field(default_factory=dict, init=False)

    def fit(self, matches: pd.DataFrame) -> "CalibratedEnsembleModel":
        """Fit component models on the same historical rows."""
        self.baseline_model.fit(matches)
        self.team_strength_model.fit(matches)
        if self.sportmonks_model is not None:
            self.sportmonks_model.fit(matches)
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict rates by log-lambda blending with calibrated edge shrinkage."""
        components = [
            (self.baseline_weight, self.baseline_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)),
            (
                self.team_strength_weight,
                self.team_strength_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context),
            ),
        ]
        if self.sportmonks_model is not None and self.sportmonks_weight > 0:
            components.append(
                (
                    self.sportmonks_weight,
                    self.sportmonks_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context),
                )
            )
        lambda_a, lambda_b = self._blend_rates(components)
        self.last_diagnostics_ = {
            "baseline_weight": self.baseline_weight,
            "team_strength_weight": self.team_strength_weight,
            "sportmonks_weight": self.sportmonks_weight,
            "edge_shrinkage": self.edge_shrinkage,
            "max_log_edge": self.max_log_edge,
        }
        return lambda_a, lambda_b

    def _blend_rates(self, components: list[tuple[float, tuple[float, float]]]) -> tuple[float, float]:
        weights = np.asarray([max(float(weight), 0.0) for weight, _ in components], dtype=float)
        if weights.sum() <= 0:
            weights = np.ones_like(weights)
        weights = weights / weights.sum()
        log_a = np.asarray([math.log(max(float(rates[0]), self.min_rate)) for _, rates in components], dtype=float)
        log_b = np.asarray([math.log(max(float(rates[1]), self.min_rate)) for _, rates in components], dtype=float)
        blended_a = float(np.dot(weights, log_a))
        blended_b = float(np.dot(weights, log_b))
        midpoint = (blended_a + blended_b) / 2.0
        half_edge = (blended_a - blended_b) / 2.0
        half_edge = float(np.clip(half_edge * self.edge_shrinkage, -self.max_log_edge, self.max_log_edge))
        return max(math.exp(midpoint + half_edge), self.min_rate), max(math.exp(midpoint - half_edge), self.min_rate)

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized 1X2 probabilities from blended rates."""
        lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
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
        """Predict fixture rows with ensemble diagnostics."""
        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", False))
            team_a = str(context["team_a"])
            team_b = str(context["team_b"])
            lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
            probs = self.predict_match_outcome_probs(team_a, team_b, neutral_site=neutral_site, context=context)
            rows.append(
                {
                    "fixture_id": context.get("fixture_id"),
                    "date": context.get("date"),
                    "stage": context.get("stage"),
                    "group": context.get("group"),
                    "team_a": team_a,
                    "team_b": team_b,
                    "neutral_site": neutral_site,
                    "lambda_a": lambda_a,
                    "lambda_b": lambda_b,
                    "p_team_a_win": probs["team_a_win"],
                    "p_draw": probs["draw"],
                    "p_team_b_win": probs["team_b_win"],
                    "ensemble_baseline_weight": self.baseline_weight,
                    "ensemble_team_strength_weight": self.team_strength_weight,
                    "ensemble_sportmonks_weight": self.sportmonks_weight,
                    "ensemble_edge_shrinkage": self.edge_shrinkage,
                    "model_name": self.model_name,
                }
            )
        return pd.DataFrame(rows)


@dataclass
class CalibratedEnsembleV2Model:
    """Blend regularized, v1 ensemble, and baseline rates by log-lambda.

    This variant keeps the v1 model available and adds a replay-driven blend
    whose default anchor is the currently stronger regularized World Cup
    Poisson model. Component weights are normalized over available components
    so callers can disable a component by setting it to ``None`` or weight 0.
    """

    regularized_model: RegularizedWorldCupPoissonModel | None = field(default_factory=RegularizedWorldCupPoissonModel)
    calibrated_v1_model: CalibratedEnsembleModel | None = field(default_factory=CalibratedEnsembleModel)
    baseline_model: FeatureAwareBaselineModel | None = field(default_factory=FeatureAwareBaselineModel)
    regularized_weight: float = 0.50
    calibrated_v1_weight: float = 0.30
    baseline_weight: float = 0.20
    edge_shrinkage: float = 0.85
    max_log_edge: float = 0.30
    draw_correction: float = 1.0
    rating_prior_source: str = "internal_rating"
    min_rate: float = 0.2
    max_goals: int = 10
    model_name: str = "calibrated_ensemble"
    model_variant: str = "calibrated_ensemble_v2"
    last_diagnostics_: dict[str, float] = field(default_factory=dict, init=False)

    def fit(self, matches: pd.DataFrame) -> "CalibratedEnsembleV2Model":
        """Fit all available component models on the same historical rows."""
        if self.regularized_model is not None:
            self.regularized_model.fit(matches)
        if self.calibrated_v1_model is not None:
            self.calibrated_v1_model.fit(matches)
        if self.baseline_model is not None:
            self.baseline_model.fit(matches)
        return self

    def normalized_weights(self) -> dict[str, float]:
        """Return normalized weights for currently available components."""
        raw = {
            "regularized": self.regularized_weight if self.regularized_model is not None else 0.0,
            "calibrated_v1": self.calibrated_v1_weight if self.calibrated_v1_model is not None else 0.0,
            "baseline": self.baseline_weight if self.baseline_model is not None else 0.0,
        }
        clipped = {name: max(float(value), 0.0) for name, value in raw.items()}
        total = sum(clipped.values())
        if total <= 0:
            active = [name for name, model in (("regularized", self.regularized_model), ("calibrated_v1", self.calibrated_v1_model), ("baseline", self.baseline_model)) if model is not None]
            if not active:
                return {}
            return {name: 1.0 / len(active) for name in active}
        return {name: value / total for name, value in clipped.items() if value > 0}

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict rates from normalized log-lambda component blending."""
        weights = self.normalized_weights()
        components: list[tuple[float, tuple[float, float]]] = []
        if self.regularized_model is not None and weights.get("regularized", 0.0) > 0:
            components.append(
                (
                    weights["regularized"],
                    self.regularized_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context),
                )
            )
        if self.calibrated_v1_model is not None and weights.get("calibrated_v1", 0.0) > 0:
            components.append(
                (
                    weights["calibrated_v1"],
                    self.calibrated_v1_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context),
                )
            )
        if self.baseline_model is not None and weights.get("baseline", 0.0) > 0:
            components.append(
                (
                    weights["baseline"],
                    self.baseline_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context),
                )
            )
        if not components:
            raise RuntimeError("CalibratedEnsembleV2Model has no available prediction components")
        lambda_a, lambda_b = self._blend_rates(components)
        self.last_diagnostics_ = {
            "regularized_weight": weights.get("regularized", 0.0),
            "calibrated_v1_weight": weights.get("calibrated_v1", 0.0),
            "baseline_weight": weights.get("baseline", 0.0),
            "edge_shrinkage": self.edge_shrinkage,
            "max_log_edge": self.max_log_edge,
            "draw_correction": self.draw_correction,
        }
        return lambda_a, lambda_b

    def _blend_rates(self, components: list[tuple[float, tuple[float, float]]]) -> tuple[float, float]:
        weights = np.asarray([float(weight) for weight, _ in components], dtype=float)
        weights = weights / weights.sum()
        log_a = np.asarray([math.log(max(float(rates[0]), self.min_rate)) for _, rates in components], dtype=float)
        log_b = np.asarray([math.log(max(float(rates[1]), self.min_rate)) for _, rates in components], dtype=float)
        blended_a = float(np.dot(weights, log_a))
        blended_b = float(np.dot(weights, log_b))
        midpoint = (blended_a + blended_b) / 2.0
        half_edge = (blended_a - blended_b) / 2.0
        half_edge = float(np.clip(half_edge * self.edge_shrinkage, -self.max_log_edge, self.max_log_edge))
        return max(math.exp(midpoint + half_edge), self.min_rate), max(math.exp(midpoint - half_edge), self.min_rate)

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized 1X2 probabilities from blended rates."""
        lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        goals = np.arange(0, self.max_goals + 1)
        p_a = _poisson_pmf(goals, lambda_a)
        p_b = _poisson_pmf(goals, lambda_b)
        score_matrix = np.outer(p_a, p_b)
        p_draw = float(np.trace(score_matrix)) * max(float(self.draw_correction), 0.0)
        p_team_a_win = float(np.tril(score_matrix, k=-1).sum())
        p_team_b_win = float(np.triu(score_matrix, k=1).sum())
        total = p_team_a_win + p_draw + p_team_b_win
        if total <= 0:
            return {"team_a_win": 1 / 3, "draw": 1 / 3, "team_b_win": 1 / 3}
        return {"team_a_win": p_team_a_win / total, "draw": p_draw / total, "team_b_win": p_team_b_win / total}

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict fixture rows with v2 ensemble diagnostics."""
        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", False))
            team_a = str(context["team_a"])
            team_b = str(context["team_b"])
            lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
            probs = self.predict_match_outcome_probs(team_a, team_b, neutral_site=neutral_site, context=context)
            rows.append(
                {
                    "fixture_id": context.get("fixture_id"),
                    "date": context.get("date"),
                    "stage": context.get("stage"),
                    "group": context.get("group"),
                    "team_a": team_a,
                    "team_b": team_b,
                    "neutral_site": neutral_site,
                    "lambda_a": lambda_a,
                    "lambda_b": lambda_b,
                    "p_team_a_win": probs["team_a_win"],
                    "p_draw": probs["draw"],
                    "p_team_b_win": probs["team_b_win"],
                    "ensemble_regularized_weight": self.last_diagnostics_.get("regularized_weight", 0.0),
                    "ensemble_calibrated_v1_weight": self.last_diagnostics_.get("calibrated_v1_weight", 0.0),
                    "ensemble_baseline_weight": self.last_diagnostics_.get("baseline_weight", 0.0),
                    "ensemble_edge_shrinkage": self.edge_shrinkage,
                    "ensemble_max_log_edge": self.max_log_edge,
                    "ensemble_draw_correction": self.draw_correction,
                    "rating_prior_source": self.rating_prior_source,
                    "model_name": self.model_name,
                    "model_variant": self.model_variant,
                }
            )
        return pd.DataFrame(rows)
