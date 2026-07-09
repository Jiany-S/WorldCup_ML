"""Scenario config and output serialization helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from wc26.app.result_locking import RESULT_COLUMNS, validate_known_results
from wc26.app.scenario_state import SimulationResult, TournamentScenario
from wc26.utils.io import read_yaml


def load_scenario_config(path: str | Path) -> dict[str, Any]:
    """Load a scenario YAML or JSON file."""
    config_path = Path(path)
    if config_path.suffix.lower() == ".json":
        return json.loads(config_path.read_text(encoding="utf-8"))
    return dict(read_yaml(config_path))


def scenario_from_config(config: dict[str, Any]) -> TournamentScenario:
    """Build a scenario object from loaded config."""
    data = dict(config.get("simulation", {}))
    data.setdefault("model_variant", dict(config.get("model", {})).get("model_variant", "regularized_poisson_v1"))
    return TournamentScenario.from_mapping(data)


def load_known_results(path: str | Path | None, fixtures: pd.DataFrame | None = None) -> pd.DataFrame:
    """Load known results from CSV/JSON, returning an empty frame for missing optional paths."""
    if path is None or str(path) == "":
        return pd.DataFrame(columns=RESULT_COLUMNS)
    result_path = Path(path)
    if not result_path.exists():
        return pd.DataFrame(columns=RESULT_COLUMNS)
    if result_path.suffix.lower() == ".json":
        frame = pd.DataFrame(json.loads(result_path.read_text(encoding="utf-8")))
    else:
        frame = pd.read_csv(result_path)
    return validate_known_results(frame, fixtures)


def write_scenario_outputs(result: SimulationResult, outputs: dict[str, Any]) -> dict[str, Path]:
    """Write scenario output CSVs and compact JSON."""
    data_dir = Path(str(outputs.get("data_dir", "data/processed/scenarios/current")))
    tables_dir = Path(str(outputs.get("tables_dir", "reports/tables/scenarios/current")))
    data_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "stage_rates": tables_dir / "stage_rates.csv",
        "champion_rates": tables_dir / "champion_rates.csv",
        "fixture_predictions": data_dir / "fixture_predictions.csv",
        "locked_results": data_dir / "locked_results.csv",
        "remaining_fixture_predictions": data_dir / "remaining_fixture_predictions.csv",
        "simulation_diagnostics": tables_dir / "simulation_diagnostics.csv",
        "scenario_json": data_dir / "scenario_output.json",
    }
    for key, path in paths.items():
        if key == "scenario_json":
            continue
        value = result.as_dict().get(key)
        if isinstance(value, pd.DataFrame):
            value.to_csv(path, index=False)
    paths["scenario_json"].write_text(compact_json(result), encoding="utf-8")
    return paths


def compact_json(result: SimulationResult) -> str:
    """Return compact UI-friendly JSON for the public scenario outputs."""
    payload = {}
    for key in ("champion_rates", "stage_rates", "locked_results", "remaining_fixture_predictions", "simulation_diagnostics"):
        value = result.as_dict().get(key)
        if isinstance(value, pd.DataFrame):
            payload[key] = value.where(pd.notna(value), None).to_dict(orient="records")
    return json.dumps(payload, separators=(",", ":"), default=str)
