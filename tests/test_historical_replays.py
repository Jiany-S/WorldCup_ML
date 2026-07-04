from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from scripts.build_squad_quality_features import build_squad_quality_features, write_squad_quality_coverage_report
from scripts.build_fifa_ranking_features import build_fifa_ranking_features
from scripts.compare_historical_replay_models import compare_models, write_report
from scripts.run_final_pipeline import build_parser as build_final_pipeline_parser
from scripts.search_calibrated_ensemble_v2_weights import evaluate_grid, write_weight_search_report
import scripts.search_calibrated_ensemble_v2_weights as weight_search
from scripts.audit_rating_prior_sources import build_rating_prior_audit, write_audit_report
from scripts.replay_historical_world_cups import (
    RATING_PRIOR_SOURCES,
    load_training_matches,
    load_world_cup_inputs,
    missing_rating_source_reason,
    prepare_rating_prior_features,
    prepare_fixture_features,
    run_replays,
    simulate_historical_replay,
    write_replay_summary,
)
from wc26.evaluation.tournament_replay_metrics import match_replay_metrics, tournament_replay_metrics
from wc26.models.calibrated_ensemble import CalibratedEnsembleV2Model
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel
from wc26.schemas.historical_world_cup import validate_historical_world_cup_pack


def test_historical_fixture_loading_uses_nested_year_schema(tmp_path: Path) -> None:
    year_dir = tmp_path / "2014"
    year_dir.mkdir(parents=True)
    _write_minimal_world_cup(year_dir)

    loaded, status = load_world_cup_inputs(tmp_path, 2014)

    assert status == "loaded"
    assert loaded is not None
    assert set(loaded) == {"fixtures", "teams", "actual", "features"}
    assert loaded["fixtures"]["fixture_id"].tolist()[0] == "m1"


def test_training_matches_are_strictly_before_tournament_start(tmp_path: Path) -> None:
    path = tmp_path / "matches.csv"
    pd.DataFrame(
        [
            {"date": "2014-06-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"date": "2014-06-12", "team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 0},
        ]
    ).to_csv(path, index=False)

    out = load_training_matches(path, pd.Timestamp("2014-06-12"))

    assert len(out) == 1
    assert out["date"].max() < pd.Timestamp("2014-06-12")


def test_replay_metrics_compute_champion_and_stage_probabilities() -> None:
    predictions = pd.DataFrame(
        [
            {
                "fixture_id": "f",
                "lambda_a": 1.4,
                "lambda_b": 0.8,
                "p_team_a_win": 0.55,
                "p_draw": 0.25,
                "p_team_b_win": 0.20,
            }
        ]
    )
    actual = pd.DataFrame(
        [
            {"fixture_id": "f", "stage": "final", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 1},
        ]
    )
    stage_rates = pd.DataFrame(
        [
            {"team": "A", "qualify_rate": 1.0, "reach_quarter_final_rate": 1.0, "reach_semi_final_rate": 1.0, "reach_final_rate": 0.9, "champion_rate": 0.4},
            {"team": "B", "qualify_rate": 1.0, "reach_quarter_final_rate": 1.0, "reach_semi_final_rate": 1.0, "reach_final_rate": 0.8, "champion_rate": 0.2},
        ]
    )

    match_metrics = match_replay_metrics(predictions, actual)
    tournament_metrics = tournament_replay_metrics(stage_rates, stage_rates[["team", "champion_rate"]], actual)

    assert match_metrics["match_log_loss"] > 0
    assert tournament_metrics["actual_champion_probability"] == 0.4
    assert tournament_metrics["actual_runner_up_reach_final_probability"] == 0.8


def test_regularized_worldcup_poisson_produces_positive_lambdas() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "team_a_rating": 1800, "team_b_rating": 1600},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1, "team_a_rating": 1600, "team_b_rating": 1500},
            {"team_a": "A", "team_b": "C", "goals_a": 3, "goals_b": 1, "team_a_rating": 1800, "team_b_rating": 1500},
            {"team_a": "C", "team_b": "B", "goals_a": 0, "goals_b": 1, "team_a_rating": 1500, "team_b_rating": 1600},
        ]
        * 3
    )

    model = RegularizedWorldCupPoissonModel().fit(matches)
    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True, context={"team_a_rating": 1800, "team_b_rating": 1600})

    assert lambda_a > 0
    assert lambda_b > 0


