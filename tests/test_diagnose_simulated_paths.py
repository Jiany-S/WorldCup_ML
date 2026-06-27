from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import diagnose_simulated_paths
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels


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
    traces, _ = diagnose_simulated_paths.run_trace_simulations(
        config=diagnose_simulated_paths.load_yaml_config(config),
        fixtures=pd.read_csv(fixtures),
        matches=pd.read_csv(matches),
        model_variant="baseline_v2",
        n_sims=2,
        random_seed=1,
    )

    assert set(diagnose_simulated_paths.TRACE_COLUMNS).issubset(traces.columns)
    assert len(traces) == 96
    champions = traces[traces["champion"].astype(bool)]
    assert len(champions) == 2
    assert set(champions["eliminated_stage"]) == {"champion"}
    assert traces.loc[~traces["champion"].astype(bool), "eliminated_stage"].notna().all()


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
            "--n-sims",
            "2",
            "--random-seed",
            "1",
            "--output",
            str(report),
            "--traces-output",
            str(traces),
            "--opponents-output",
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
    assert {"baseline_v1", "baseline_v2"} == set(out["model_variant"])
