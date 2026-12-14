from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts import run_final_pipeline
from wc26.utils.script_runner import load_yaml_config


def test_final_pipeline_parser_accepts_config_override(tmp_path: Path) -> None:
    args = run_final_pipeline.build_parser().parse_args(["--config", str(tmp_path / "config.yaml")])

    assert args.config.endswith("config.yaml")


def test_final_pipeline_default_config_is_smoke_safe() -> None:
    cfg = load_yaml_config("configs/final_pipeline.yaml")

    assert cfg["inputs"]["allow_placeholder_fixtures"] is True
    assert cfg["models"]["baseline_poisson"]["enabled"] is True
    assert cfg["models"]["feature_baseline"]["enabled"] is True
    assert cfg["models"]["bayesian_static"]["require_bayesian"] is False
    assert cfg["models"]["bayesian_dynamic"]["require_bayesian"] is False
    assert cfg["reporting"]["generate_plots"] is False
    assert int(cfg["simulation"]["n_sims"]) <= 50


def test_final_pipeline_smoke_config_allows_placeholder_fixtures() -> None:
    cfg = load_yaml_config("configs/final_pipeline_smoke.yaml")

    assert cfg["inputs"]["allow_placeholder_fixtures"] is True
    assert cfg["models"]["bayesian_dynamic"]["enabled"] is False
    assert cfg["reporting"]["generate_plots"] is False


@pytest.mark.parametrize("config", ["final_pipeline.yaml", "final_pipeline_smoke.yaml"])
def test_smoke_inputs_are_self_contained_and_outputs_isolated(config: str) -> None:
    settings = load_yaml_config(Path("configs") / config)
    assert settings["smoke_test"] is True
    for name in ("match_features", "fixture_prediction_input"):
        source = Path(settings["inputs"][name])
        assert source.parent == Path("data/smoke") and source.is_file()
    for path in settings["outputs"].values():
        assert Path(path).resolve().is_relative_to(Path("runs/smoke").resolve())


def test_final_pipeline_report_config_disables_placeholder_and_requires_bayes() -> None:
    cfg = load_yaml_config("configs/final_pipeline_report.yaml")

    assert cfg["inputs"]["allow_placeholder_fixtures"] is False
    assert cfg["models"]["bayesian_dynamic"]["enabled"] is True
    assert cfg["models"]["bayesian_dynamic"]["require_bayesian"] is True
    assert cfg["models"]["bayesian_dynamic"]["config"] == "configs/bayesian_dynamic_report.yaml"
    assert cfg["reporting"]["generate_plots"] is True


def test_final_pipeline_rated_report_config_points_to_rated_inputs() -> None:
    cfg = load_yaml_config("configs/final_pipeline_rated_report.yaml")

    assert cfg["inputs"]["match_features"] == "data/processed/match_features_rated.csv"
    assert cfg["inputs"]["fixture_prediction_input"] == "data/processed/fixture_prediction_input_rated.csv"
    assert cfg["inputs"]["allow_placeholder_fixtures"] is False
    assert cfg["models"]["feature_baseline"]["model_variant"] == "baseline_v2_rated"


def test_final_pipeline_rated_fast_config_disables_bayes_and_calibrates_feature_baseline() -> None:
    cfg = load_yaml_config("configs/final_pipeline_report_rated_fast.yaml")
    feature_cfg = cfg["models"]["feature_baseline"]

    assert cfg["inputs"]["match_features"] == "data/processed/match_features_rated.csv"
    assert cfg["inputs"]["fixture_prediction_input"] == "data/processed/fixture_prediction_input_rated.csv"
    assert cfg["models"]["baseline_poisson"]["enabled"] is True
    assert feature_cfg["enabled"] is True
    assert feature_cfg["form_weight"] == 0.10
    assert feature_cfg["defense_weight"] == 0.06
    assert feature_cfg["rating_weight"] == 0.08
    assert feature_cfg["rank_weight"] == 0.0
    assert feature_cfg["max_log_adjustment"] == 0.35
    assert cfg["models"]["bayesian_static"]["enabled"] is False
    assert cfg["models"]["bayesian_dynamic"]["enabled"] is False
    assert cfg["reporting"]["generate_plots"] is False
    assert cfg["simulation"]["model_variant"] == "baseline_v2"
    assert cfg["simulation"]["save_per_model_outputs"] is True