def test_calibrated_ensemble_v2_produces_positive_lambdas() -> None:
    model = CalibratedEnsembleV2Model().fit(_synthetic_training_matches())

    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True, context={"team_a_rating": 1800, "team_b_rating": 1600})

    assert lambda_a > 0
    assert lambda_b > 0


def test_calibrated_ensemble_v2_normalizes_weights() -> None:
    model = CalibratedEnsembleV2Model(regularized_weight=5, calibrated_v1_weight=3, baseline_weight=2)

    weights = model.normalized_weights()

    assert abs(sum(weights.values()) - 1.0) < 1e-12
    assert weights["regularized"] == 0.5
    assert weights["calibrated_v1"] == 0.3
    assert weights["baseline"] == 0.2


def test_calibrated_ensemble_v2_handles_missing_optional_components() -> None:
    model = CalibratedEnsembleV2Model(calibrated_v1_model=None, baseline_model=None).fit(_synthetic_training_matches())

    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True, context={})

    assert lambda_a > 0
    assert lambda_b > 0
    assert model.normalized_weights() == {"regularized": 1.0}


def test_prepare_fixture_features_merges_squad_features_without_team_hardcoding() -> None:
    fixtures = pd.DataFrame([{"fixture_id": "f", "date": "2014-06-12", "stage": "group", "group": "A", "team_a": "A", "team_b": "B"}])
    features = pd.DataFrame(
        [
            {"team": "A", "squad_value": 10, "fifa_rank": 1},
            {"team": "B", "squad_value": 5, "fifa_rank": 2},
        ]
    )

    out = prepare_fixture_features(fixtures, features)

    assert out.loc[0, "team_a_squad_value"] == 10
    assert out.loc[0, "team_b_squad_value"] == 5


def test_squad_quality_builder_writes_expected_columns(tmp_path: Path) -> None:
    src = tmp_path / "squad.csv"
    out = tmp_path / "out.csv"
    pd.DataFrame([{"team": "A", "squad_value": 100}]).to_csv(src, index=False)

    frame = build_squad_quality_features(src, out, year=2018)

    assert out.exists()
    assert frame.loc[0, "year"] == 2018
    assert "champions_league_players" in frame.columns
    assert "has_squad_value" in frame.columns
    assert frame.loc[0, "has_squad_value"] is True or bool(frame.loc[0, "has_squad_value"])


def test_squad_quality_builder_handles_missing_optional_columns_and_writes_report(tmp_path: Path) -> None:
    src = tmp_path / "squad.csv"
    out = tmp_path / "out.csv"
    report = tmp_path / "coverage.md"
    pd.DataFrame([{"team": "A"}]).to_csv(src, index=False)

    frame = build_squad_quality_features(src, out, year=2022)
    write_squad_quality_coverage_report([frame], report)

    assert frame.loc[0, "squad_quality_coverage_score"] == 0
    assert report.exists()
    assert "Teams With Missing Squad-Quality Data" in report.read_text(encoding="utf-8")


def test_model_comparison_report_writes_successfully(tmp_path: Path) -> None:
    metrics = pd.DataFrame(
        [
            {
                "year": 2018,
                "model_variant": "baseline_v2",
                "status": "ok",
                "match_log_loss": 0.9,
                "average_probability_assigned_to_actual_stage": 0.4,
                "actual_champion_probability": 0.2,
                "overconfidence_score": 0.1,
            }
        ]
    )
    summary = compare_models(metrics)
    report = tmp_path / "report.md"

    write_report(metrics, summary, report)

    assert report.exists()
    assert "baseline_v2" in report.read_text(encoding="utf-8")


def test_replay_runner_skips_missing_historical_data(tmp_path: Path) -> None:
    class Args:
        years = "2010"
        n_sims = 5
        models = "baseline_v2"
        historical_root = str(tmp_path / "missing")
        match_features = str(tmp_path / "matches.csv")
        output_dir = str(tmp_path / "out")
        report_dir = str(tmp_path / "reports")
        seed = 42

    metrics = run_replays(Args())

    assert metrics.loc[0, "status"] == "skipped"
    assert (tmp_path / "out" / "replay_metrics.csv").exists()


