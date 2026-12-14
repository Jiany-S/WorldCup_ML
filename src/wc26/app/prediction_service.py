"""High-level prediction service around the canonical World Cup model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from wc26.app.scenario_state import SimulationResult, TournamentScenario
from wc26.app.stage_resume import simulate_tournament_with_known_results
from wc26.data.training_universe import TrainingUniverseConfig
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel
from wc26.models.score_rate_temperature import ScoreRateTemperatureModel
from wc26.models.training_universe_wrapper import TrainingUniverseModelWrapper
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.utils.script_runner import load_csv_frame, load_yaml_config


class PredictionService:
    """Cached app-facing service for fixture and tournament predictions."""

    def __init__(self, config: dict[str, Any], config_path: str | Path) -> None:
        self.config = config
        self.config_path = Path(config_path).resolve()
        self.model_variant = "regularized_poisson_v1"
        self._model: TrainingUniverseModelWrapper | None = None
        self._matches: pd.DataFrame | None = None
        self._fixtures: pd.DataFrame | None = None

    @classmethod
    def load_from_config(cls, config_path: str | Path) -> "PredictionService":
        """Load a service from the final pipeline config and fit lazily."""
        return cls(dict(load_yaml_config(config_path)), config_path)

    @property
    def model(self) -> TrainingUniverseModelWrapper:
        """Return the cached fitted model."""
        if self._model is None:
            self._fit()
        assert self._model is not None
        return self._model

    @property
    def fixtures(self) -> pd.DataFrame:
        """Return validated prediction fixtures from config."""
        if self._fixtures is None:
            inputs = dict(self.config.get("inputs", {}))
            fixture_path = self._resolve(inputs.get("fixture_prediction_input", "data/processed/fixture_prediction_input.csv"))
            fixtures = load_csv_frame(fixture_path)
            fixtures = fixtures.copy()
            if "stage" not in fixtures.columns:
                fixtures["stage"] = "group"
            if "neutral_site" not in fixtures.columns:
                fixtures["neutral_site"] = True
            self._fixtures = ensure_fixture_ids(fixtures)
        return self._fixtures.copy()

    def predict_fixture(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = True,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Predict score rates and 1X2 probabilities for one fixture."""
        ctx = dict(context or {})
        lambda_a, lambda_b = self.model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=ctx)
        probs = self.model.predict_match_outcome_probs(team_a, team_b, neutral_site=neutral_site, context=ctx)
        return {
            "team_a": team_a,
            "team_b": team_b,
            "neutral_site": neutral_site,
            "lambda_a": lambda_a,
            "lambda_b": lambda_b,
            "p_team_a_win": probs["team_a_win"],
            "p_draw": probs["draw"],
            "p_team_b_win": probs["team_b_win"],
            "model_variant": self.model_variant,
        }

    def fixture_predictions(self, scenario: TournamentScenario | None = None) -> pd.DataFrame:
        """Return fixture-level predictions, using score-rate temperature only for scenario simulation."""
        model = self._scenario_model(scenario or TournamentScenario())
        predictions = _predict_fixture_rows(model, self.fixtures, self.model_variant)
        original = self.fixtures.reset_index(drop=True)
        keep_cols = [col for col in original.columns if col not in predictions.columns]
        return pd.concat([original[keep_cols], predictions], axis=1)

    def simulate_tournament(self, scenario: TournamentScenario) -> SimulationResult:
        """Run a full pre-tournament simulation."""
        fixtures = self.fixture_predictions(scenario)
        raw = simulate_tournament(
            fixtures,
            n_sims=scenario.n_sims,
            rng_seed=scenario.random_seed,
            model=self._scenario_model(scenario),
            collect_traces=scenario.collect_path_traces,
            model_variant=scenario.model_variant,
            penalty_strength_alpha=scenario.penalty_strength_alpha,
            penalty_min_probability=scenario.penalty_min_probability,
            penalty_max_probability=scenario.penalty_max_probability,
        )
        return _to_result(raw, fixtures, pd.DataFrame())

    def simulate_from_results(
        self,
        known_results: pd.DataFrame | list[dict[str, Any]],
        scenario: TournamentScenario,
    ) -> SimulationResult:
        """Run a tournament simulation with known actual results locked."""
        fixtures = self.fixture_predictions(scenario)
        raw = simulate_tournament_with_known_results(
            fixtures,
            known_results,
            self._scenario_model(scenario),
            n_sims=scenario.n_sims,
            rng_seed=scenario.random_seed,
            scenario=scenario,
        )
        return _to_result(raw, fixtures, raw.get("locked_results", pd.DataFrame()))

    def _fit(self) -> None:
        inputs = dict(self.config.get("inputs", {}))
        matches = load_csv_frame(self._resolve(inputs.get("match_features", "data/processed/match_features.csv")))
        model_cfg = dict(dict(self.config.get("models", {})).get("regularized_poisson_strength", {}))
        params = _regularized_poisson_strength_params(model_cfg)
        self.model_variant = str(params.get("model_variant", "regularized_poisson_v1"))
        training_cfg = TrainingUniverseConfig.from_mapping(dict(self.config.get("training_universe", {})))
        model = TrainingUniverseModelWrapper(lambda: RegularizedPoissonStrengthModel(**params), training_cfg).fit(matches)
        model.set_team_feature_snapshots(self.fixtures, matches)
        self._matches = matches
        self._model = model

    def _scenario_model(self, scenario: TournamentScenario) -> Any:
        model = self.model
        if float(scenario.score_rate_temperature) == 1.0:
            return model
        return ScoreRateTemperatureModel(model, temperature=scenario.score_rate_temperature)

    def _resolve(self, value: object) -> Path:
        path = Path(str(value))
        if path.is_absolute():
            return path
        # Repository configs use root-relative paths. Standalone configs are portable.
        base = self.config_path.parent
        if base.name == "configs":
            base = base.parent
        return (base / path).resolve()