def test_regularized_poisson_canonical_configs_load_and_enable_training_universe() -> None:
    for path in (
        "configs/final_pipeline_report_regularized_poisson.yaml",
        "configs/final_pipeline_report_regularized_poisson_fast.yaml",
    ):
        cfg = load_yaml_config(path)
        model_cfg = cfg["models"]["regularized_poisson_strength"]
        assert model_cfg["model_variant"] == "regularized_poisson_v1"
        assert model_cfg["team_regularization"] == 80.0
        assert model_cfg["covariate_regularization"] == 72.0
        assert cfg["simulation"]["score_rate_temperature"] == 1.25
        assert cfg["training_universe"]["enabled"] is True
        assert cfg["training_universe"]["mode"] == "fifa_senior_men"
        allowlist = model_cfg["covariate_allowlist"]
        assert allowlist == ["rating_diff", "rating_rank_diff"]
        forbidden = ("odds", "bookmaker", "betting", "market", "implied")
        assert not any(term in feature.lower() for feature in allowlist for term in forbidden)


def test_training_universe_comparison_report_stays_in_tmp_outputs(tmp_path: Path) -> None:
    path = run_final_pipeline._training_universe_comparison_path(tmp_path / "tables")

    assert path == tmp_path / "tables" / "training_universe_model_comparison.md"


def test_feature_baseline_params_are_read_from_final_pipeline_config() -> None:
    params = run_final_pipeline._feature_baseline_params(
        {
            "form_weight": 0.1,
            "defense_weight": 0.06,
            "rating_weight": 0.08,
            "rank_weight": 0.0,
            "max_log_adjustment": 0.35,
            "enabled": True,
        }
    )

    assert params == {
        "form_weight": 0.1,
        "defense_weight": 0.06,
        "rating_weight": 0.08,
        "rank_weight": 0.0,
        "max_log_adjustment": 0.35,
    }


def test_final_pipeline_event_report_config_points_to_event_enriched_inputs() -> None:
    cfg = load_yaml_config("configs/final_pipeline_report_event.yaml")

    assert cfg["inputs"]["match_features"] == "data/processed/match_features_event_enriched.csv"
    assert cfg["inputs"]["fixture_prediction_input"] == "data/processed/fixture_prediction_input_event_enriched.csv"
    assert cfg["inputs"]["allow_placeholder_fixtures"] is False


def test_required_bayesian_dependency_check_fails_clearly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_final_pipeline, "_bayesian_dependencies_available", lambda: False)

    with pytest.raises(ImportError, match="pip install -r requirements-bayes.txt"):
        run_final_pipeline._ensure_bayesian_dependencies({"require_bayesian": True}, [], "dynamic Bayesian")


def test_optional_bayesian_dependency_check_adds_note(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_final_pipeline, "_bayesian_dependencies_available", lambda: False)
    notes: list[str] = []

    assert run_final_pipeline._ensure_bayesian_dependencies({"require_bayesian": False}, notes, "dynamic Bayesian") is False
    assert "requirements-bayes.txt" in notes[0]


def test_report_config_missing_fixture_fails_with_credible_prediction_message(tmp_path: Path) -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"date": "2025-02-01", "team_a": "C", "team_b": "D", "goals_a": 0, "goals_b": 1},
        ]
    )
    cfg = {"inputs": {"fixture_prediction_input": str(tmp_path / "missing.csv"), "allow_placeholder_fixtures": False}}

    with pytest.raises(FileNotFoundError, match="Credible final predictions require a real fixture_prediction_input.csv"):
        run_final_pipeline._load_fixtures(cfg, matches)


