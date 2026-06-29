from __future__ import annotations

from pathlib import Path

import argparse
import pandas as pd

from scripts import analyze_simulated_path_traces
from scripts import diagnose_simulated_paths
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels

OPPONENT_COLUMNS_BY_STAGE = {
    "group_stage": [
        "round_of_32_opponent",
        "round_of_16_opponent",
        "quarter_final_opponent",
        "semi_final_opponent",
        "final_opponent",
    ],
    "round_of_32": [
        "round_of_16_opponent",
        "quarter_final_opponent",
        "semi_final_opponent",
        "final_opponent",
    ],
    "round_of_16": ["quarter_final_opponent", "semi_final_opponent", "final_opponent"],
    "quarter_final": ["semi_final_opponent", "final_opponent"],
    "semi_final": ["final_opponent"],
    "final": [],
    "champion": [],
}


def _write_inputs(tmp_path: Path) -> tuple[Path, Path, Path]:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixtures.csv"
    config = tmp_path / "config.yaml"
    teams = [f"T{i:02d}" for i in range(1, 49)]
    groups = {label: teams[idx * 4 : (idx + 1) * 4] for idx, label in enumerate(group_labels())}
    create_round_robin_group_fixtures(groups).assign(
        stage="group",
        neutral_site=True,
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "T01", "team_b": "T02", "goals_a": 2, "goals_b": 0},
            {"date": "2025-01-02", "team_a": "T03", "team_b": "T04", "goals_a": 1, "goals_b": 1},
            {"date": "2025-01-03", "team_a": "T05", "team_b": "T06", "goals_a": 0, "goals_b": 1},
            {"date": "2025-01-04", "team_a": "T07", "team_b": "T08", "goals_a": 3, "goals_b": 1},
        ]
    ).to_csv(matches, index=False)
    config.write_text(
        """
models:
  baseline_poisson:
    enabled: true
    model_name: baseline_poisson
    model_variant: baseline_v1
  feature_baseline:
    enabled: true
    model_name: feature_aware_baseline_v2
    model_variant: baseline_v2
simulation:
  n_sims: 2
  random_seed: 42
""".strip(),
        encoding="utf-8",
    )
    return config, fixtures, matches


def test_simulated_path_traces_have_required_columns_and_consistency(tmp_path: Path) -> None:
    config, fixtures, matches = _write_inputs(tmp_path)
    num_sims = 5
    traces, _ = diagnose_simulated_paths.run_trace_simulations(
        config=diagnose_simulated_paths.load_yaml_config(config),
        fixtures=pd.read_csv(fixtures),
        matches=pd.read_csv(matches),
        model_variant="baseline_v2",
        n_sims=num_sims,
        random_seed=42,
    )

    assert list(traces.columns) == diagnose_simulated_paths.TRACE_COLUMNS
    assert len(traces) == num_sims * 48
    champions = traces[traces["champion"].astype(bool)]
    assert len(champions) == num_sims
    assert champions.groupby("sim_id")["champion"].sum().eq(1).all()
    assert set(champions["eliminated_stage"]) == {"champion"}
    assert traces.loc[~traces["champion"].astype(bool), "eliminated_stage"].notna().all()
    group_exits = traces[traces["qualified_as"].isna()]
    assert not group_exits.empty
    assert set(group_exits["eliminated_stage"]) == {"group_stage"}
    assert traces.loc[traces["qualified_as"].notna(), "qualified_as"].str.match(r"^[A-L][123]$").all()
    for row in traces.itertuples(index=False):
        for column in OPPONENT_COLUMNS_BY_STAGE[str(row.eliminated_stage)]:
            assert pd.isna(getattr(row, column))


def test_diagnose_simulated_paths_cli_writes_report_and_opponents(tmp_path: Path) -> None:
    config, fixtures, matches = _write_inputs(tmp_path)
    report = tmp_path / "paths.md"
    traces = tmp_path / "traces.csv"
    opponents = tmp_path / "opponents.csv"

    diagnose_simulated_paths.main(
        [
            "--config",
            str(config),
            "--fixtures",
            str(fixtures),
            "--matches",
            str(matches),
            "--teams",
            "T01,T02,T03",
            "--model-variant",
            "all",
            "--num-sims",
            "5",
            "--seed",
            "42",
            "--report-output",
            str(report),
            "--trace-output",
            str(traces),
            "--freq-output",
            str(opponents),
        ]
    )

    text = report.read_text(encoding="utf-8")
    assert "T01" in text
    assert "baseline_v1" in text
    assert "baseline_v2" in text
    assert traces.exists()
    assert opponents.exists()
    out = pd.read_csv(traces)
    freq = pd.read_csv(opponents)
    assert list(out.columns) == diagnose_simulated_paths.TRACE_COLUMNS
    assert list(freq.columns) == diagnose_simulated_paths.OPPONENT_FREQUENCY_COLUMNS
    assert len(out) == 5 * 48 * 2
    assert out.groupby(["model_variant", "sim_id"])["champion"].sum().eq(1).all()
    assert {"baseline_v1", "baseline_v2"} == set(out["model_variant"])


def test_dynamic_v1_path_tracing_uses_required_schema(tmp_path: Path) -> None:
    config, fixtures, matches = _write_inputs(tmp_path)
    config.write_text(
        """
models:
  dynamic_strength:
    enabled: true
    model_name: dynamic_strength_model
    model_variant: dynamic_v1
simulation:
  dynamic_in_tournament: true
  dynamic_match_engine: true
  tournament_update_weight_group: 0.08
  tournament_update_weight_knockout: 0.12
  max_state_delta_per_match: 0.06
""".strip(),
        encoding="utf-8",
    )

    traces, _ = diagnose_simulated_paths.run_trace_simulations(
        config=diagnose_simulated_paths.load_yaml_config(config),
        fixtures=pd.read_csv(fixtures),
        matches=pd.read_csv(matches, parse_dates=["date"]),
        model_variant="dynamic_v1",
        n_sims=2,
        random_seed=42,
    )

    assert list(traces.columns) == diagnose_simulated_paths.TRACE_COLUMNS
    assert len(traces) == 2 * 48
    assert traces.groupby("sim_id")["champion"].sum().eq(1).all()


def test_dynamic_path_default_outputs_are_config_specific(tmp_path: Path) -> None:
    config = {
        "outputs": {
            "data_dir": str(tmp_path / "processed" / "dynamic"),
            "reports_tables_dir": str(tmp_path / "reports" / "dynamic"),
        },
        "inputs": {"fixture_prediction_input": str(tmp_path / "fixtures.csv")},
    }

    trace_output, freq_output, report_output = diagnose_simulated_paths._default_output_paths(config)
    args = argparse.Namespace(
        traces=None,
        opponent_frequencies=None,
        fixture_input=None,
        team_features=None,
        stage_rates=None,
        champion_rates=None,
        report_output=None,
        summary_output=None,
        team_round_output=None,
        slot_output=None,
        elite_exposure_output=None,
        path_by_sim_output=None,
        path_summary_output=None,
        group_finish_output=None,
        intervals_output=None,
        variant_comparison_output=None,
    )
    analyze_simulated_path_traces._resolve_default_paths(args, config)

    assert Path(trace_output).parent == tmp_path / "processed" / "dynamic"
    assert Path(freq_output).parent == tmp_path / "processed" / "dynamic"
    assert Path(report_output).parent == tmp_path / "reports" / "dynamic"
    assert Path(args.report_output).parent == tmp_path / "reports" / "dynamic"
    assert Path(args.summary_output).parent == tmp_path / "processed" / "dynamic"
