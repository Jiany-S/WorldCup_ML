from __future__ import annotations

from pathlib import Path

import pytest

from scripts import (
    analyze_tournament_path_effects,
    audit_feature_redundancy,
    audit_model_realism,
    audit_sportmonks_data,
    backtest_team_strength_model,
    build_team_elo_ratings,
    build_statsbomb_match_metadata,
    build_features,
    build_sportmonks_rolling_features,
    build_sportmonks_team_match_features,
    build_team_strength_indexes,
    build_head_to_head_features,
    build_model_fair_odds,
    build_xg_features,
    check_sportmonks_feature_readiness,
    discover_sportmonks_national_teams,
    evaluate_bayesian_dynamic,
    evaluate_bayesian_static,
    fit_bayesian_dynamic,
    fit_bayesian_static,
    ingest_sample,
    ingest_sportmonks,
    ingest_sportmonks_national_team_history,
    ingest_statsbomb_open_data,
    merge_event_features,
    merge_sportmonks_features,
    merge_team_ratings,
    compare_simple_vs_time_decay_features,
    probe_sportmonks_api,
    predict_bayesian_dynamic,
    predict_bayesian_static,
    run_final_pipeline,
    run_simulation,
    report_sportmonks_wc_team_coverage,
    report_odds_calibration,
    resolve_sportmonks_team_mapping,
    explain_team_strength_predictions,
    simulate_bayesian_dynamic,
    simulate_bayesian_static,
    validate_final_inputs,
    validate_event_data,
    validate_sportmonks_data,
)
from wc26.utils.script_runner import load_csv_frame, load_yaml_config


def test_ingest_parser_defaults_match_existing_paths() -> None:
    args = ingest_sample.build_parser().parse_args([])
    assert Path(args.config).parts[-2:] == ("configs", "data_sources.yaml")
    assert Path(args.output).parts[-3:] == ("data", "interim", "matches_canonical.csv")


def test_build_features_parser_accepts_overrides() -> None:
    args = build_features.build_parser().parse_args(
        ["--config", "custom.yaml", "--input", "matches.csv", "--output", "features.csv"]
    )
    assert args.config == "custom.yaml"
    assert args.input == "matches.csv"
    assert args.output == "features.csv"


def test_build_team_elo_ratings_parser_accepts_cutoffs_and_snapshot_dates() -> None:
    args = build_team_elo_ratings.build_parser().parse_args(
        [
            "--matches",
            "results.csv",
            "--output",
            "team_ratings.csv",
            "--end-date",
            "2026-06-10",
            "--output-start-date",
            "2016-01-01",
            "--snapshot-dates",
            "snapshot_dates.csv",
        ]
    )
    assert args.matches == "results.csv"
    assert args.output == "team_ratings.csv"
    assert args.end_date == "2026-06-10"
    assert args.output_start_date == "2016-01-01"
    assert args.snapshot_dates == "snapshot_dates.csv"


def test_merge_team_ratings_parser_accepts_fixture_rating_output() -> None:
    args = merge_team_ratings.build_parser().parse_args(
        [
            "--matches",
            "match_features.csv",
            "--ratings",
            "ratings.csv",
            "--output",
            "match_features_rated.csv",
            "--fixture-output",
            "fixture_prediction_input_rated.csv",
            "--fixture-as-of-date",
            "2026-06-10",
        ]
    )

    assert args.matches == "match_features.csv"
    assert args.ratings == "ratings.csv"
    assert args.output == "match_features_rated.csv"
    assert args.fixture_output == "fixture_prediction_input_rated.csv"
    assert args.fixture_as_of_date == "2026-06-10"