def test_validator_rejects_duplicate_fixture_ids(tmp_path: Path) -> None:
    year_dir = tmp_path / "2014"
    year_dir.mkdir(parents=True)
    _write_minimal_world_cup(year_dir)
    fixtures = pd.read_csv(year_dir / "fixtures.csv")
    fixtures = pd.concat([fixtures, fixtures], ignore_index=True)

    result = validate_historical_world_cup_pack(
        fixtures,
        pd.read_csv(year_dir / "teams.csv"),
        pd.read_csv(year_dir / "actual_results.csv"),
        pd.read_csv(year_dir / "pre_tournament_features.csv"),
        tournament_start=pd.Timestamp("2014-06-12"),
    )

    assert not result.ok
    assert "duplicate fixture_id" in result.errors[0]


def test_committed_2022_historical_pack_validates() -> None:
    root = Path("data/historical/world_cups/2022")
    loaded, status = load_world_cup_inputs(root.parent, 2022)

    assert status == "loaded"
    assert loaded is not None
    assert len(loaded["fixtures"]) == 64
    assert len(loaded["teams"]) == 32


def test_committed_2018_historical_pack_validates() -> None:
    root = Path("data/historical/world_cups/2018")
    loaded, status = load_world_cup_inputs(root.parent, 2018)

    assert status == "loaded"
    assert loaded is not None
    assert len(loaded["fixtures"]) == 64
    assert len(loaded["teams"]) == 32


def test_committed_2014_and_2010_historical_packs_validate() -> None:
    for year in (2014, 2010):
        loaded, status = load_world_cup_inputs(Path("data/historical/world_cups"), year)
        assert status == "loaded"
        assert loaded is not None
        assert len(loaded["fixtures"]) == 64
        assert len(loaded["teams"]) == 32
        assert len(loaded["actual"]) == 64
        assert len(loaded["features"]) == 32


def test_2018_replay_runs_without_skipped_status(tmp_path: Path) -> None:
    class Args:
        years = "2018"
        n_sims = 5
        models = "baseline_v2"
        historical_root = "data/historical/world_cups"
        match_features = "data/processed/match_features_rated.csv"
        output_dir = str(tmp_path / "out")
        report_dir = str(tmp_path / "reports")
        seed = 42

    metrics = run_replays(Args())

    assert metrics.loc[0, "status"] == "ok"
    assert int(metrics.loc[0, "training_rows"]) > 0


def test_2014_and_2010_replay_runs_without_skipped_status(tmp_path: Path) -> None:
    class Args:
        years = "2014,2010"
        n_sims = 3
        models = "baseline_v2"
        rating_prior_sources = "internal_rating"
        strict_rating_source = False
        historical_root = "data/historical/world_cups"
        match_features = "data/processed/match_features_rated.csv"
        output_dir = str(tmp_path / "out")
        report_dir = str(tmp_path / "reports")
        seed = 42

    metrics = run_replays(Args())

    assert set(metrics["year"]) == {2014, 2010}
    assert set(metrics["status"]) == {"ok"}


def test_calibrated_ensemble_v2_replay_runs_one_year(tmp_path: Path) -> None:
    class Args:
        years = "2022"
        n_sims = 2
        models = "calibrated_ensemble_v2"
        rating_prior_sources = "internal_rating"
        strict_rating_source = False
        historical_root = "data/historical/world_cups"
        match_features = "data/processed/match_features_rated.csv"
        output_dir = str(tmp_path / "out")
        report_dir = str(tmp_path / "reports")
        seed = 42

    metrics = run_replays(Args())

    assert metrics.loc[0, "status"] == "ok"
    assert metrics.loc[0, "model_variant"] == "calibrated_ensemble_v2"


def test_weight_search_script_writes_outputs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        weight_search,
        "grid_rows",
        lambda: [
            {
                "regularized_weight": 0.5,
                "calibrated_v1_weight": 0.3,
                "baseline_weight": 0.2,
                "edge_shrinkage": 0.85,
                "max_log_edge": 0.30,
            }
        ],
    )

    class Args:
        years = "2022"
        n_sims = 2
        historical_root = "data/historical/world_cups"
        match_features = "data/processed/match_features_rated.csv"
        output = str(tmp_path / "weights.csv")
        report = str(tmp_path / "weights.md")
        seed = 42

    results = evaluate_grid(Args())
    results.to_csv(Args.output, index=False)
    write_weight_search_report(results, Args.report)

    assert Path(Args.output).exists()
    assert Path(Args.report).exists()
    assert results.loc[0, "completed_years"] == 1
    assert "Best By Log Loss" in Path(Args.report).read_text(encoding="utf-8")