def test_plot_generation_can_be_disabled_in_config(tmp_path: Path) -> None:
    cfg = _tiny_config(tmp_path, generate_plots=False)

    assert cfg["reporting"]["generate_plots"] is False


def test_tiny_synthetic_smoke_final_pipeline_run_succeeds_with_plots_disabled(tmp_path: Path) -> None:
    match_path = tmp_path / "match_features.csv"
    config_path = tmp_path / "final_pipeline_test.yaml"
    data_out = tmp_path / "processed"
    table_out = tmp_path / "tables"
    figure_out = tmp_path / "figures"
    _write_tiny_matches(match_path)
    config_path.write_text(_tiny_config_text(match_path, data_out, table_out, figure_out), encoding="utf-8")

    run_final_pipeline.main(["--config", str(config_path)])

    assert (data_out / "final_model_comparison_metrics.csv").exists()
    assert (data_out / "final_stage_rates.csv").exists()
    assert (data_out / "final_champion_rates.csv").exists()
    assert (data_out / "final_simulation_diagnostics.csv").exists()
    assert (table_out / "model_comparison_table.csv").exists()
    assert (table_out / "calibration_by_outcome_table.csv").exists()
    assert (table_out / "calibration_confidence_table.csv").exists()
    assert (table_out / "champion_decomposition_table.csv").exists()
    assert (table_out / "suspicion_flags_table.csv").exists()
    assert (table_out / "final_model_card.md").exists()
    assert not list(figure_out.glob("*.png"))


def test_final_pipeline_respects_explicit_simulation_model_variant(tmp_path: Path) -> None:
    match_path = tmp_path / "match_features.csv"
    config_path = tmp_path / "final_pipeline_selected_model.yaml"
    data_out = tmp_path / "processed"
    table_out = tmp_path / "tables"
    figure_out = tmp_path / "figures"
    _write_tiny_matches(match_path)
    config_path.write_text(
        _tiny_config_text(
            match_path,
            data_out,
            table_out,
            figure_out,
            feature_enabled=True,
            simulation_model_variant="baseline_v1",
            save_per_model_outputs=True,
        ),
        encoding="utf-8",
    )

    run_final_pipeline.main(["--config", str(config_path)])

    diagnostics = pd.read_csv(data_out / "final_simulation_diagnostics.csv")
    by_model = pd.read_csv(data_out / "final_champion_rates_by_model.csv")
    final_champions = pd.read_csv(data_out / "final_champion_rates.csv").sort_values("team").reset_index(drop=True)
    selected_champions = (
        by_model[by_model["model_variant"] == "baseline_v1"][["team", "champion_rate"]]
        .sort_values("team")
        .reset_index(drop=True)
    )

    assert diagnostics.loc[0, "model_variant"] == "baseline_v1"
    pd.testing.assert_frame_equal(final_champions, selected_champions)


