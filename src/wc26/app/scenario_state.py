"""Scenario state containers for tournament prediction runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class KnownMatchResult:
    """A played match that must be locked into a scenario simulation."""

    fixture_id: str | None = None
    match_no: int | None = None
    stage: str = "group"
    team_a: str = ""
    team_b: str = ""
    goals_a: int = 0
    goals_b: int = 0
    winner: str | None = None
    loser: str | None = None
    decided_by: str = "regular_time"


@dataclass(frozen=True)
class TournamentScenario:
    """Runtime controls for a tournament simulation scenario."""

    n_sims: int = 5000
    random_seed: int = 42
    score_rate_temperature: float = 1.25
    penalty_strength_alpha: float = 0.15
    penalty_min_probability: float = 0.40
    penalty_max_probability: float = 0.60
    model_variant: str = "regularized_poisson_v1"
    stage_start: str | None = None
    collect_path_traces: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, raw: dict[str, Any] | None) -> "TournamentScenario":
        """Create a scenario from YAML/JSON-like settings."""
        data = dict(raw or {})
        return cls(
            n_sims=int(data.get("n_sims", 5000)),
            random_seed=int(data.get("random_seed", data.get("rng_seed", 42))),
            score_rate_temperature=float(data.get("score_rate_temperature", 1.25)),
            penalty_strength_alpha=float(data.get("penalty_strength_alpha", 0.15)),
            penalty_min_probability=float(data.get("penalty_min_probability", 0.40)),
            penalty_max_probability=float(data.get("penalty_max_probability", 0.60)),
            model_variant=str(data.get("model_variant", "regularized_poisson_v1")),
            stage_start=data.get("stage_start"),
            collect_path_traces=bool(data.get("collect_path_traces", False)),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class SimulationResult:
    """Serializable collection of scenario simulation outputs."""

    stage_rates: pd.DataFrame
    champion_rates: pd.DataFrame
    fixture_predictions: pd.DataFrame
    locked_results: pd.DataFrame
    remaining_fixture_predictions: pd.DataFrame
    simulation_diagnostics: pd.DataFrame
    path_traces: pd.DataFrame | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Return outputs keyed by public result name."""
        out: dict[str, Any] = {
            "stage_rates": self.stage_rates,
            "champion_rates": self.champion_rates,
            "fixture_predictions": self.fixture_predictions,
            "locked_results": self.locked_results,
            "remaining_fixture_predictions": self.remaining_fixture_predictions,
            "simulation_diagnostics": self.simulation_diagnostics,
        }
        if self.path_traces is not None:
            out["path_traces"] = self.path_traces
        out.update(self.extra)
        return out