def test_missing_fifa_rankings_produce_skipped_rating_source(tmp_path: Path) -> None:
    class Args:
        years = "2022"
        n_sims = 2
        models = "baseline_v2"
        rating_prior_sources = "fifa_rank"
        strict_rating_source = False
        historical_root = "data/historical/world_cups"
        match_features = "data/processed/match_features_rated.csv"
        output_dir = str(tmp_path / "out")
        report_dir = str(tmp_path / "reports")
        seed = 42

    metrics = run_replays(Args())

    assert metrics.loc[0, "status"] == "skipped"
    assert "rating_prior_source=fifa_rank" in metrics.loc[0, "skip_reason"]


def test_fifa_ranking_feature_builder_scores_direction_correctly(tmp_path: Path) -> None:
    rankings = tmp_path / "rankings.csv"
    features = tmp_path / "features.csv"
    output = tmp_path / "out.csv"
    report = tmp_path / "report.md"
    pd.DataFrame(
        [
            {"team": "A", "fifa_rank": 1, "fifa_points": 1700, "ranking_date": "2022-10-01", "source": "manual", "notes": ""},
            {"team": "B", "fifa_rank": 20, "fifa_points": 1200, "ranking_date": "2022-10-01", "source": "manual", "notes": ""},
        ]
    ).to_csv(rankings, index=False)
    pd.DataFrame([{"team": "A"}, {"team": "B"}]).to_csv(features, index=False)

    out = build_fifa_ranking_features(rankings, features, output, report, year=2022)

    score_a = out.loc[out["team"].eq("A")].iloc[0]
    score_b = out.loc[out["team"].eq("B")].iloc[0]
    assert score_a["fifa_rank_score"] > score_b["fifa_rank_score"]
    assert score_a["fifa_points_score"] > score_b["fifa_points_score"]
    assert report.exists()


def test_rating_prior_source_variants_do_not_overwrite_internal_rating() -> None:
    fixtures = pd.DataFrame([{"fixture_id": "f", "date": "2022-01-01", "stage": "group", "group": "A", "team_a": "A", "team_b": "B"}])
    features = pd.DataFrame(
        [
            {"team": "A", "elo_rating": 1800, "fifa_rank": 1, "fifa_points": 1700},
            {"team": "B", "elo_rating": 1600, "fifa_rank": 20, "fifa_points": 1200},
        ]
    )

    internal = prepare_rating_prior_features(fixtures, features, rating_prior_source="internal_rating")
    fifa = prepare_rating_prior_features(fixtures, features, rating_prior_source="fifa_rank")

    assert internal.loc[0, "team_a_rating"] == 1800
    assert pd.isna(fifa.loc[0, "team_a_elo_rating"])
    assert fifa.loc[0, "team_a_rating_rank"] == 1


def test_rating_audit_report_writes(tmp_path: Path) -> None:
    metrics = pd.DataFrame(
        [
            {"year": 2022, "model_variant": "baseline_v2", "rating_prior_source": "internal_rating", "status": "ok", "match_log_loss": 1.0, "match_brier_score": 0.5, "average_probability_assigned_to_actual_stage": 0.4, "actual_champion_probability": 0.1, "actual_runner_up_reach_final_probability": 0.2},
            {"year": 2022, "model_variant": "baseline_v2", "rating_prior_source": "fifa_rank", "status": "skipped", "skip_reason": "missing"},
        ]
    )
    audit = build_rating_prior_audit(metrics, tmp_path)
    report = tmp_path / "audit.md"

    write_audit_report(audit, report)

    assert report.exists()
    assert "Skipped Rating Sources" in report.read_text(encoding="utf-8")


def test_replay_summary_includes_team_strength_fallback_warning(tmp_path: Path) -> None:
    metrics = pd.DataFrame(
        [
            {
                "year": 2018,
                "model_variant": "team_strength_v1",
                "status": "ok",
                "skip_reason": "",
                "model_warning": "team_strength_v1 fallback active: no historical team-strength index found for 2018; predictions equal baseline_v2.",
                "match_log_loss": 1.0,
                "actual_champion_probability": 0.1,
                "actual_runner_up_reach_final_probability": 0.1,
                "actual_semi_finalists_reach_semi_probability": 0.1,
                "average_probability_assigned_to_actual_stage": 0.1,
            }
        ]
    )
    report = tmp_path / "summary.md"

    write_replay_summary(metrics, report, tmp_path / "out", tmp_path / "reports")

    assert "team_strength_v1 fallback active" in report.read_text(encoding="utf-8")