def test_event_feature_parsers_accept_expected_overrides() -> None:
    validate_args = validate_event_data.build_parser().parse_args(
        ["--events", "events.csv", "--coverage-output", "coverage.csv"]
    )
    xg_args = build_xg_features.build_parser().parse_args(
        ["--events", "events.csv", "--shots-output", "shots.csv", "--team-output", "team_events.csv"]
    )
    merge_args = merge_event_features.build_parser().parse_args(
        ["--matches", "matches.csv", "--team-event-features", "team_events.csv", "--fixture-as-of-date", "2026-06-10"]
    )
    statsbomb_args = ingest_statsbomb_open_data.build_parser().parse_args(
        [
            "--input",
            "events_dir",
            "--output",
            "events.csv",
            "--match-date",
            "2025-01-01",
            "--home-team",
            "A",
            "--away-team",
            "B",
            "--match-metadata",
            "matches.csv",
        ]
    )
    statsbomb_metadata_args = build_statsbomb_match_metadata.build_parser().parse_args(
        [
            "--matches-root",
            "matches_dir",
            "--events-root",
            "events_dir",
            "--output",
            "statsbomb_match_metadata.csv",
            "--missing-output",
            "missing_ids.txt",
        ]
    )
    sportmonks_args = ingest_sportmonks.build_parser().parse_args(
        ["--config", "sportmonks.yaml", "--mode", "trial", "--season-id", "2025", "--dry-run"]
    )
    validate_sportmonks_args = validate_sportmonks_data.build_parser().parse_args(
        ["--input-dir", "interim", "--coverage-output", "sportmonks_coverage.csv"]
    )
    audit_sportmonks_args = audit_sportmonks_data.build_parser().parse_args(
        ["--input-dir", "interim", "--output", "inventory.csv", "--coverage-output", "readiness.csv"]
    )
    sportmonks_team_match_args = build_sportmonks_team_match_features.build_parser().parse_args(
        ["--input-dir", "interim", "--output", "team_match.csv", "--coverage-output", "team_match_coverage.csv"]
    )
    sportmonks_rolling_args = build_sportmonks_rolling_features.build_parser().parse_args(
        [
            "--team-match-features",
            "team_match.csv",
            "--output",
            "rolling.csv",
            "--window-matches",
            "3",
            "--as-of-date",
            "2026-06-10",
            "--weighting-mode",
            "exponential",
        ]
    )
    sportmonks_merge_args = merge_sportmonks_features.build_parser().parse_args(
        ["--rolling-features", "rolling.csv", "--fixture-input", "fixtures.csv", "--output", "enriched.csv"]
    )
    sportmonks_probe_args = probe_sportmonks_api.build_parser().parse_args(
        ["--config", "sportmonks.yaml", "--date-from", "2025-01-01", "--date-to", "2025-01-07", "--sample-size", "2", "--max-calls", "5", "--no-raw"]
    )
    sportmonks_readiness_args = check_sportmonks_feature_readiness.build_parser().parse_args(
        ["--readiness", "readiness.csv", "--team-match-coverage", "coverage.csv", "--rolling-features", "rolling.csv", "--allow-fixtures-only"]
    )
    sportmonks_discovery_args = discover_sportmonks_national_teams.build_parser().parse_args(
        ["--fixture-input", "fixtures.csv", "--config", "sportmonks.yaml", "--max-calls", "3", "--no-raw"]
    )
    sportmonks_resolve_args = resolve_sportmonks_team_mapping.build_parser().parse_args(
        ["--candidates", "candidates.csv", "--manual-mapping", "manual.csv", "--output", "resolved.csv"]
    )
    sportmonks_national_ingest_args = ingest_sportmonks_national_team_history.build_parser().parse_args(
        ["--mapping", "resolved.csv", "--config", "sportmonks.yaml", "--date-from", "2022-01-01", "--date-to", "2026-06-10", "--max-calls", "4", "--no-raw"]
    )
    sportmonks_wc_coverage_args = report_sportmonks_wc_team_coverage.build_parser().parse_args(
        ["--fixture-input", "fixtures.csv", "--mapping", "resolved.csv", "--rolling-features", "rolling.csv", "--output", "coverage.md"]
    )
    strength_index_args = build_team_strength_indexes.build_parser().parse_args(
        ["--as-of-date", "2026-06-10", "--output", "indexes.csv", "--report", "indexes.md"]
    )
    redundancy_args = audit_feature_redundancy.build_parser().parse_args(
        ["--rolling-features", "rolling.csv", "--indexes", "indexes.csv", "--output", "redundancy.md", "--corr-output", "corr.csv"]
    )
    h2h_args = build_head_to_head_features.build_parser().parse_args(
        ["--team-match-features", "team_match.csv", "--fixture-input", "fixtures.csv", "--output", "h2h.csv", "--report", "h2h.md"]
    )
    decay_compare_args = compare_simple_vs_time_decay_features.build_parser().parse_args(
        ["--simple-rolling", "simple.csv", "--time-decay-rolling", "decay.csv", "--indexes", "indexes.csv", "--output", "compare.md"]
    )
    strength_backtest_args = backtest_team_strength_model.build_parser().parse_args(
        ["--date-splits", "2024-01-01,2025-01-01", "--output", "backtest.md", "--metrics-output", "metrics.csv"]
    )
    strength_explain_args = explain_team_strength_predictions.build_parser().parse_args(
        ["--output", "explain.md", "--csv-output", "explain.csv"]
    )
    fair_odds_args = build_model_fair_odds.build_parser().parse_args(
        ["--predictions", "preds.csv", "--output", "odds.csv", "--margin-pct", "6"]
    )
    odds_calibration_args = report_odds_calibration.build_parser().parse_args(
        ["--backtest", "metrics.csv", "--predictions", "predictions.csv", "--output", "odds_cal.md"]
    )
    realism_args = audit_model_realism.build_parser().parse_args(["--output", "realism.md", "--csv-output", "realism.csv"])
    path_effects_args = analyze_tournament_path_effects.build_parser().parse_args(["--output", "paths.md", "--csv-output", "paths.csv"])

    assert validate_args.events == "events.csv"
    assert xg_args.shots_output == "shots.csv"
    assert merge_args.fixture_as_of_date == "2026-06-10"
    assert statsbomb_metadata_args.matches_root == "matches_dir"
    assert statsbomb_metadata_args.missing_output == "missing_ids.txt"
    assert sportmonks_args.config == "sportmonks.yaml"
    assert sportmonks_args.dry_run is True
    assert validate_sportmonks_args.coverage_output == "sportmonks_coverage.csv"
    assert audit_sportmonks_args.output == "inventory.csv"
    assert sportmonks_team_match_args.coverage_output == "team_match_coverage.csv"
    assert sportmonks_rolling_args.window_matches == 3
    assert sportmonks_rolling_args.weighting_mode == "exponential"
    assert sportmonks_merge_args.output == "enriched.csv"
    assert sportmonks_probe_args.max_calls == 5
    assert sportmonks_readiness_args.allow_fixtures_only is True
    assert sportmonks_discovery_args.max_calls == 3
    assert sportmonks_resolve_args.output == "resolved.csv"
    assert sportmonks_national_ingest_args.output_prefix == "sportmonks_national"
    assert sportmonks_wc_coverage_args.output == "coverage.md"
    assert strength_index_args.output == "indexes.csv"
    assert redundancy_args.corr_output == "corr.csv"
    assert h2h_args.output == "h2h.csv"
    assert decay_compare_args.output == "compare.md"
    assert strength_backtest_args.metrics_output == "metrics.csv"
    assert strength_explain_args.csv_output == "explain.csv"
    assert fair_odds_args.output == "odds.csv"
    assert odds_calibration_args.output == "odds_cal.md"
    assert odds_calibration_args.predictions == "predictions.csv"
    assert realism_args.csv_output == "realism.csv"
    assert path_effects_args.output == "paths.md"
    assert statsbomb_args.input == "events_dir"
    assert statsbomb_args.home_team == "A"
    assert statsbomb_args.away_team == "B"
    assert statsbomb_args.match_metadata == "matches.csv"


