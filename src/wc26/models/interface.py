"""Common prediction interfaces for match models."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

import pandas as pd


@runtime_checkable
class MatchPredictionModel(Protocol):
    """Protocol shared by baseline, Bayesian, and simulation-facing models."""

    def fit(self, matches: pd.DataFrame) -> "MatchPredictionModel":
        """Fit model state from historical match rows."""
        ...

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals for an ordered fixture."""
        ...

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Predict team-a win, draw, and team-b win probabilities."""
        ...


class ScoreRateSampler(Protocol):
    """Optional posterior-draw interface for later Bayesian models."""

    def sample_score_rates(
        self,
        fixtures: pd.DataFrame,
        n_draws: int,
        random_seed: int | None = None,
    ) -> pd.DataFrame:
        """Return posterior score-rate draws with fixture_id/draw_id/lambda columns."""
        ...