def _predict_fixture_rows(model: Any, fixtures: pd.DataFrame, model_variant: str) -> pd.DataFrame:
    rows = []
    for row in fixtures.to_dict(orient="records"):
        team_a = str(row["team_a"])
        team_b = str(row["team_b"])
        neutral_site = bool(row.get("neutral_site", True))
        lambda_a, lambda_b = model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=row)
        probs = model.predict_match_outcome_probs(team_a, team_b, neutral_site=neutral_site, context=row)
        rows.append(
            {
                "fixture_id": row.get("fixture_id"),
                "match_no": row.get("match_no"),
                "date": row.get("date"),
                "stage": row.get("stage"),
                "group": row.get("group"),
                "team_a": team_a,
                "team_b": team_b,
                "neutral_site": neutral_site,
                "lambda_a": lambda_a,
                "lambda_b": lambda_b,
                "p_team_a_win": probs["team_a_win"],
                "p_draw": probs["draw"],
                "p_team_b_win": probs["team_b_win"],
                "model_variant": model_variant,
            }
        )
    return pd.DataFrame(rows)


def _to_result(raw: dict[str, Any], fixtures: pd.DataFrame, locked: pd.DataFrame) -> SimulationResult:
    return SimulationResult(
        stage_rates=raw["stage_rates"],
        champion_rates=raw["champion_rates"],
        fixture_predictions=raw.get("fixture_predictions", fixtures),
        locked_results=raw.get("locked_results", locked),
        remaining_fixture_predictions=raw.get("remaining_fixture_predictions", fixtures),
        simulation_diagnostics=raw.get("simulation_diagnostics", raw.get("diagnostics", pd.DataFrame())),
        path_traces=raw.get("path_traces"),
        extra={k: v for k, v in raw.items() if k not in {
            "stage_rates",
            "champion_rates",
            "fixture_predictions",
            "locked_results",
            "remaining_fixture_predictions",
            "simulation_diagnostics",
            "diagnostics",
            "path_traces",
        }},
    )


def _regularized_poisson_strength_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for name in ("team_regularization", "covariate_regularization", "home_regularization", "learning_rate", "tolerance", "min_rate", "max_rate"):
        if name in model_cfg:
            params[name] = float(model_cfg[name])
    for name in ("max_iter", "max_goals"):
        if name in model_cfg:
            params[name] = int(model_cfg[name])
    if "covariate_allowlist" in model_cfg:
        params["covariate_allowlist"] = [str(value) for value in model_cfg.get("covariate_allowlist") or []]
    if "model_name" in model_cfg:
        params["model_name"] = str(model_cfg["model_name"])
    if "model_variant" in model_cfg:
        params["model_variant"] = str(model_cfg["model_variant"])
    return params
