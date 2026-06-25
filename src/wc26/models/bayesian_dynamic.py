"""Dynamic Bayesian team-strength model for Sprint 4."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from wc26.features.time_index import add_time_period_index
from wc26.features.time_index import normalize_time_frequency
from wc26.models.baseline import _poisson_pmf
from wc26.simulation.posterior import validate_posterior_score_rate_draws
from wc26.utils.ids import canonical_fixture_id
from wc26.utils.parsing import parse_bool


def _require_pymc() -> Any:
    try:
        import pymc as pm
    except ImportError as exc:
        raise ImportError(
            "DynamicBayesianTeamModel requires optional Bayesian dependencies. "
            "Install them with `pip install -r requirements-bayes.txt`."
        ) from exc
    return pm


def _require_arviz() -> Any:
    try:
        import arviz as az
    except ImportError as exc:
        raise ImportError(
            "DynamicBayesianTeamModel summaries require ArviZ. "
            "Install optional dependencies with `pip install -r requirements-bayes.txt`."
        ) from exc
    return az


@dataclass
class DynamicBayesianTeamModel:
    """Dynamic Bayesian Poisson model with time-indexed team states."""

    draws: int = 30
    tune: int = 30
    chains: int = 1
    target_accept: float = 0.9
    random_seed: int = 42
    time_frequency: str = "monthly"
    random_walk_sigma_prior: float = 0.25
    covariate_beta_prior_sigma: float = 0.3
    event_covariates_enabled: bool = True
    max_goals: int = 10
    min_rate: float = 0.05
    keep_inference_data: bool = False
    model_name: str = "dynamic_bayesian_team_model"
    teams_: list[str] = field(default_factory=list, init=False)
    periods_: list[str] = field(default_factory=list, init=False)
    team_to_idx_: dict[str, int] = field(default_factory=dict, init=False)
    period_to_idx_: dict[str, int] = field(default_factory=dict, init=False)
    covariate_columns_: list[str] = field(default_factory=list, init=False)
    covariate_means_: dict[str, float] = field(default_factory=dict, init=False)
    covariate_scales_: dict[str, float] = field(default_factory=dict, init=False)
    global_goal_mean_: float = field(default=1.2, init=False)
    posterior_summary_: pd.DataFrame | None = field(default=None, init=False)
    _posterior_samples: dict[str, np.ndarray] = field(default_factory=dict, init=False)
    _fitted_matches: pd.DataFrame | None = field(default=None, init=False, repr=False)
    _idata: Any = field(default=None, init=False, repr=False)
    _fitted: bool = field(default=False, init=False)

    def fit(self, matches: pd.DataFrame) -> "DynamicBayesianTeamModel":
        """Fit dynamic attack/defense states from dated scored matches."""
        required = {"date", "team_a", "team_b", "goals_a", "goals_b"}
        missing = required - set(matches.columns)
        if missing:
            raise ValueError(f"Missing columns for dynamic Bayesian fit: {sorted(missing)}")

        clean = matches.dropna(subset=["goals_a", "goals_b"]).copy()
        if clean.empty:
            raise ValueError("Cannot fit dynamic Bayesian model on empty scored match data")
        pm = _require_pymc()
        az = _require_arviz()
        clean = add_time_period_index(clean, freq=self.time_frequency).sort_values("date").reset_index(drop=True)
        self._fitted_matches = clean.copy()
        self.teams_ = sorted(set(clean["team_a"].astype(str)).union(set(clean["team_b"].astype(str))))
        self.periods_ = [str(period) for period in sorted(clean["time_period"].unique())]
        self.team_to_idx_ = {team: idx for idx, team in enumerate(self.teams_)}
        self.period_to_idx_ = {period: idx for idx, period in enumerate(self.periods_)}

        team_a_idx = clean["team_a"].astype(str).map(self.team_to_idx_).to_numpy(dtype=int)
        team_b_idx = clean["team_b"].astype(str).map(self.team_to_idx_).to_numpy(dtype=int)
        period_idx = clean["time_period"].map(self.period_to_idx_).to_numpy(dtype=int)
        goals_a = pd.to_numeric(clean["goals_a"], errors="raise").to_numpy(dtype=int)
        goals_b = pd.to_numeric(clean["goals_b"], errors="raise").to_numpy(dtype=int)
        self.global_goal_mean_ = max(float(np.mean(np.concatenate([goals_a, goals_b]))), self.min_rate)
        neutral_values = clean["neutral_site"] if "neutral_site" in clean.columns else pd.Series([True] * len(clean))
        home_indicator = np.array([0.0 if parse_bool(value) else 1.0 for value in neutral_values])
        x_matrix = self._fit_covariates(clean)

        with pm.Model() as model:
            intercept = pm.Normal("intercept", mu=math.log(self.global_goal_mean_), sigma=1.0)
            attack_sigma = pm.HalfNormal("attack_sigma", sigma=self.random_walk_sigma_prior)
            defense_sigma = pm.HalfNormal("defense_sigma", sigma=self.random_walk_sigma_prior)
            attack_raw = pm.GaussianRandomWalk(
                "attack_raw",
                sigma=attack_sigma,
                init_dist=pm.Normal.dist(mu=0.0, sigma=0.5),
                shape=(len(self.periods_), len(self.teams_)),
            )
            defense_raw = pm.GaussianRandomWalk(
                "defense_raw",
                sigma=defense_sigma,
                init_dist=pm.Normal.dist(mu=0.0, sigma=0.5),
                shape=(len(self.periods_), len(self.teams_)),
            )
            attack = pm.Deterministic("attack", attack_raw - attack_raw.mean(axis=1, keepdims=True))
            defense = pm.Deterministic("defense", defense_raw - defense_raw.mean(axis=1, keepdims=True))
            home_advantage = pm.Normal("home_advantage", mu=0.0, sigma=0.4)
            if x_matrix.shape[1] > 0:
                beta = pm.Normal("beta", mu=0.0, sigma=self.covariate_beta_prior_sigma, shape=x_matrix.shape[1])
                covariate_edge = pm.math.dot(x_matrix, beta)
            else:
                covariate_edge = 0.0

            log_lambda_a = (
                intercept
                + attack[period_idx, team_a_idx]
                - defense[period_idx, team_b_idx]
                + home_advantage * home_indicator
                + covariate_edge
            )
            log_lambda_b = (
                intercept
                + attack[period_idx, team_b_idx]
                - defense[period_idx, team_a_idx]
                - covariate_edge
            )
            pm.Poisson("goals_a", mu=pm.math.exp(log_lambda_a), observed=goals_a)
            pm.Poisson("goals_b", mu=pm.math.exp(log_lambda_b), observed=goals_b)
            idata = pm.sample(
                draws=self.draws,
                tune=self.tune,
                chains=self.chains,
                target_accept=self.target_accept,
                random_seed=self.random_seed,
                progressbar=False,
                return_inferencedata=True,
            )

        self._idata = idata if self.keep_inference_data else None
        self._posterior_samples = self._extract_posterior_samples(idata)
        self.posterior_summary_ = az.summary(
            idata,
            var_names=["intercept", "home_advantage", "attack_sigma", "defense_sigma"],
            kind="stats",
        )
        self._fitted = True
        return self

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict posterior-mean expected goals for an ordered fixture."""
        lambda_a, lambda_b = self._draw_rates_for_fixture(team_a, team_b, neutral_site=neutral_site, context=context)
        return float(lambda_a.mean()), float(lambda_b.mean())

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
        posterior_average: bool = True,
    ) -> dict[str, float]:
        """Return outcome probabilities, averaging over posterior draws by default."""
        if not posterior_average:
            lambda_a, lambda_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
            return self._outcome_probs_from_rates(lambda_a, lambda_b)

        lambda_a_draws, lambda_b_draws = self._draw_rates_for_fixture(
            team_a,
            team_b,
            neutral_site=neutral_site,
            context=context,
        )
        probs = [self._outcome_probs_from_rates(float(a), float(b)) for a, b in zip(lambda_a_draws, lambda_b_draws)]
        return {
            "team_a_win": float(np.mean([p["team_a_win"] for p in probs])),
            "draw": float(np.mean([p["draw"] for p in probs])),
            "team_b_win": float(np.mean([p["team_b_win"] for p in probs])),
        }

    def predict_match_outcome_probs_posterior(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Explicit posterior-averaged outcome probability method."""
        return self.predict_match_outcome_probs(
            team_a,
            team_b,
            neutral_site=neutral_site,
            context=context,
            posterior_average=True,
        )

    def sample_score_rates(
        self,
        fixtures: pd.DataFrame,
        n_draws: int,
        random_seed: int | None = None,
    ) -> pd.DataFrame:
        """Sample posterior score-rate draws for fixture rows."""
        if n_draws <= 0:
            raise ValueError("n_draws must be positive")
        self._check_fitted()
        required = {"team_a", "team_b"}
        missing = required - set(fixtures.columns)
        if missing:
            raise ValueError(f"Missing fixture columns for posterior draws: {sorted(missing)}")

        rng = np.random.default_rng(self.random_seed if random_seed is None else random_seed)
        sample_count = len(self._posterior_samples["intercept"])
        selected = rng.choice(np.arange(sample_count), size=n_draws, replace=True)
        rows: list[dict[str, object]] = []
        for fixture_idx, fixture in enumerate(fixtures.itertuples(index=False)):
            context = pd.Series(fixture._asdict())
            fixture_id = context.get("fixture_id")
            if fixture_id is None or pd.isna(fixture_id) or not str(fixture_id).strip():
                fixture_id = self._fallback_fixture_id(context, fixture_idx)
            neutral_site = parse_bool(context.get("neutral_site", False))
            lambda_a, lambda_b = self._draw_rates_for_fixture(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
            for draw_id, sample_idx in enumerate(selected):
                rows.append(
                    {
                        "fixture_id": str(fixture_id),
                        "draw_id": draw_id,
                        "lambda_a": float(lambda_a[sample_idx]),
                        "lambda_b": float(lambda_b[sample_idx]),
                    }
                )
        return validate_posterior_score_rate_draws(pd.DataFrame(rows))

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("DynamicBayesianTeamModel must be fitted before prediction")

    def _outcome_probs_from_rates(self, lambda_a: float, lambda_b: float) -> dict[str, float]:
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
        return {
            "team_a_win": p_team_a_win / total,
            "draw": p_draw / total,
            "team_b_win": p_team_b_win / total,
        }

    def _fit_covariates(self, matches: pd.DataFrame) -> np.ndarray:
        raw = self._raw_covariates(matches)
        self.covariate_columns_ = list(raw.columns)
        if raw.empty:
            return np.empty((len(matches), 0))
        standardized = pd.DataFrame(index=raw.index)
        for col in raw.columns:
            values = pd.to_numeric(raw[col], errors="coerce").fillna(0.0)
            mean = float(values.mean())
            scale = float(values.std(ddof=0))
            if scale <= 0 or math.isnan(scale):
                scale = 1.0
            self.covariate_means_[col] = mean
            self.covariate_scales_[col] = scale
            standardized[col] = (values - mean) / scale
        return standardized.to_numpy(dtype=float)

    def _raw_covariates(self, frame: pd.DataFrame) -> pd.DataFrame:
        covariates: dict[str, pd.Series] = {}
        if "rating_diff" in frame.columns:
            covariates["rating_diff"] = pd.to_numeric(frame["rating_diff"], errors="coerce")
        if self.event_covariates_enabled:
            for col in (
                "xg_diff_a_minus_b",
                "shot_volume_diff_a_minus_b",
                "tempo_diff_a_minus_b",
                "event_coverage_diff_a_minus_b",
            ):
                if col in frame.columns:
                    covariates[col] = pd.to_numeric(frame[col], errors="coerce")
        if {"rolling_goals_for_a", "rolling_goals_for_b"}.issubset(frame.columns):
            covariates["rolling_attack_edge"] = (
                pd.to_numeric(frame["rolling_goals_for_a"], errors="coerce")
                - pd.to_numeric(frame["rolling_goals_for_b"], errors="coerce")
            )
        if {"rolling_goals_against_a", "rolling_goals_against_b"}.issubset(frame.columns):
            covariates["rolling_defense_edge"] = (
                pd.to_numeric(frame["rolling_goals_against_b"], errors="coerce")
                - pd.to_numeric(frame["rolling_goals_against_a"], errors="coerce")
            )
        if {"opp_adjusted_attack_a", "opp_adjusted_attack_b"}.issubset(frame.columns):
            covariates["opp_adjusted_attack_edge"] = (
                pd.to_numeric(frame["opp_adjusted_attack_a"], errors="coerce")
                - pd.to_numeric(frame["opp_adjusted_attack_b"], errors="coerce")
            )
        if {"opp_adjusted_defense_a", "opp_adjusted_defense_b"}.issubset(frame.columns):
            covariates["opp_adjusted_defense_edge"] = (
                pd.to_numeric(frame["opp_adjusted_defense_a"], errors="coerce")
                - pd.to_numeric(frame["opp_adjusted_defense_b"], errors="coerce")
            )
        return pd.DataFrame(covariates, index=frame.index)

    def _covariate_vector(self, context: pd.Series | dict[str, Any] | None) -> np.ndarray:
        if not self.covariate_columns_:
            return np.empty(0)
        context_frame = pd.DataFrame([dict(context) if context is not None else {}])
        raw = self._raw_covariates(context_frame)
        values: list[float] = []
        for col in self.covariate_columns_:
            value = float(raw[col].iloc[0]) if col in raw.columns and not pd.isna(raw[col].iloc[0]) else 0.0
            values.append((value - self.covariate_means_.get(col, 0.0)) / self.covariate_scales_.get(col, 1.0))
        return np.asarray(values, dtype=float)

    def _extract_posterior_samples(self, idata: Any) -> dict[str, np.ndarray]:
        posterior = idata.posterior

        def flat(name: str) -> np.ndarray:
            return np.asarray(posterior[name].values).reshape(-1)

        samples = {
            "intercept": flat("intercept"),
            "home_advantage": flat("home_advantage"),
            "attack": np.asarray(posterior["attack"].values).reshape(-1, len(self.periods_), len(self.teams_)),
            "defense": np.asarray(posterior["defense"].values).reshape(-1, len(self.periods_), len(self.teams_)),
        }
        if "beta" in posterior:
            samples["beta"] = np.asarray(posterior["beta"].values).reshape(-1, len(self.covariate_columns_))
        else:
            samples["beta"] = np.empty((len(samples["intercept"]), 0))
        return samples

    def _draw_rates_for_fixture(
        self,
        team_a: str,
        team_b: str,
        *,
        neutral_site: bool,
        context: pd.Series | dict[str, Any] | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        self._check_fitted()
        sample_count = len(self._posterior_samples["intercept"])
        period_idx = self._resolve_period_index(context)
        attack_a = self._team_effect("attack", team_a, period_idx, sample_count)
        attack_b = self._team_effect("attack", team_b, period_idx, sample_count)
        defense_a = self._team_effect("defense", team_a, period_idx, sample_count)
        defense_b = self._team_effect("defense", team_b, period_idx, sample_count)
        home_indicator = 0.0 if neutral_site else 1.0
        covariates = self._covariate_vector(context)
        edge = self._posterior_samples["beta"].dot(covariates) if covariates.size else 0.0
        log_lambda_a = (
            self._posterior_samples["intercept"]
            + attack_a
            - defense_b
            + self._posterior_samples["home_advantage"] * home_indicator
            + edge
        )
        log_lambda_b = self._posterior_samples["intercept"] + attack_b - defense_a - edge
        lambda_a = np.maximum(np.exp(np.clip(log_lambda_a, -8.0, 5.0)), self.min_rate)
        lambda_b = np.maximum(np.exp(np.clip(log_lambda_b, -8.0, 5.0)), self.min_rate)
        return lambda_a, lambda_b

    def _resolve_period_index(self, context: pd.Series | dict[str, Any] | None) -> int:
        if context is None:
            return len(self.periods_) - 1
        data = context if isinstance(context, pd.Series) else pd.Series(context)
        if "time_period_index" in data.index and not pd.isna(data["time_period_index"]):
            return min(max(int(data["time_period_index"]), 0), len(self.periods_) - 1)
        if "time_period" in data.index and not pd.isna(data["time_period"]):
            period = str(data["time_period"])
            if period in self.period_to_idx_:
                return self.period_to_idx_[period]
        date_value = data.get("as_of_date", data.get("date"))
        if date_value is not None and not pd.isna(date_value):
            period = str(pd.to_datetime(date_value).to_period(normalize_time_frequency(self.time_frequency)))
            eligible = [idx for label, idx in self.period_to_idx_.items() if label <= period]
            if eligible:
                return max(eligible)
        return len(self.periods_) - 1

    def _team_effect(self, effect_name: str, team: str, period_idx: int, sample_count: int) -> np.ndarray:
        idx = self.team_to_idx_.get(team)
        if idx is None:
            return np.zeros(sample_count)
        return self._posterior_samples[effect_name][:, period_idx, idx]

    def _fallback_fixture_id(self, fixture: pd.Series, fallback_index: int) -> str:
        return canonical_fixture_id(
            fixture_date=fixture.get("date", fallback_index),
            stage=fixture.get("stage", "unknown"),
            team_a=fixture.get("team_a"),
            team_b=fixture.get("team_b"),
            match_no=fixture.get("match_no", fallback_index),
            group=fixture.get("group"),
        )
