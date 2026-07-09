"""Run a configurable tournament scenario prediction."""

from __future__ import annotations

import argparse
from pathlib import Path

from wc26.app.prediction_service import PredictionService
from wc26.app.serialization import load_known_results, load_scenario_config, scenario_from_config, write_scenario_outputs
from wc26.utils.script_runner import run_script


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run World Cup scenario predictions.")
    parser.add_argument("--scenario", required=True, help="Path to scenario YAML/JSON config.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    def action() -> None:
        config = load_scenario_config(args.scenario)
        model_path = Path(str(config.get("model", {}).get("config_path", "configs/final_pipeline_report_regularized_poisson_fast.yaml")))
        service = PredictionService.load_from_config(model_path)
        scenario = scenario_from_config(config)
        known_path = config.get("known_results", {}).get("path")
        known = load_known_results(known_path, service.fixtures)
        result = service.simulate_from_results(known, scenario) if not known.empty else service.simulate_tournament(scenario)
        write_scenario_outputs(result, dict(config.get("outputs", {})))
        print("Top champion probabilities:")
        print(result.champion_rates.head(10).to_string(index=False))
        print("\nNext remaining fixtures:")
        print(result.remaining_fixture_predictions.head(10).to_string(index=False))

    run_script("run_scenario_prediction", action)


if __name__ == "__main__":
    main()
