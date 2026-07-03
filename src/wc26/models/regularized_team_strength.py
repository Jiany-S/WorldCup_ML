"""Experimental regularized team-strength model."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.baseline import _poisson_pmf
from wc26.utils.parsing import parse_bool

FEATURE_COLUMNS = [
    "overall_attack_score",
    "overall_defense_score",
    "form_score",
    "pressure_score",
    "rating_prior_score",
]


@dataclass
class TeamStrengthCoefficients:
    """Small documented fallback coefficients for the experimental model."""

    intercept: float = 0.0
    attack: float = 0.12
    defense: float = 0.12
    form: float = 0.05
    pressure: float = 0.04
    rating_prior: float = 0.05
    home_advantage: float = 0.0
    max_log_adjustment: float = 0.45
    h2h_max_log_adjustment: float = 0.035


@dataclass
class TeamStrengthModel:
    """Predict expected goals from team-strength indexes with baseline fallback."""

    index_path: str | Path = "data/processed/team_strength_indexes.csv"
    base_model: FeatureAwareBaselineModel = field(default_factory=FeatureAwareBaselineModel)
    coefficients: TeamStrengthCoefficients = field(default_factory=TeamStrengthCoefficients)
    fit_coefficients: bool = False
    regularization_strength: float = 10.0
    model_name: str = "regularized_team_strength"
    model_variant: str = "team_strength_v1"
    indexes_: pd.DataFrame = field(default_factory=pd.DataFrame, init=False)
    index_by_id_: dict[str, dict[str, Any]] = field(default_factory=dict, init=False)
    index_by_name_: dict[str, dict[str, Any]] = field(default_factory=dict, init=False)
    last_explanation_: dict[str, Any] = field(default_factory=dict, init=False)

    def fit(self, matches: pd.DataFrame) -> "TeamStrengthModel":
        """Fit baseline fallback and load team-strength indexes."""
        self.base_model.fit(matches)
        self._load_indexes()
        if self.fit_coefficients:
            self._fit_coefficients(matches)
        return self

    def _load_indexes(self) -> None:
        path = Path(self.index_path)
        if not path.exists():
            self.indexes_ = pd.DataFrame()
            self.index_by_id_.clear()
            self.index_by_name_.clear()
            return
        indexes = pd.read_csv(path)
        self.indexes_ = indexes
        self.index_by_id_ = {_id_text(row["team_id"]): row for row in indexes.to_dict("records") if pd.notna(row.get("team_id"))}
        self.index_by_name_ = {_key(row["team_name"]): row for row in indexes.to_dict("records") if pd.notna(row.get("team_name"))}

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals using indexes; fallback to baseline when unavailable."""
        base_a, base_b = self.base_model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        idx_a = self._index_for(team_a, context, "team_a")
        idx_b = self._index_for(team_b, context, "team_b")
        if idx_a is None or idx_b is None:
            self.last_explanation_ = {"used": False, "reason": "missing_indexes", "lambda_a": base_a, "lambda_b": base_b}
            return base_a, base_b
        base_adj = self._log_adjustment(idx_a, idx_b, neutral_site=neutral_site)
        h2h_adj = self._h2h_adjustment(context)
        adj = float(np.clip(base_adj + h2h_adj, -self.coefficients.max_log_adjustment, self.coefficients.max_log_adjustment))
        lambda_a = max(base_a * math.exp(adj), self.base_model.base_model.min_rate)
        lambda_b = max(base_b * math.exp(-adj), self.base_model.base_model.min_rate)
        self.last_explanation_ = {
            "used": bool(abs(adj) > 0),
            "reason": "used",
            "log_adjustment": adj,
            "base_log_adjustment": base_adj,
            "h2h_adjustment": h2h_adj,
            "h2h_signal_used": _context_bool(context, "h2h_signal_used"),
            "h2h_effective_matches": _context_num(context, "h2h_effective_matches"),
            "lambda_a": lambda_a,
            "lambda_b": lambda_b,
            **explanation_edges(idx_a, idx_b),
        }
        return lambda_a, lambda_b

    def _index_for(self, team: str, context: pd.Series | dict[str, Any] | None, side: str) -> dict[str, Any] | None:
        side_id = _context_value(context, f"sportmonks_{side}_id")
        if side_id is None or pd.isna(side_id):
            side_id = _context_value(context, f"{side}_id")
        if side_id is not None and not pd.isna(side_id):
            found = self.index_by_id_.get(_id_text(side_id))
            if found is not None:
                return found
        return self.index_by_name_.get(_key(team))

    def _log_adjustment(self, idx_a: dict[str, Any], idx_b: dict[str, Any], *, neutral_site: bool) -> float:
        coeff = self.coefficients
        edges = explanation_edges(idx_a, idx_b)
        confidence_pair = min(_num(idx_a, "score_confidence"), _num(idx_b, "score_confidence"))
        coverage_pair = min(_num(idx_a, "data_coverage_score"), _num(idx_b, "data_coverage_score"))
        raw = (
            coeff.attack * edges["attack_edge"]
            + coeff.defense * edges["defense_edge"]
            + coeff.form * edges["form_edge"]
            + coeff.pressure * edges["pressure_edge"]
            + coeff.rating_prior * edges["rating_prior_edge"]
            + (0.0 if neutral_site else coeff.home_advantage)
        )
        shrunk = raw * max(0.0, min(confidence_pair, coverage_pair, 1.0))
        return float(np.clip(shrunk, -coeff.max_log_adjustment, coeff.max_log_adjustment))

    def _h2h_adjustment(self, context: pd.Series | dict[str, Any] | None) -> float:
        if not _context_bool(context, "h2h_signal_used"):
            return 0.0
        raw = _context_num(context, "h2h_log_adjustment_raw")
        confidence = _context_num(context, "h2h_recency_confidence")
        if _context_num(context, "h2h_effective_matches") < 2:
            return 0.0
        return float(np.clip(raw * confidence, -self.coefficients.h2h_max_log_adjustment, self.coefficients.h2h_max_log_adjustment))

    def _fit_coefficients(self, matches: pd.DataFrame) -> None:
        rows: list[list[float]] = []
        targets: list[float] = []
        if matches.empty or not {"team_a", "team_b", "goals_a", "goals_b"}.issubset(matches.columns):
            return
        for row in matches.itertuples(index=False):
            context = pd.Series(row._asdict())
            idx_a = self._index_for(str(context.get("team_a")), context, "team_a")
            idx_b = self._index_for(str(context.get("team_b")), context, "team_b")
            if idx_a is None or idx_b is None:
                continue
            edges = explanation_edges(idx_a, idx_b)
            rows.append([
                edges["attack_edge"],
                edges["defense_edge"],
                edges["form_edge"],
                edges["pressure_edge"],
                edges["rating_prior_edge"],
            ])
            targets.append(float(context["goals_a"]) - float(context["goals_b"]))
        if len(rows) < 10:
            return
        x = np.asarray(rows, dtype=float)
        y = np.asarray(targets, dtype=float)
        x = np.nan_to_num(x, nan=0.0)
        y = np.nan_to_num(y, nan=0.0)
        y = np.clip(y / 3.0, -1.5, 1.5)
        alpha = max(float(self.regularization_strength), 1e-6)
        xtx = x.T @ x + alpha * np.eye(x.shape[1])
        coef = np.linalg.solve(xtx, x.T @ y)
        coef = np.clip(coef, -0.20, 0.20)
        self.coefficients = TeamStrengthCoefficients(
            attack=float(coef[0]),
            defense=float(coef[1]),
            form=float(coef[2]),
            pressure=float(coef[3]),
            rating_prior=float(coef[4]),
            max_log_adjustment=self.coefficients.max_log_adjustment,
            h2h_max_log_adjustment=self.coefficients.h2h_max_log_adjustment,
        )

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized 1X2 probabilities."""
        lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        goals = np.arange(0, self.base_model.base_model.max_goals + 1)
        p_a = _poisson_pmf(goals, lambda_a)
        p_b = _poisson_pmf(goals, lambda_b)
        score_matrix = np.outer(p_a, p_b)
        p_draw = float(np.trace(score_matrix))
        p_team_a_win = float(np.tril(score_matrix, k=-1).sum())
        p_team_b_win = float(np.triu(score_matrix, k=1).sum())
        total = p_team_a_win + p_draw + p_team_b_win
        return {"team_a_win": p_team_a_win / total, "draw": p_draw / total, "team_b_win": p_team_b_win / total}

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict fixture rows and emit team-strength diagnostics."""
        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", False))
            team_a = str(context["team_a"])
            team_b = str(context["team_b"])
            lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
            probs = self.predict_match_outcome_probs(team_a, team_b, neutral_site=neutral_site, context=context)
            idx_a = self._index_for(team_a, context, "team_a") or {}
            idx_b = self._index_for(team_b, context, "team_b") or {}
            edges = explanation_edges(idx_a, idx_b)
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
                    "team_strength_used": bool(self.last_explanation_.get("used")),
                    "team_strength_reason": self.last_explanation_.get("reason"),
                    "team_strength_log_adjustment": self.last_explanation_.get("log_adjustment", 0.0),
                    "team_strength_base_log_adjustment": self.last_explanation_.get("base_log_adjustment", 0.0),
                    "h2h_adjustment": self.last_explanation_.get("h2h_adjustment", 0.0),
                    "h2h_signal_used": self.last_explanation_.get("h2h_signal_used", False),
                    "h2h_effective_matches": self.last_explanation_.get("h2h_effective_matches", 0.0),
                    "team_a_attack_score": _num(idx_a, "overall_attack_score"),
                    "team_b_attack_score": _num(idx_b, "overall_attack_score"),
                    "team_a_defense_score": _num(idx_a, "overall_defense_score"),
                    "team_b_defense_score": _num(idx_b, "overall_defense_score"),
                    "coverage_pair": min(_num(idx_a, "data_coverage_score"), _num(idx_b, "data_coverage_score")),
                    "xg_used": min(_num(idx_a, "xg_coverage_rate"), _num(idx_b, "xg_coverage_rate")) > 0,
                    **edges,
                    "model_name": self.model_name,
                }
            )
        return pd.DataFrame(rows)


