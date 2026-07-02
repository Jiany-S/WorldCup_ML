"""Optional Sportmonks rolling-feature adjustment for explicit experiments."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.utils.parsing import parse_bool


def _value(context: pd.Series | dict[str, Any] | None, name: str) -> Any:
    if context is None:
        return None
    return context.get(name) if isinstance(context, pd.Series) else context.get(name)


def _num(context: pd.Series | dict[str, Any] | None, name: str) -> float | None:
    value = _value(context, name)
    if value is None or pd.isna(value):
        return None
    return float(value)


def _diff(context: pd.Series | dict[str, Any] | None, left: str, right: str) -> float | None:
    left_value = _num(context, left)
    right_value = _num(context, right)
    if left_value is None or right_value is None:
        return None
    return left_value - right_value


@dataclass
class SportmonksAdjustmentResult:
    """Diagnostic output for a Sportmonks log-rate adjustment."""

    log_adjustment: float
    coverage_pair: float
    used: bool
    reason: str
    raw_adjustment: float = 0.0


@dataclass
class SportmonksEnrichmentConfig:
    """Small, capped weights for Sportmonks rolling features."""

    goals_weight: float = 0.015
    defense_weight: float = 0.015
    xg_weight: float = 0.030
    shots_weight: float = 0.004
    shots_on_target_weight: float = 0.008
    max_log_adjustment: float = 0.08
    min_team_coverage: float = 0.20


def compute_sportmonks_adjustment(
    context: pd.Series | dict[str, Any] | None,
    config: SportmonksEnrichmentConfig | None = None,
) -> SportmonksAdjustmentResult:
    """Compute a conservative log-rate adjustment from leakage-safe rolling columns."""
    cfg = config or SportmonksEnrichmentConfig()
    coverage_a = _num(context, "sportmonks_team_a_coverage_score") or 0.0
    coverage_b = _num(context, "sportmonks_team_b_coverage_score") or 0.0
    coverage_pair = min(float(coverage_a), float(coverage_b))
    if coverage_pair <= 0:
        return SportmonksAdjustmentResult(0.0, coverage_pair, False, "zero_coverage")
    if coverage_pair < cfg.min_team_coverage:
        return SportmonksAdjustmentResult(0.0, coverage_pair, False, "below_min_coverage")

    components: list[float] = []
    goals_edge = _diff(context, "sportmonks_team_a_goals_for_per_match", "sportmonks_team_b_goals_for_per_match")
    goals_against_edge = _diff(
        context,
        "sportmonks_team_b_goals_against_per_match",
        "sportmonks_team_a_goals_against_per_match",
    )
    if goals_edge is not None:
        components.append(cfg.goals_weight * goals_edge)
    if goals_against_edge is not None:
        components.append(cfg.defense_weight * goals_against_edge)

    xg_cov = min(_num(context, "sportmonks_team_a_xg_coverage_rate") or 0.0, _num(context, "sportmonks_team_b_xg_coverage_rate") or 0.0)
    if xg_cov > 0:
        xg_edge = _diff(context, "sportmonks_team_a_xg_for_per_match", "sportmonks_team_b_xg_for_per_match")
        xg_against_edge = _diff(
            context,
            "sportmonks_team_b_xg_against_per_match",
            "sportmonks_team_a_xg_against_per_match",
        )
        if xg_edge is not None:
            components.append(cfg.xg_weight * xg_cov * xg_edge)
        if xg_against_edge is not None:
            components.append(cfg.xg_weight * xg_cov * xg_against_edge)

    shots_edge = _diff(context, "sportmonks_team_a_shots_for_per_match", "sportmonks_team_b_shots_for_per_match")
    shots_against_edge = _diff(
        context,
        "sportmonks_team_b_shots_against_per_match",
        "sportmonks_team_a_shots_against_per_match",
    )
    sot_edge = _diff(
        context,
        "sportmonks_team_a_shots_on_target_for_per_match",
        "sportmonks_team_b_shots_on_target_for_per_match",
    )
    sot_against_edge = _diff(
        context,
        "sportmonks_team_b_shots_on_target_against_per_match",
        "sportmonks_team_a_shots_on_target_against_per_match",
    )
    for edge in (shots_edge, shots_against_edge):
        if edge is not None:
            components.append(cfg.shots_weight * edge)
    for edge in (sot_edge, sot_against_edge):
        if edge is not None:
            components.append(cfg.shots_on_target_weight * edge)

    if not components:
        return SportmonksAdjustmentResult(0.0, coverage_pair, False, "no_feature_values")
    raw = float(sum(components))
    shrunk = raw * coverage_pair
    capped = float(np.clip(shrunk, -cfg.max_log_adjustment, cfg.max_log_adjustment))
    return SportmonksAdjustmentResult(capped, coverage_pair, bool(abs(capped) > 0), "used", raw_adjustment=raw)


@dataclass
class SportmonksEnrichedBaselineModel(FeatureAwareBaselineModel):
    """Feature-aware baseline plus optional Sportmonks rolling-feature adjustment."""

    model_name: str = "sportmonks_enriched_baseline"
    sportmonks_config: SportmonksEnrichmentConfig = field(default_factory=SportmonksEnrichmentConfig)
    last_sportmonks_adjustment_: SportmonksAdjustmentResult = field(
        default_factory=lambda: SportmonksAdjustmentResult(0.0, 0.0, False, "not_run"),
        init=False,
    )

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict rates with capped optional Sportmonks adjustment."""
        lambda_a, lambda_b = super().predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        adjustment = compute_sportmonks_adjustment(context, self.sportmonks_config)
        self.last_sportmonks_adjustment_ = adjustment
        if not adjustment.used:
            return lambda_a, lambda_b
        adjusted_a = max(lambda_a * math.exp(adjustment.log_adjustment), self.base_model.min_rate)
        adjusted_b = max(lambda_b * math.exp(-adjustment.log_adjustment), self.base_model.min_rate)
        return adjusted_a, adjusted_b

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict fixture rows and emit Sportmonks usage diagnostics."""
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
            diag = self.last_sportmonks_adjustment_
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
                    "sportmonks_log_adjustment": diag.log_adjustment,
                    "sportmonks_adjustment_used": diag.used,
                    "sportmonks_adjustment_reason": diag.reason,
                    "sportmonks_coverage_pair": diag.coverage_pair,
                    "sportmonks_team_a_coverage_score": _num(context, "sportmonks_team_a_coverage_score") or 0.0,
                    "sportmonks_team_b_coverage_score": _num(context, "sportmonks_team_b_coverage_score") or 0.0,
                    "sportmonks_team_a_xg_coverage_rate": _num(context, "sportmonks_team_a_xg_coverage_rate") or 0.0,
                    "sportmonks_team_b_xg_coverage_rate": _num(context, "sportmonks_team_b_xg_coverage_rate") or 0.0,
                    "sportmonks_team_a_lineup_coverage_rate": _num(context, "sportmonks_team_a_lineup_coverage_rate") or 0.0,
                    "sportmonks_team_b_lineup_coverage_rate": _num(context, "sportmonks_team_b_lineup_coverage_rate") or 0.0,
                    "sportmonks_team_a_pressure_coverage_rate": _num(context, "sportmonks_team_a_pressure_coverage_rate") or 0.0,
                    "sportmonks_team_b_pressure_coverage_rate": _num(context, "sportmonks_team_b_pressure_coverage_rate") or 0.0,
                    "model_name": self.model_name,
                }
            )
        return pd.DataFrame(rows)