def test_final_pipeline_missing_simulation_model_variant_fails_clearly(tmp_path: Path) -> None:
    match_path = tmp_path / "match_features.csv"
    config_path = tmp_path / "final_pipeline_missing_model.yaml"
    data_out = tmp_path / "processed"
    table_out = tmp_path / "tables"
    figure_out = tmp_path / "figures"
    _write_tiny_matches(match_path)
    config_path.write_text(
        _tiny_config_text(
            match_path,
            data_out,
            table_out,
            figure_out,
            feature_enabled=False,
            simulation_model_variant="baseline_v2",
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="simulation.model_variant requested `baseline_v2`"):
        run_final_pipeline.main(["--config", str(config_path)])


def test_final_pipeline_writes_per_model_simulation_outputs(tmp_path: Path) -> None:
    match_path = tmp_path / "match_features.csv"
    config_path = tmp_path / "final_pipeline_by_model.yaml"
    data_out = tmp_path / "processed"
    table_out = tmp_path / "tables"
    figure_out = tmp_path / "figures"
    _write_tiny_matches(match_path)
    config_path.write_text(
        _tiny_config_text(
            match_path,
            data_out,
            table_out,
            figure_out,
            feature_enabled=True,
            simulation_model_variant="baseline_v2",
            save_per_model_outputs=True,
        ),
        encoding="utf-8",
    )

    run_final_pipeline.main(["--config", str(config_path)])

    stage_by_model = pd.read_csv(data_out / "final_stage_rates_by_model.csv")
    champion_by_model = pd.read_csv(data_out / "final_champion_rates_by_model.csv")
    diagnostics_by_model = pd.read_csv(data_out / "final_simulation_diagnostics_by_model.csv")

    assert {"model_name", "model_variant", "team", "champion_rate"}.issubset(champion_by_model.columns)
    assert {"model_name", "model_variant", "team", "qualify_rate", "champion_rate"}.issubset(stage_by_model.columns)
    assert {"model_name", "model_variant"}.issubset(diagnostics_by_model.columns)
    assert set(champion_by_model["model_variant"]) == {"baseline_v1", "baseline_v2"}
    assert (table_out / "champion_top15_by_model.csv").exists()
    assert (table_out / "champion_disagreement_table.csv").exists()


def _write_tiny_matches(path: Path) -> None:
    rows = [
        {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "neutral_site": True},
        {"date": "2025-01-02", "team_a": "C", "team_b": "D", "goals_a": 1, "goals_b": 1, "neutral_site": True},
        {"date": "2025-02-01", "team_a": "A", "team_b": "C", "goals_a": 1, "goals_b": 0, "neutral_site": True},
        {"date": "2025-02-02", "team_a": "B", "team_b": "D", "goals_a": 0, "goals_b": 1, "neutral_site": True},
    ]
    pd.DataFrame(rows).to_csv(path, index=False)


def _tiny_config(tmp_path: Path, *, generate_plots: bool) -> dict[str, object]:
    return load_yaml_config(_write_tiny_config_file(tmp_path, generate_plots=generate_plots))


def _write_tiny_config_file(tmp_path: Path, *, generate_plots: bool) -> Path:
    match_path = tmp_path / "match_features.csv"
    _write_tiny_matches(match_path)
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        _tiny_config_text(match_path, tmp_path / "processed", tmp_path / "tables", tmp_path / "figures", generate_plots),
        encoding="utf-8",
    )
    return config_path


def _tiny_config_text(
    match_path: Path,
    data_out: Path,
    table_out: Path,
    figure_out: Path,
    generate_plots: bool = False,
    feature_enabled: bool = False,
    simulation_model_variant: str | None = None,
    save_per_model_outputs: bool = False,
) -> str:
    model_variant_line = f"  model_variant: {simulation_model_variant}\n" if simulation_model_variant else ""
    per_model_line = f"  save_per_model_outputs: {str(save_per_model_outputs).lower()}\n"
    return f"""
inputs:
  match_features: {match_path.as_posix()}
  fixture_prediction_input: {(match_path.parent / 'missing_fixtures.csv').as_posix()}
  allow_placeholder_fixtures: true
outputs:
  data_dir: {data_out.as_posix()}
  reports_tables_dir: {table_out.as_posix()}
  reports_figures_dir: {figure_out.as_posix()}
reporting:
  generate_plots: {str(generate_plots).lower()}
models:
  baseline_poisson:
    enabled: true
    model_name: baseline_poisson
    model_variant: baseline_v1
  feature_baseline:
    enabled: {str(feature_enabled).lower()}
    model_name: feature_aware_baseline_v2
    model_variant: baseline_v2
  bayesian_static:
    enabled: false
    require_bayesian: false
  bayesian_dynamic:
    enabled: false
    require_bayesian: false
evaluation:
  cutoff_dates:
    - '2025-02-01'
simulation:
  n_sims: 1
  random_seed: 42
{model_variant_line}{per_model_line.rstrip()}
posterior:
  draws: 2
artifacts:
  overwrite: true
"""