def test_run_simulation_parser_accepts_numeric_overrides() -> None:
    args = run_simulation.build_parser().parse_args(["--n-sims", "25", "--seed", "9"])
    assert args.n_sims == 25
    assert args.seed == 9


def test_run_final_pipeline_parser_accepts_config_override() -> None:
    args = run_final_pipeline.build_parser().parse_args(["--config", "final.yaml"])
    assert args.config == "final.yaml"


def test_final_reporting_helper_modules_import_cleanly() -> None:
    from wc26.reporting.champion_decomposition import champion_decomposition, pairwise_strength_rank, suspicion_flags
    from wc26.reporting.model_card import write_model_card
    from wc26.data.training_universe import apply_training_universe

    assert callable(champion_decomposition)
    assert callable(pairwise_strength_rank)
    assert callable(suspicion_flags)
    assert callable(write_model_card)
    assert callable(apply_training_universe)


def test_run_final_pipeline_uses_extracted_reporting_helpers() -> None:
    assert run_final_pipeline.build_champion_decomposition.__module__ == "wc26.reporting.champion_decomposition"
    assert run_final_pipeline.write_model_card.__module__ == "wc26.reporting.model_card"


def test_validate_final_inputs_parser_accepts_overrides() -> None:
    args = validate_final_inputs.build_parser().parse_args(
        ["--config", "final.yaml", "--matches", "matches.csv", "--fixtures", "fixtures.csv"]
    )
    assert args.config == "final.yaml"
    assert args.matches == "matches.csv"
    assert args.fixtures == "fixtures.csv"


