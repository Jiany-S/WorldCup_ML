"""Skeleton for future dynamic Bayesian team-strength modeling."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class DynamicBayesianTeamModel:
    """Sprint 2 placeholder for Sprint 3+ Bayesian model work.

    Expected future inputs are team-match long rows with as-of-safe features.
    Expected future posterior outputs are draw-level score-rate tables with
    `fixture_id`, `draw_id`, `lambda_a`, and `lambda_b`.
    """

    model_name: str = "dynamic_bayesian_team_model_skeleton"

    def fit(self, matches: pd.DataFrame) -> "DynamicBayesianTeamModel":
        """Reserve the fit interface without adding probabilistic dependencies."""
        raise NotImplementedError("Dynamic Bayesian inference is planned for Sprint 3+.")

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, object] | None = None,
    ) -> tuple[float, float]:
        """Reserve the score-rate interface for posterior-aware prediction."""
        raise NotImplementedError("Posterior score-rate prediction is planned for Sprint 3+.")

    def sample_score_rates(
        self,
        fixtures: pd.DataFrame,
        n_draws: int,
        random_seed: int | None = None,
    ) -> pd.DataFrame:
        """Reserve posterior draw generation for Monte Carlo simulation."""
        raise NotImplementedError("Posterior score-rate sampling is planned for Sprint 3+.")
