"""Regularized fitted Poisson strength model."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.baseline import _poisson_pmf
from wc26.features.team_snapshots import context_for_team_pair, latest_team_snapshots
from wc26.utils.parsing import parse_bool


FORBIDDEN_FEATURE_TERMS = ("odds", "bookmaker", "betting", "market", "implied")

DEFAULT_COVARIATE_ALLOWLIST: tuple[str, ...] = (
    "rating_diff",
    "rating_rank_diff",
    "elo_rating_diff",
    "fifa_rank_diff",
    "fifa_points_diff",
    "rolling_goals_for_diff",
    "rolling_goals_against_diff",
    "rolling_goal_diff",
    "xg_diff_a_minus_b",
    "shot_volume_diff",
    "shots_diff_a_minus_b",
    "tempo_diff",
    "event_coverage_diff",
    "data_coverage_diff",
    "host_diff",
)

DIRECT_COVARIATE_DIRECTIONS: dict[str, float] = {
    "rating_diff": 1.0,
    "elo_rating_diff": 1.0,
    "fifa_points_diff": 1.0,
    "rolling_goals_for_diff": 1.0,
    "rolling_goal_diff": 1.0,
    "xg_diff_a_minus_b": 1.0,
    "xg_for_diff": 1.0,
    "shot_volume_diff": 1.0,
    "shots_diff_a_minus_b": 1.0,
    "tempo_diff": 1.0,
    "event_coverage_diff": 1.0,
    "data_coverage_diff": 1.0,
    "host_diff": 1.0,
    "rating_rank_diff": -1.0,
    "fifa_rank_diff": -1.0,
    "rolling_goals_against_diff": -1.0,
    "xg_against_diff": -1.0,
}

EXPECTED_COEFFICIENT_SIGNS: dict[str, int] = {
    name: 1 for name in DIRECT_COVARIATE_DIRECTIONS
}

PAIR_COVARIATES: tuple[tuple[str, str, str, float], ...] = (
    ("team_a_rating", "team_b_rating", "rating_diff", 1.0),
    ("team_a_rating_rank", "team_b_rating_rank", "rating_rank_diff", -1.0),
    ("team_a_elo_rating", "team_b_elo_rating", "elo_rating_diff", 1.0),
    ("team_a_fifa_rank", "team_b_fifa_rank", "fifa_rank_diff", -1.0),
    ("team_a_fifa_points", "team_b_fifa_points", "fifa_points_diff", 1.0),
    ("rolling_goals_for_a", "rolling_goals_for_b", "rolling_goals_for_diff", 1.0),
    ("rolling_goals_against_a", "rolling_goals_against_b", "rolling_goals_against_diff", -1.0),
    ("rolling_goal_diff_a", "rolling_goal_diff_b", "rolling_goal_diff", 1.0),
    ("team_a_xg_for", "team_b_xg_for", "xg_for_diff", 1.0),
    ("team_a_xg_against", "team_b_xg_against", "xg_against_diff", -1.0),
    ("team_a_shots_for", "team_b_shots_for", "shot_volume_diff", 1.0),
    ("team_a_tempo", "team_b_tempo", "tempo_diff", 1.0),
    ("team_a_event_coverage", "team_b_event_coverage", "event_coverage_diff", 1.0),
    ("team_a_data_coverage_score", "team_b_data_coverage_score", "data_coverage_diff", 1.0),
    ("host_team_a", "host_team_b", "host_diff", 1.0),
)


@dataclass
class RegularizedPoissonStrengthModel:
    """Opponent-adjusted Poisson GLM with shrunk team attack and defense.

    The model builds one scoring observation per team per match, then fits
    ``log(lambda) = intercept + attack_team - defense_opponent + context``.
    Team and covariate effects are L2-regularized, so unseen and low-data teams
    shrink toward the global average instead of inheriting raw goal averages.
    """

    team_regularization: float = 8.0
    covariate_regularization: float = 12.0
    home_regularization: float = 20.0
    max_iter: int = 300
    learning_rate: float = 0.05
    tolerance: float = 1e-7
    min_rate: float = 0.15
    max_rate: float = 6.0
    max_goals: int = 10
    covariate_allowlist: tuple[str, ...] | list[str] | None = None
    model_name: str = "regularized_poisson_strength"
    model_variant: str = "regularized_poisson_v1"
    teams_: list[str] = field(default_factory=list, init=False)
    team_index_: dict[str, int] = field(default_factory=dict, init=False)
    intercept_: float = field(default=math.log(1.2), init=False)
    home_advantage_: float = field(default=0.0, init=False)
    attack_: dict[str, float] = field(default_factory=dict, init=False)
    defense_: dict[str, float] = field(default_factory=dict, init=False)
    coefficients_: dict[str, float] = field(default_factory=dict, init=False)
    feature_means_: dict[str, float] = field(default_factory=dict, init=False)
    feature_scales_: dict[str, float] = field(default_factory=dict, init=False)
    team_snapshots_: pd.DataFrame = field(default_factory=pd.DataFrame, init=False)
    fitted_: bool = field(default=False, init=False)

    def fit(self, matches: pd.DataFrame, sample_weight: pd.Series | np.ndarray | None = None) -> "RegularizedPoissonStrengthModel":
        """Fit the penalized Poisson likelihood from scored historical matches."""
        required = {"team_a", "team_b", "goals_a", "goals_b"}
        missing = required - set(matches.columns)
        if missing:
            raise ValueError(f"Missing columns for regularized Poisson fit: {sorted(missing)}")
        clean = matches.dropna(subset=["team_a", "team_b", "goals_a", "goals_b"]).copy()
        if clean.empty:
            raise ValueError("Cannot fit regularized Poisson strength model on empty data")
        if sample_weight is None and "sample_weight" in clean.columns:
            sample_weight = clean["sample_weight"]

        long = self._build_long_frame(clean, fit=True)
        y = pd.to_numeric(long["goals"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
        team_idx = long["team_idx"].to_numpy(dtype=int)
        opp_idx = long["opp_idx"].to_numpy(dtype=int)
        home = long["home_context"].to_numpy(dtype=float)
        x = self._standardized_features(long, fit=True)
        weights = self._long_sample_weights(clean, long, sample_weight)

        params = self._optimize(y, team_idx, opp_idx, home, x, weights)
        self._store_params(params, x.shape[1])
        self.fitted_ = True
        return self

    def set_team_feature_snapshots(self, *frames: pd.DataFrame) -> "RegularizedPoissonStrengthModel":
        """Store team-level features used to hydrate dynamic knockout contexts."""
        self.team_snapshots_ = latest_team_snapshots(*frames)
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals for an ordered fixture."""
        if not self.fitted_:
            raise RuntimeError("Model must be fitted before prediction")
        row = self._context_row(team_a, team_b, neutral_site=neutral_site, context=context)
        long = self._build_long_frame(row, fit=False)
        x = self._standardized_features(long, fit=False)
        lambdas = self._predict_long(long, x)
        return float(lambdas[0]), float(lambdas[1])

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return normalized team-a win, draw, and team-b win probabilities."""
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
        """Predict rates and outcome probabilities for fixture rows."""
        rows: list[dict[str, Any]] = []
        for fixture in fixtures.itertuples(index=False):
            context = pd.Series(fixture._asdict())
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

    def _active_allowlist(self) -> tuple[str, ...]:
        raw = self.covariate_allowlist if self.covariate_allowlist is not None else DEFAULT_COVARIATE_ALLOWLIST
        return tuple(name for name in raw if not _is_forbidden_feature(str(name)))

    def _build_long_frame(self, matches: pd.DataFrame, *, fit: bool) -> pd.DataFrame:
        if fit:
            self.teams_ = sorted(set(matches["team_a"].astype(str)).union(matches["team_b"].astype(str)))
            self.team_index_ = {team: idx for idx, team in enumerate(self.teams_)}
        records: list[dict[str, Any]] = []
        for row in matches.itertuples(index=False):
            values = row._asdict()
            a = str(values["team_a"])
            b = str(values["team_b"])
            neutral = parse_bool(values.get("neutral_site", True))
            records.append(self._long_record(values, a, b, float(values.get("goals_a", 0.0)), neutral, side=1))
            records.append(self._long_record(values, b, a, float(values.get("goals_b", 0.0)), neutral, side=-1))
        return pd.DataFrame(records)

    def _long_record(
        self,
        values: dict[str, Any],
        team: str,
        opponent: str,
        goals: float,
        neutral_site: bool,
        *,
        side: int,
    ) -> dict[str, Any]:
        record = {
            "team": team,
            "opponent": opponent,
            "team_idx": self.team_index_.get(team, -1),
            "opp_idx": self.team_index_.get(opponent, -1),
            "goals": goals,
            "home_context": 0.0 if neutral_site else float(side == (-1 if parse_bool(values.get("host_team_b", False)) else 1)),
        }
        for name in self._active_allowlist():
            record[name] = self._covariate_value(values, name, side)
        return record

    def _covariate_value(self, values: dict[str, Any], name: str, side: int) -> float:
        if _is_forbidden_feature(name):
            return 0.0
        if name in values:
            return side * DIRECT_COVARIATE_DIRECTIONS.get(name, 1.0) * _numeric(values.get(name))
        for left, right, pair_name, direction in PAIR_COVARIATES:
            if name != pair_name:
                continue
            return side * direction * (_numeric(values.get(left)) - _numeric(values.get(right)))
        return 0.0

    def coefficient_diagnostics(self) -> pd.DataFrame:
        """Return learned covariate coefficients with expected sign warnings."""
        rows: list[dict[str, Any]] = []
        for feature, coefficient in self.coefficients_.items():
            expected = EXPECTED_COEFFICIENT_SIGNS.get(feature)
            warning = ""
            if expected is not None:
                if coefficient * expected < -1e-6:
                    warning = "unexpected_negative_edge"
                interpretation = "positive coefficient should favor team_a after direction normalization"
            else:
                interpretation = "no expected sign configured"
            rows.append(
                {
                    "feature": feature,
                    "coefficient": float(coefficient),
                    "expected_sign": expected if expected is not None else "",
                    "sign_warning": warning,
                    "interpretation": interpretation,
                }
            )
        return pd.DataFrame(rows, columns=["feature", "coefficient", "expected_sign", "sign_warning", "interpretation"])

    def _standardized_features(self, long: pd.DataFrame, *, fit: bool) -> np.ndarray:
        names = self._active_allowlist()
        if fit:
            self.feature_means_.clear()
            self.feature_scales_.clear()
        columns: list[np.ndarray] = []
        kept_names: list[str] = []
        for name in names:
            raw = pd.to_numeric(long.get(name, 0.0), errors="coerce").to_numpy(dtype=float)
            finite = raw[np.isfinite(raw)]
            if fit:
                mean = float(finite.mean()) if len(finite) else 0.0
                scale = float(finite.std()) if len(finite) else 1.0
                if scale <= 1e-9:
                    continue
                self.feature_means_[name] = mean
                self.feature_scales_[name] = scale
            if name not in self.feature_scales_:
                continue
            columns.append(np.nan_to_num((raw - self.feature_means_[name]) / self.feature_scales_[name], nan=0.0))
            kept_names.append(name)
        if fit:
            self.coefficients_ = {name: 0.0 for name in kept_names}
        if not columns:
            return np.empty((len(long), 0))
        return np.column_stack(columns)

    def _optimize(
        self,
        y: np.ndarray,
        team_idx: np.ndarray,
        opp_idx: np.ndarray,
        home: np.ndarray,
        x: np.ndarray,
        sample_weight: np.ndarray,
    ) -> np.ndarray:
        n_teams = len(self.teams_)
        n_features = x.shape[1]
        params = np.zeros(1 + 2 * n_teams + 1 + n_features, dtype=float)
        params[0] = math.log(max(float(np.mean(y)), self.min_rate))
        try:
            from scipy.optimize import minimize

            result = minimize(
                lambda p: self._loss_and_grad(p, y, team_idx, opp_idx, home, x, sample_weight)[0],
                params,
                jac=lambda p: self._loss_and_grad(p, y, team_idx, opp_idx, home, x, sample_weight)[1],
                method="L-BFGS-B",
                options={"maxiter": int(self.max_iter), "ftol": float(self.tolerance)},
            )
            if result.success or np.isfinite(result.fun):
                return np.asarray(result.x, dtype=float)
        except Exception:
            pass
        return self._gradient_descent(params, y, team_idx, opp_idx, home, x, sample_weight)

    def _gradient_descent(
        self,
        params: np.ndarray,
        y: np.ndarray,
        team_idx: np.ndarray,
        opp_idx: np.ndarray,
        home: np.ndarray,
        x: np.ndarray,
        sample_weight: np.ndarray,
    ) -> np.ndarray:
        step = float(self.learning_rate)
        last_loss = math.inf
        for _ in range(int(self.max_iter)):
            loss, grad = self._loss_and_grad(params, y, team_idx, opp_idx, home, x, sample_weight)
            grad_norm = max(float(np.linalg.norm(grad)), 1.0)
            candidate = params - step * grad / grad_norm
            candidate_loss, _ = self._loss_and_grad(candidate, y, team_idx, opp_idx, home, x, sample_weight)
            if candidate_loss <= loss:
                params = candidate
                if abs(last_loss - candidate_loss) < self.tolerance:
                    break
                last_loss = candidate_loss
                step *= 1.05
            else:
                step *= 0.5
        return params

    def _loss_and_grad(
        self,
        params: np.ndarray,
        y: np.ndarray,
        team_idx: np.ndarray,
        opp_idx: np.ndarray,
        home: np.ndarray,
        x: np.ndarray,
        sample_weight: np.ndarray,
    ) -> tuple[float, np.ndarray]:
        n_teams = len(self.teams_)
        intercept = params[0]
        attack = params[1 : 1 + n_teams]
        defense = params[1 + n_teams : 1 + 2 * n_teams]
        home_coef = params[1 + 2 * n_teams]
        beta = params[2 + 2 * n_teams :]
        eta = intercept + home_coef * home
        seen_team = team_idx >= 0
        seen_opp = opp_idx >= 0
        eta = eta.copy()
        eta[seen_team] += attack[team_idx[seen_team]]
        eta[seen_opp] -= defense[opp_idx[seen_opp]]
        if x.size:
            eta += x @ beta
        eta = np.clip(eta, math.log(self.min_rate), math.log(self.max_rate))
        mu = np.exp(eta)
        weight = np.asarray(sample_weight, dtype=float)
        weight = np.where(np.isfinite(weight) & (weight > 0), weight, 0.0)
        scale = max(float(weight.sum()), 1.0)
        loss = float(np.sum(weight * (mu - y * eta)) / scale)
        team_penalty = 0.5 * float(self.team_regularization) * (float(attack @ attack) + float(defense @ defense))
        cov_penalty = 0.5 * float(self.covariate_regularization) * float(beta @ beta)
        home_penalty = 0.5 * float(self.home_regularization) * home_coef * home_coef
        loss += (team_penalty + cov_penalty + home_penalty) / scale

        residual = weight * (mu - y) / scale
        grad = np.zeros_like(params)
        grad[0] = float(residual.sum())
        np.add.at(grad[1 : 1 + n_teams], team_idx[seen_team], residual[seen_team])
        np.add.at(grad[1 + n_teams : 1 + 2 * n_teams], opp_idx[seen_opp], -residual[seen_opp])
        grad[1 + 2 * n_teams] = float(residual @ home)
        if x.size:
            grad[2 + 2 * n_teams :] = x.T @ residual
        grad[1 : 1 + n_teams] += float(self.team_regularization) * attack / scale
        grad[1 + n_teams : 1 + 2 * n_teams] += float(self.team_regularization) * defense / scale
        grad[1 + 2 * n_teams] += float(self.home_regularization) * home_coef / scale
        if len(beta):
            grad[2 + 2 * n_teams :] += float(self.covariate_regularization) * beta / scale
        return loss, grad

    def _long_sample_weights(
        self,
        clean: pd.DataFrame,
        long: pd.DataFrame,
        sample_weight: pd.Series | np.ndarray | None,
    ) -> np.ndarray:
        if sample_weight is None:
            base = np.ones(len(clean), dtype=float)
        else:
            if isinstance(sample_weight, pd.Series):
                aligned = sample_weight.reindex(clean.index)
                base = pd.to_numeric(aligned, errors="coerce").fillna(1.0).to_numpy(dtype=float)
            else:
                base = np.asarray(sample_weight, dtype=float)
                if len(base) != len(clean):
                    raise ValueError("sample_weight length must match fitted match rows")
        base = np.where(np.isfinite(base) & (base > 0), base, 0.0)
        return np.repeat(base, 2) if len(long) == 2 * len(base) else np.ones(len(long), dtype=float)

    def _store_params(self, params: np.ndarray, n_features: int) -> None:
        n_teams = len(self.teams_)
        attack = params[1 : 1 + n_teams]
        defense = params[1 + n_teams : 1 + 2 * n_teams]
        attack_mean = float(np.mean(attack)) if len(attack) else 0.0
        defense_mean = float(np.mean(defense)) if len(defense) else 0.0
        attack = attack - attack_mean
        defense = defense - defense_mean
        self.intercept_ = float(params[0]) + attack_mean - defense_mean
        self.home_advantage_ = float(params[1 + 2 * n_teams])
        self.attack_ = {team: float(value) for team, value in zip(self.teams_, attack)}
        self.defense_ = {team: float(value) for team, value in zip(self.teams_, defense)}
        feature_names = list(self.coefficients_.keys())
        beta = params[2 + 2 * n_teams : 2 + 2 * n_teams + n_features]
        self.coefficients_ = {name: float(value) for name, value in zip(feature_names, beta)}

    def _context_row(
        self,
        team_a: str,
        team_b: str,
        *,
        neutral_site: bool,
        context: pd.Series | dict[str, Any] | None,
    ) -> pd.DataFrame:
        values = context.to_dict() if isinstance(context, pd.Series) else dict(context or {})
        values.setdefault("team_a", team_a)
        values.setdefault("team_b", team_b)
        if not self.team_snapshots_.empty:
            hydrated = context_for_team_pair(str(values["team_a"]), str(values["team_b"]), self.team_snapshots_)
            hydrated.update({key: value for key, value in values.items() if value is not None and not pd.isna(value)})
            values = hydrated
        values.setdefault("goals_a", 0.0)
        values.setdefault("goals_b", 0.0)
        values.setdefault("neutral_site", neutral_site)
        return pd.DataFrame([values])

    def _predict_long(self, long: pd.DataFrame, x: np.ndarray) -> np.ndarray:
        eta = np.full(len(long), self.intercept_, dtype=float)
        eta += self.home_advantage_ * long["home_context"].to_numpy(dtype=float)
        for idx, row in enumerate(long.itertuples(index=False)):
            eta[idx] += self.attack_.get(str(row.team), 0.0)
            eta[idx] -= self.defense_.get(str(row.opponent), 0.0)
        if x.size:
            beta = np.asarray([self.coefficients_.get(name, 0.0) for name in self.coefficients_], dtype=float)
            eta += x @ beta
        eta = np.clip(eta, math.log(self.min_rate), math.log(self.max_rate))
        return np.exp(eta)


def _numeric(value: Any) -> float:
    if value is None or pd.isna(value):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _is_forbidden_feature(name: str) -> bool:
    lowered = name.lower()
    return any(term in lowered for term in FORBIDDEN_FEATURE_TERMS)