def test_bayesian_static_fit_parser_accepts_smoke_overrides() -> None:
    args = fit_bayesian_static.build_parser().parse_args(
        ["--config", "bayes.yaml", "--draws", "4", "--tune", "3", "--chains", "1", "--target-accept", "0.8"]
    )
    assert args.config == "bayes.yaml"
    assert args.draws == 4
    assert args.tune == 3
    assert args.chains == 1
    assert args.target_accept == 0.8


def test_bayesian_static_predict_parser_accepts_fixture_override() -> None:
    args = predict_bayesian_static.build_parser().parse_args(
        ["--fixtures", "fixtures.csv", "--posterior-draws", "6"]
    )
    assert args.fixtures == "fixtures.csv"
    assert args.posterior_draws == 6


def test_bayesian_static_evaluate_parser_accepts_cutoff_dates() -> None:
    args = evaluate_bayesian_static.build_parser().parse_args(
        ["--cutoff-date", "2025-01-01", "--cutoff-date", "2025-02-01"]
    )
    assert args.cutoff_date == ["2025-01-01", "2025-02-01"]


def test_bayesian_static_simulation_parser_accepts_outputs() -> None:
    args = simulate_bayesian_static.build_parser().parse_args(
        ["--posterior-draws", "draws.csv", "--stage-output", "stage.csv", "--n-sims", "3", "--seed", "4"]
    )
    assert args.posterior_draws == "draws.csv"
    assert args.stage_output == "stage.csv"
    assert args.n_sims == 3
    assert args.seed == 4


def test_bayesian_dynamic_parsers_accept_smoke_overrides() -> None:
    fit_args = fit_bayesian_dynamic.build_parser().parse_args(["--draws", "4"])
    predict_args = predict_bayesian_dynamic.build_parser().parse_args(["--posterior-draws", "4"])
    eval_args = evaluate_bayesian_dynamic.build_parser().parse_args(["--cutoff-date", "2025-01-01"])
    sim_args = simulate_bayesian_dynamic.build_parser().parse_args(["--n-sims", "4"])

    assert fit_args.draws == 4
    assert predict_args.posterior_draws == 4
    assert eval_args.cutoff_date == ["2025-01-01"]
    assert sim_args.n_sims == 4


def test_load_yaml_config_raises_clear_error_for_missing_file(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.yaml"
    with pytest.raises(FileNotFoundError, match="Could not load config file"):
        load_yaml_config(missing_path)


def test_load_csv_frame_raises_clear_error_for_missing_file(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.csv"
    with pytest.raises(FileNotFoundError, match="Could not load CSV file"):
        load_csv_frame(missing_path)