def test_historical_pre_tournament_features_do_not_use_future_as_of_dates() -> None:
    for year, start in [(2018, pd.Timestamp("2018-06-14")), (2022, pd.Timestamp("2022-11-20"))]:
        features = pd.read_csv(Path("data/historical/world_cups") / str(year) / "pre_tournament_features.csv")
        for col in features.columns:
            if "date" not in col.lower() and "as_of" not in col.lower():
                continue
            values = pd.to_datetime(features[col], errors="coerce").dropna()
            assert values.empty or values.lt(start).all()


def test_32_team_historical_replay_produces_tournament_stage_rates() -> None:
    fixtures = _synthetic_32_team_group_predictions()
    model = _FlatReplayModel()

    stage_rates, champion_rates = simulate_historical_replay(fixtures, n_sims=25, seed=1, model=model, feature_source=pd.DataFrame())

    assert abs(champion_rates["champion_rate"].sum() - 1.0) < 1e-9
    assert abs(stage_rates["reach_final_rate"].sum() - 2.0) < 1e-9
    assert stage_rates["reach_semi_final_rate"].sum() == 4.0


def test_2026_final_pipeline_cli_remains_available() -> None:
    args = build_final_pipeline_parser().parse_args(["--config", "configs/final_pipeline_report_team_strength_full.yaml"])

    assert args.config == "configs/final_pipeline_report_team_strength_full.yaml"


def test_calibrated_ensemble_v2_final_pipeline_config_cli_available() -> None:
    args = build_final_pipeline_parser().parse_args(["--config", "configs/final_pipeline_report_calibrated_ensemble_v2_full.yaml"])

    assert args.config == "configs/final_pipeline_report_calibrated_ensemble_v2_full.yaml"


def _write_minimal_world_cup(year_dir: Path) -> None:
    pd.DataFrame(
        [
            {"fixture_id": "m1", "date": "2014-06-12", "stage": "group", "group": "A", "team_a": "A", "team_b": "B", "neutral_site": True},
        ]
    ).to_csv(year_dir / "fixtures.csv", index=False)
    pd.DataFrame([{"team": "A"}, {"team": "B"}]).to_csv(year_dir / "teams.csv", index=False)
    pd.DataFrame([{"fixture_id": "m1", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0}]).to_csv(
        year_dir / "actual_results.csv",
        index=False,
    )
    pd.DataFrame([{"team": "A", "fifa_rank": 1}, {"team": "B", "fifa_rank": 2}]).to_csv(
        year_dir / "pre_tournament_features.csv",
        index=False,
    )


class _FlatReplayModel:
    def predict_score_rates(self, team_a: str, team_b: str, neutral_site: bool = True, context: dict | None = None) -> tuple[float, float]:
        return 1.1, 1.0


def _synthetic_32_team_group_predictions() -> pd.DataFrame:
    rows = []
    fixture_id = 1
    for group in "ABCDEFGH":
        teams = [f"{group}{idx}" for idx in range(1, 5)]
        for i in range(4):
            for j in range(i + 1, 4):
                rows.append(
                    {
                        "fixture_id": f"f{fixture_id}",
                        "date": "2022-11-20",
                        "stage": "group",
                        "group": group,
                        "team_a": teams[i],
                        "team_b": teams[j],
                        "neutral_site": True,
                        "lambda_a": 1.1,
                        "lambda_b": 1.0,
                        "p_team_a_win": 0.37,
                        "p_draw": 0.30,
                        "p_team_b_win": 0.33,
                    }
                )
                fixture_id += 1
    return pd.DataFrame(rows)


def _synthetic_training_matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "team_a_rating": 1800, "team_b_rating": 1600},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1, "team_a_rating": 1600, "team_b_rating": 1500},
            {"team_a": "A", "team_b": "C", "goals_a": 3, "goals_b": 1, "team_a_rating": 1800, "team_b_rating": 1500},
            {"team_a": "C", "team_b": "B", "goals_a": 0, "goals_b": 1, "team_a_rating": 1500, "team_b_rating": 1600},
        ]
        * 3
    )