def explanation_edges(idx_a: dict[str, Any], idx_b: dict[str, Any]) -> dict[str, float]:
    """Return side A minus side B explanation edges."""
    return {
        "attack_edge": _num(idx_a, "overall_attack_score") - _num(idx_b, "overall_attack_score"),
        "defense_edge": _num(idx_a, "overall_defense_score") - _num(idx_b, "overall_defense_score"),
        "form_edge": _num(idx_a, "form_score") - _num(idx_b, "form_score"),
        "pressure_edge": _num(idx_a, "pressure_score") - _num(idx_b, "pressure_score"),
        "rating_prior_edge": _num(idx_a, "rating_prior_score") - _num(idx_b, "rating_prior_score"),
    }


def _num(row: dict[str, Any], key: str) -> float:
    value = row.get(key)
    if value is None or pd.isna(value):
        return 0.0
    return float(value)


def _context_value(context: pd.Series | dict[str, Any] | None, key: str) -> Any:
    if context is None:
        return None
    return context.get(key)


def _context_num(context: pd.Series | dict[str, Any] | None, key: str) -> float:
    value = _context_value(context, key)
    if value is None or pd.isna(value):
        return 0.0
    return float(value)


def _context_bool(context: pd.Series | dict[str, Any] | None, key: str) -> bool:
    value = _context_value(context, key)
    if value is None or pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "1", "yes", "y"}
    return bool(value)


def _key(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).casefold().strip().split())


def _id_text(value: Any) -> str:
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text
