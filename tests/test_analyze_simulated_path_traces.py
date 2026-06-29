from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import analyze_simulated_path_traces as analysis


def _trace_rows() -> pd.DataFrame:
    rows = [
        {
            "sim_id": 0,
            "model_variant": "baseline_v2",
            "team": "Argentina",
            "group": "A",
            "group_finish_position": 1,
            "qualified_as": "A1",
            "round_of_32_opponent": "Brazil",
            "round_of_16_opponent": "France",
            "quarter_final_opponent": "Germany",
            "semi_final_opponent": "England",
            "final_opponent": "Morocco",
            "eliminated_stage": "champion",
            "champion": True,
        },
        {
            "sim_id": 0,
            "model_variant": "baseline_v2",
            "team": "Morocco",
            "group": "B",
            "group_finish_position": 2,
            "qualified_as": "B2",
            "round_of_32_opponent": "Spain",
            "round_of_16_opponent": "Iran",
            "quarter_final_opponent": "Portugal",
            "semi_final_opponent": "Belgium",
            "final_opponent": "Argentina",
            "eliminated_stage": "final",
            "champion": False,
        },
        {
            "sim_id": 1,
            "model_variant": "baseline_v2",
            "team": "Argentina",
            "group": "A",
            "group_finish_position": 3,
            "qualified_as": "A3",
            "round_of_32_opponent": "Spain",
            "round_of_16_opponent": None,
            "quarter_final_opponent": None,
            "semi_final_opponent": None,
            "final_opponent": None,
            "eliminated_stage": "round_of_32",
            "champion": False,
        },
        {
            "sim_id": 1,
            "model_variant": "baseline_v2",
            "team": "Morocco",
            "group": "B",
            "group_finish_position": 4,
            "qualified_as": None,
            "round_of_32_opponent": None,
            "round_of_16_opponent": None,
            "quarter_final_opponent": None,
            "semi_final_opponent": None,
            "final_opponent": None,
            "eliminated_stage": "group_stage",
            "champion": True,
        },
    ]
    return pd.DataFrame(rows, columns=analysis.TRACE_COLUMNS)


def _strength_input() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"team_a": "Argentina", "team_b": "Brazil", "rating_a": 2100, "rating_b": 2050},
            {"team_a": "France", "team_b": "Germany", "rating_a": 2020, "rating_b": 2000},
            {"team_a": "England", "team_b": "Morocco", "rating_a": 1990, "rating_b": 1900},
            {"team_a": "Spain", "team_b": "Iran", "rating_a": 1980, "rating_b": 1800},
            {"team_a": "Portugal", "team_b": "Belgium", "rating_a": 1970, "rating_b": 1960},
        ]
    )


def test_validation_helpers_and_frequency_denominators() -> None:
    traces = _trace_rows()
    freq = analysis.compute_opponent_frequencies(traces, ["Argentina", "Morocco"])

    assert analysis.validate_trace_columns(traces) == []
    assert analysis.validate_one_champion_per_sim(traces) == []
    assert analysis.validate_trace_row_count(traces, num_sims=2, teams_per_sim=2) == []
    assert analysis.validate_no_opponents_after_elimination(traces) == []
    assert analysis.validate_qualified_as_format(traces) == []
    assert list(freq.columns) == analysis.FREQUENCY_COLUMNS
    assert analysis.validate_frequency_denominators(freq, num_sims=2) == []


def test_strength_and_path_metric_helpers() -> None:
    traces = _trace_rows()
    teams = ["Argentina", "Morocco"]
    strength = analysis.build_team_strength_table(fixture_input=_strength_input())
    team_round = analysis.compute_team_round_path_metrics(traces, strength, teams)
    path_by_sim = analysis.compute_path_difficulty_by_sim(traces, strength, teams)
    summary = analysis.compute_path_difficulty_summary(path_by_sim)
    slots = analysis.compute_slot_frequencies(traces, teams)
    elite = analysis.compute_elite_exposure(traces, strength, teams)
    intervals = analysis.compute_rate_intervals(path_by_sim)

    assert strength.loc[strength["team"].eq("Argentina"), "strength_rank"].iloc[0] == 1
    assert {"difficulty_index_mean", "top_10_opponent_rate"}.issubset(team_round.columns)
    assert set(analysis.PATH_BY_SIM_COLUMNS).issubset(path_by_sim.columns)
    assert {"qualification_rate", "avg_path_difficulty_when_qualified"}.issubset(summary.columns)
    assert {"qualified_as", "champion_rate_from_slot"}.issubset(slots.columns)
    assert {"top_10_opponent_count", "bottom_16_opponent_rate"}.issubset(elite.columns)
    assert {"ci_lower_95", "ci_upper_95"}.issubset(intervals.columns)


def test_analysis_cli_writes_outputs(tmp_path: Path) -> None:
    traces = tmp_path / "traces.csv"
    freq = tmp_path / "freq.csv"
    fixture = tmp_path / "fixture.csv"
    report = tmp_path / "report.md"
    summary = tmp_path / "summary.csv"
    team_round = tmp_path / "team_round.csv"
    slot = tmp_path / "slot.csv"
    elite = tmp_path / "elite.csv"
    path_by_sim = tmp_path / "path_by_sim.csv"
    path_summary = tmp_path / "path_summary.csv"
    group_finish = tmp_path / "group_finish.csv"
    intervals = tmp_path / "intervals.csv"
    variants = tmp_path / "variants.csv"

    trace_df = _trace_rows()
    trace_df.to_csv(traces, index=False)
    analysis.compute_opponent_frequencies(trace_df, ["Argentina", "Morocco"]).to_csv(freq, index=False)
    _strength_input().to_csv(fixture, index=False)

    analysis.main(
        [
            "--traces",
            str(traces),
            "--opponent-frequencies",
            str(freq),
            "--fixture-input",
            str(fixture),
            "--team-features",
            str(fixture),
            "--teams",
            "Argentina,Morocco",
            "--num-sims",
            "2",
            "--report-output",
            str(report),
            "--summary-output",
            str(summary),
            "--team-round-output",
            str(team_round),
            "--slot-output",
            str(slot),
            "--elite-exposure-output",
            str(elite),
            "--path-by-sim-output",
            str(path_by_sim),
            "--path-summary-output",
            str(path_summary),
            "--group-finish-output",
            str(group_finish),
            "--intervals-output",
            str(intervals),
            "--variant-comparison-output",
            str(variants),
        ]
    )

    assert "# Simulated Path Analysis" in report.read_text(encoding="utf-8")
    assert summary.exists()
    assert team_round.exists()
    assert slot.exists()
    assert elite.exists()
    assert path_by_sim.exists()
    assert path_summary.exists()
    assert group_finish.exists()
    assert intervals.exists()
    assert variants.exists()
