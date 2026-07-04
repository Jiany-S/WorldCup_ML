"""Regularized World Cup Poisson model for historical tournament replays."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline import _poisson_pmf
from wc26.utils.parsing import parse_bool


COVARIATE_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("team_a_rating", "team_b_rating", "rating",),
    ("team_a_elo_rating", "team_b_elo_rating", "elo_rating"),
    ("team_a_fifa_rank", "team_b_fifa_rank", "fifa_rank_inverse"),
    ("team_a_fifa_points", "team_b_fifa_points", "fifa_points"),
    ("rolling_goals_for_a", "rolling_goals_for_b", "recent_goals_for"),
    ("rolling_goals_against_b", "rolling_goals_against_a", "recent_goals_against_inverse"),
    ("team_a_xg_diff_per90", "team_b_xg_diff_per90", "recent_xg_diff"),
    ("team_a_squad_value", "team_b_squad_value", "squad_value"),
    ("team_a_top5_league_players", "team_b_top5_league_players", "top5_league_players"),
    ("team_a_champions_league_players", "team_b_champions_league_players", "champions_league_players"),
    ("team_a_data_coverage_score", "team_b_data_coverage_score", "data_confidence"),
)


@dataclass
class RegularizedWorldCupPoissonModel:
    """Poisson score-rate model with shrunk team effects and fixture covariates.

    The model intentionally stays lightweight: it estimates attack/defense team
    effects from scored pre-tournament matches and a small ridge-regularized
    covariate edge from side-A minus side-B feature differences. It is meant for
    tournament replay validation, not country-specific correction.
    """

    smoothing: float = 4.0
    regularization_strength: float = 10.0
    covariate_scale: float = 1.0
    max_log_adjustment: float = 0.45
    min_rate: float = 0.2
    max_goals: int = 10
    home_advantage: float = 1.05
    use_squad_quality_features: bool = False
    squad_quality_weight: float = 0.08
    squad_prior_max_log_edge: float = 0.20
    squad_prior_shrinkage: float = 0.85
    model_name: str = "regularized_worldcup_poisson"
    model_variant: str = "regularized_wc_poisson_v1"
    global_goal_mean_: float = field(default=1.2, init=False)
    attack_: dict[str, float] = field(default_factory=dict, init=False)
    defense_: dict[str, float] = field(default_factory=dict, init=False)
    feature_means_: dict[str, float] = field(default_factory=dict, init=False)
    feature_scales_: dict[str, float] = field(default_factory=dict, init=False)
    coefficients_: dict[str, float] = field(default_factory=dict, init=False)
    fitted_: bool = field(default=False, init=False)

    def fit(self, matches: pd.DataFrame) -> "RegularizedWorldCupPoissonModel":
        """Fit team attack/defense effects and regularized covariate edges."""
        required = {"team_a", "team_b", "goals_a", "goals_b"}
        missing = required - set(matches.columns)
        if missing:
            raise ValueError(f"Missing columns for fit: {sorted(missing)}")
        clean = matches.dropna(subset=["team_a", "team_b", "goals_a", "goals_b"]).copy()
        if clean.empty:
            raise ValueError("Cannot fit regularized World Cup Poisson model on empty data")

        self.global_goal_mean_ = max(float(clean[["goals_a", "goals_b"]].stack().mean()), self.min_rate)
        self._fit_team_effects(clean)
        self._fit_covariates(clean)
        self.fitted_ = True
        return self

    def _fit_team_effects(self, matches: pd.DataFrame) -> None:
        stats: dict[str, dict[str, float]] = {}
        for row in matches.itertuples(index=False):
            stats.setdefault(str(row.team_a), {"gf": 0.0, "ga": 0.0, "n": 0.0})
            stats.setdefault(str(row.team_b), {"gf": 0.0, "ga": 0.0, "n": 0.0})
            stats[str(row.team_a)]["gf"] += float(row.goals_a)
            stats[str(row.team_a)]["ga"] += float(row.goals_b)
            stats[str(row.team_a)]["n"] += 1.0
            stats[str(row.team_b)]["gf"] += float(row.goals_b)
            stats[str(row.team_b)]["ga"] += float(row.goals_a)
            stats[str(row.team_b)]["n"] += 1.0

        self.attack_.clear()
        self.defense_.clear()
        for team, row in stats.items():
            n = row["n"]
            gf = (row["gf"] + self.smoothing * self.global_goal_mean_) / (n + self.smoothing)
            ga = (row["ga"] + self.smoothing * self.global_goal_mean_) / (n + self.smoothing)
            self.attack_[team] = max(gf / self.global_goal_mean_, 0.1)
            self.defense_[team] = max(ga / self.global_goal_mean_, 0.1)

    def _fit_covariates(self, matches: pd.DataFrame) -> None:
        x = self._design_matrix(matches, fit=True)
        if x.size == 0 or x.shape[0] < 8:
            self.coefficients_ = {name: 0.0 for _, _, name in COVARIATE_PAIRS}
            return
        y = pd.to_numeric(matches["goals_a"], errors="coerce").to_numpy(dtype=float) - pd.to_numeric(
            matches["goals_b"], errors="coerce"
        ).to_numpy(dtype=float)
        y = np.nan_to_num(np.clip(y / 3.0, -1.5, 1.5), nan=0.0)
        alpha = max(float(self.regularization_strength), 1e-6)
        try:
            from sklearn.linear_model import Ridge

            model = Ridge(alpha=alpha, fit_intercept=False)
            model.fit(x, y)
            coef = np.asarray(model.coef_, dtype=float)
        except Exception:
            coef = np.linalg.solve(x.T @ x + alpha * np.eye(x.shape[1]), x.T @ y)
        coef = np.clip(coef * float(self.covariate_scale), -0.20, 0.20)
        self.coefficients_ = {name: float(value) for (_, _, name), value in zip(COVARIATE_PAIRS, coef)}

    def _design_matrix(self, rows: pd.DataFrame, *, fit: bool = False) -> np.ndarray:
        columns: list[np.ndarray] = []
        if fit:
            self.feature_means_.clear()
            self.feature_scales_.clear()
        for left, right, name in COVARIATE_PAIRS:
            raw = self._edge_values(rows, left, right, name)
            if fit:
                mean = float(np.nanmean(raw)) if np.isfinite(raw).any() else 0.0
                scale = float(np.nanstd(raw)) if np.isfinite(raw).any() else 1.0
                self.feature_means_[name] = mean
                self.feature_scales_[name] = scale if scale > 1e-9 else 1.0
            mean = self.feature_means_.get(name, 0.0)
            scale = self.feature_scales_.get(name, 1.0)
            columns.append(np.nan_to_num((raw - mean) / scale, nan=0.0))
        if not columns:
            return np.empty((len(rows), 0))
        return np.column_stack(columns)

    @staticmethod
    def _edge_values(rows: pd.DataFrame, left: str, right: str, name: str) -> np.ndarray:
        if left in rows.columns and right in rows.columns:
            left_values = pd.to_numeric(rows[left], errors="coerce")
            right_values = pd.to_numeric(rows[right], errors="coerce")
            if name in {"fifa_rank_inverse", "recent_goals_against_inverse"}:
                return (right_values - left_values).to_numpy(dtype=float)
            return (left_values - right_values).to_numpy(dtype=float)
        return np.zeros(len(rows), dtype=float)

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict positive expected goals for a fixture."""
        if not self.fitted_:
            raise RuntimeError("Model must be fitted before prediction")
        attack_a = self.attack_.get(str(team_a), 1.0)
        attack_b = self.attack_.get(str(team_b), 1.0)
        defense_a = self.defense_.get(str(team_a), 1.0)
        defense_b = self.defense_.get(str(team_b), 1.0)
        site = 1.0 if neutral_site else self.home_advantage
        base_a = max(self.global_goal_mean_ * attack_a * defense_b * site, self.min_rate)
        base_b = max(self.global_goal_mean_ * attack_b * defense_a, self.min_rate)
        edge = self._context_log_edge(context)
        if self.use_squad_quality_features:
            edge += self._squad_prior_edge(context)
        return max(base_a * math.exp(edge), self.min_rate), max(base_b * math.exp(-edge), self.min_rate)

    def _context_log_edge(self, context: pd.Series | dict[str, Any] | None) -> float:
        if context is None or not self.coefficients_:
            return 0.0
        row = pd.DataFrame([context.to_dict() if isinstance(context, pd.Series) else dict(context)])
        x = self._design_matrix(row, fit=False)
        if x.size == 0:
            return 0.0
        coef = np.asarray([self.coefficients_.get(name, 0.0) for _, _, name in COVARIATE_PAIRS], dtype=float)
        return float(np.clip(x[0] @ coef, -self.max_log_adjustment, self.max_log_adjustment))

    def _squad_prior_edge(self, context: pd.Series | dict[str, Any] | None) -> float:
        if context is None:
            return 0.0
        values = context.to_dict() if isinstance(context, pd.Series) else dict(context)
        raw = (
            0.40 * _numeric_context(values, "squad_quality_diff")
            + 0.20 * _numeric_context(values, "squad_depth_diff")
            + 0.15 * _numeric_context(values, "squad_experience_diff")
            + 0.10 * _numeric_context(values, "squad_age_balance_diff")
            + 0.10 * _numeric_context(values, "squad_prior_diff")
            + 0.05 * (_numeric_context(values, "elo_rating_diff") / 200.0)
            - 0.05 * (_numeric_context(values, "fifa_rank_diff") / 25.0)
        )
        edge = raw * float(self.squad_quality_weight) * float(self.squad_prior_shrinkage)
        return float(np.clip(edge, -self.squad_prior_max_log_edge, self.squad_prior_max_log_edge))

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized 1X2 probabilities."""
        lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        goals = np.arange(0, self.max_goals + 1)
        p_a = _poisson_pmf(goals, lambda_a)
        p_b = _poisson_pmf(goals, lambda_b)
        matrix = np.outer(p_a, p_b)
        p_draw = float(np.trace(matrix))
        p_team_a_win = float(np.tril(matrix, k=-1).sum())
        p_team_b_win = float(np.triu(matrix, k=1).sum())
        total = p_team_a_win + p_draw + p_team_b_win
        if total <= 0:
            return {"team_a_win": 1 / 3, "draw": 1 / 3, "team_b_win": 1 / 3}
        return {"team_a_win": p_team_a_win / total, "draw": p_draw / total, "team_b_win": p_team_b_win / total}

    def predict_fixture_rows(self, fixtures: pd.DataFrame) -> pd.DataFrame:
        """Predict fixture lambdas/probabilities for replay fixtures."""
        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", True))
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
                    "model_name": self.model_name,
                    "model_variant": self.model_variant,
                }
            )
        return pd.DataFrame(rows)


def _numeric_context(context: dict[str, Any], name: str) -> float:
    value = context.get(name)
    if value is None or pd.isna(value):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
