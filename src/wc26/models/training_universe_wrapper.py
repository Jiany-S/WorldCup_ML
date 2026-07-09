"""Fit-time training-universe wrapper for split-local validation."""

from __future__ import annotations

import inspect
from typing import Any, Callable

import pandas as pd

from wc26.data.training_universe import TrainingUniverseConfig, apply_training_universe


class TrainingUniverseModelWrapper:
    """Apply training-universe filtering/weighting inside each model fit."""

    def __init__(self, model_factory: Callable[[], Any], universe_config: TrainingUniverseConfig) -> None:
        self.model_factory = model_factory
        self.universe_config = universe_config
        self.model: Any | None = None
        self.last_training_audit_: pd.DataFrame = pd.DataFrame()
        self.last_team_audit_: pd.DataFrame = pd.DataFrame()
        self.last_fit_as_of_date_: pd.Timestamp | None = None

    def fit(self, matches: pd.DataFrame) -> "TrainingUniverseModelWrapper":
        """Fit the wrapped model after applying the universe to this train frame."""
        cfg = self._split_local_config(matches)
        filtered, row_audit, team_audit = apply_training_universe(matches, cfg)
        self.last_training_audit_ = row_audit
        self.last_team_audit_ = team_audit
        self.last_fit_as_of_date_ = pd.to_datetime(cfg.as_of_date) if cfg.as_of_date else None
        model = self.model_factory()
        if "sample_weight" in filtered.columns and _fit_accepts_sample_weight(model):
            model.fit(filtered, sample_weight=filtered["sample_weight"])
        else:
            model.fit(filtered)
        self.model = model
        return self

    def predict_score_rates(self, *args: Any, **kwargs: Any) -> tuple[float, float]:
        return self._fitted().predict_score_rates(*args, **kwargs)

    def predict_match_outcome_probs(self, *args: Any, **kwargs: Any) -> dict[str, float]:
        return self._fitted().predict_match_outcome_probs(*args, **kwargs)

    def predict_fixture_rows(self, *args: Any, **kwargs: Any) -> pd.DataFrame:
        return self._fitted().predict_fixture_rows(*args, **kwargs)

    def set_team_feature_snapshots(self, *frames: pd.DataFrame) -> "TrainingUniverseModelWrapper":
        model = self._fitted()
        if hasattr(model, "set_team_feature_snapshots"):
            model.set_team_feature_snapshots(*frames)
        return self

    def _fitted(self) -> Any:
        if self.model is None:
            raise RuntimeError("Wrapped model must be fitted before prediction")
        return self.model

    def _split_local_config(self, matches: pd.DataFrame) -> TrainingUniverseConfig:
        if not self.universe_config.enabled:
            return self.universe_config
        if "date" not in matches.columns or matches.empty:
            return self.universe_config
        max_train_date = pd.to_datetime(matches["date"], errors="coerce").max()
        if pd.isna(max_train_date):
            return self.universe_config
        return TrainingUniverseConfig(
            enabled=self.universe_config.enabled,
            mode=self.universe_config.mode,
            min_match_date=self.universe_config.min_match_date,
            use_time_decay=self.universe_config.use_time_decay,
            half_life_days=self.universe_config.half_life_days,
            exclude_non_fifa_teams=self.universe_config.exclude_non_fifa_teams,
            exclude_low_relevance_competitions=self.universe_config.exclude_low_relevance_competitions,
            min_team_matches_for_free_strength=self.universe_config.min_team_matches_for_free_strength,
            low_sample_strength_shrinkage=self.universe_config.low_sample_strength_shrinkage,
            as_of_date=str(max_train_date.date()),
        )


def _fit_accepts_sample_weight(model: Any) -> bool:
    try:
        return "sample_weight" in inspect.signature(model.fit).parameters
    except (TypeError, ValueError):
        return False
