"""Score-rate temperature wrapper for tournament simulation."""

from __future__ import annotations

from typing import Any

import numpy as np

from wc26.models.baseline import _poisson_pmf


class ScoreRateTemperatureModel:
    """Wrap a match model and shrink ordered score-rate edges.

    The wrapper preserves the total expected goals for a matchup while dividing
    the log goal-share edge by ``temperature``. Values above 1.0 make knockout
    simulations less overconfident without changing training inputs.
    """

    def __init__(self, model: Any, *, temperature: float = 1.0) -> None:
        self.model = model
        self.temperature = max(float(temperature), 1e-6)
        self.max_goals = int(getattr(model, "max_goals", 10))

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: Any | None = None,
    ) -> tuple[float, float]:
        try:
            lambda_a, lambda_b = self.model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
        except TypeError as exc:
            if "context" not in str(exc):
                raise
            lambda_a, lambda_b = self.model.predict_score_rates(team_a, team_b, neutral_site=neutral_site)
        return temper_score_rates(lambda_a, lambda_b, temperature=self.temperature)

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: Any | None = None,
    ) -> dict[str, float]:
        """Return 1X2 probabilities from tempered score rates."""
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


def temper_score_rates(lambda_a: float, lambda_b: float, *, temperature: float) -> tuple[float, float]:
    """Shrink the rate ratio while preserving total expected goals."""
    a = max(float(lambda_a), 1e-9)
    b = max(float(lambda_b), 1e-9)
    total = a + b
    share = a / total
    logit = np.log(share / max(1.0 - share, 1e-9))
    tempered_share = 1.0 / (1.0 + np.exp(-logit / max(float(temperature), 1e-6)))
    return float(total * tempered_share), float(total * (1.0 - tempered_share))
