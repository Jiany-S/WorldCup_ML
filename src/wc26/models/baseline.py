"""Simple replaceable baseline model for match outcomes."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd


def _poisson_pmf(k: np.ndarray, lam: float) -> np.ndarray:
    factorials = np.array([math.factorial(int(v)) for v in k], dtype=float)
    return np.exp(-lam) * np.power(lam, k) / factorials


@dataclass
class BaselinePoissonModel:
    """Baseline goal-rate model with team attack/defense strengths."""

    home_advantage: float = 1.05
    smoothing: float = 1.0
    min_rate: float = 0.2
    max_goals: int = 10
    global_goal_mean: float = 1.2
    fallback_attack_strength: float = 1.0
    fallback_defense_strength: float = 1.0
    _attack_strength: dict[str, float] = field(default_factory=dict, init=False)
    _defense_strength: dict[str, float] = field(default_factory=dict, init=False)
    _fitted: bool = field(default=False, init=False)

    def fit(self, matches: pd.DataFrame) -> "BaselinePoissonModel":
        """Fit team attack/defense strengths from historical matches."""
        required = {"team_a", "team_b", "goals_a", "goals_b"}
        missing = required - set(matches.columns)
        if missing:
            raise ValueError(f"Missing columns for fit: {sorted(missing)}")

        clean = matches.copy()
        clean = clean.dropna(subset=["goals_a", "goals_b"])
        if clean.empty:
            raise ValueError("Cannot fit baseline model on empty match data")

        self._attack_strength = {}
        self._defense_strength = {}
        observed_goal_mean = float(clean[["goals_a", "goals_b"]].stack().mean())
        self.global_goal_mean = max(observed_goal_mean, self.min_rate)

        team_stats: dict[str, dict[str, float]] = {}
        for row in clean.itertuples(index=False):
            team_stats.setdefault(row.team_a, {"scored": 0.0, "conceded": 0.0, "matches": 0.0})
            team_stats.setdefault(row.team_b, {"scored": 0.0, "conceded": 0.0, "matches": 0.0})

            team_stats[row.team_a]["scored"] += float(row.goals_a)
            team_stats[row.team_a]["conceded"] += float(row.goals_b)
            team_stats[row.team_a]["matches"] += 1.0

            team_stats[row.team_b]["scored"] += float(row.goals_b)
            team_stats[row.team_b]["conceded"] += float(row.goals_a)
            team_stats[row.team_b]["matches"] += 1.0

        for team, stats in team_stats.items():
            matches_played = stats["matches"]
            scored_rate = (stats["scored"] + self.smoothing * self.global_goal_mean) / (
                matches_played + self.smoothing
            )
            conceded_rate = (stats["conceded"] + self.smoothing * self.global_goal_mean) / (
                matches_played + self.smoothing
            )
            self._attack_strength[team] = max(scored_rate / self.global_goal_mean, 0.1)
            self._defense_strength[team] = max(conceded_rate / self.global_goal_mean, 0.1)

        self._fitted = True
        return self

    def _team_strengths(self, team: str) -> tuple[float, float]:
        """Return attack and defense strengths for a team with explicit fallbacks."""
        return (
            self._attack_strength.get(team, self.fallback_attack_strength),
            self._defense_strength.get(team, self.fallback_defense_strength),
        )

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> tuple[float, float]:
        """Predict expected goals (lambda) for team_a and team_b."""
        if not self._fitted:
            raise RuntimeError("Model must be fitted before prediction")

        attack_a, defense_a = self._team_strengths(team_a)
        attack_b, defense_b = self._team_strengths(team_b)
        site_multiplier = 1.0 if neutral_site else self.home_advantage

        lam_a = max(self.global_goal_mean * attack_a * defense_b * site_multiplier, self.min_rate)
        lam_b = max(self.global_goal_mean * attack_b * defense_a, self.min_rate)
        return lam_a, lam_b

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return probabilities for home/draw/away outcomes from Poisson rates."""
        lam_a, lam_b = self.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)

        goals = np.arange(0, self.max_goals + 1)
        p_a = _poisson_pmf(goals, lam_a)
        p_b = _poisson_pmf(goals, lam_b)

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
