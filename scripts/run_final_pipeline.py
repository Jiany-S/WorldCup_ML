"""Run the final reproducible Sprint 5 prediction workflow."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.evaluation.backtesting import run_chronological_backtest
from wc26.evaluation.calibration import TemperatureCalibrator, all_outcome_calibration_bins, calibration_bins, confidence_calibration_bins
from wc26.evaluation.metrics import PROBABILITY_COLUMNS, score_prediction_table
from wc26.evaluation.diagnostics import final_pipeline_diagnostic_summary
from wc26.evaluation.model_comparison import build_model_comparison_table
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel, CalibratedEnsembleV2Model
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel
from wc26.models.score_rate_temperature import ScoreRateTemperatureModel
from wc26.models.training_universe_wrapper import TrainingUniverseModelWrapper
from wc26.data.training_universe import (
    TrainingUniverseConfig,
    apply_training_universe,
    training_universe_summary,
    write_training_universe_report,
)
from wc26.reporting.champion_decomposition import (
    champion_decomposition as build_champion_decomposition,
    champion_disagreement,
    champion_top15_by_model,
    combine_strength_sources,
    opponent_frequencies_from_traces,
    pairwise_strength_rank,
    suspicion_flags as build_suspicion_flags,
    team_strength_rank,
)
from wc26.reporting.model_card import write_model_card
from wc26.models.regularized_team_strength import TeamStrengthCoefficients, TeamStrengthModel
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel
from wc26.models.sportmonks_enrichment import SportmonksEnrichedBaselineModel, SportmonksEnrichmentConfig
from wc26.reporting.plots import calibration_plot, champion_probability_bar_plot, stage_probability_plot
from wc26.reporting.tables import champion_probability_table, metric_comparison_table, top_stage_probability_table
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.dynamic_tournament import simulate_dynamic_tournament
from wc26.simulation.posterior import (
    build_posterior_knockout_rate_model,
    ensure_fixture_ids,
    posterior_simulation_consistency_note,
    simulate_tournament_from_posterior_draws,
)
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


KNOCKOUT_OPPONENT_COLUMNS = {
    "round_of_32": "round_of_32_opponent",
    "round_of_16": "round_of_16_opponent",
    "quarter_final": "quarter_final_opponent",
    "semi_final": "semi_final_opponent",
    "final": "final_opponent",
}


REAL_FIXTURE_REQUIRED_MESSAGE = (
    "Credible final predictions require a real fixture_prediction_input.csv. "
    "Placeholder fixtures are only for smoke testing."
)

BAYESIAN_DEPENDENCY_MESSAGE = (
    "Bayesian final pipeline variants require optional dependencies. "
    "Install them with `pip install -r requirements-bayes.txt`."
)

REPORT_DEPENDENCY_MESSAGE = (
    "Final report plot generation requires matplotlib. "
    "Install it with `pip install -r requirements-report.txt` or set reporting.generate_plots: false."
)

SIMULATION_VARIANT_ALIASES = {
    "bayesian_dynamic": "dynamic_bayesian",
}


def _section(config: dict[str, Any], name: str) -> dict[str, Any]:
    return dict(config.get(name, {}))


def _enabled(config: dict[str, Any], name: str) -> bool:
    return parse_bool(_section(_section(config, "models"), name).get("enabled", False))


def _report_dirs(config: dict[str, Any]) -> tuple[Path, Path, Path]:
    outputs = _section(config, "outputs")
    data_out = ROOT / str(outputs.get("data_dir", "data/processed"))
    table_out = ROOT / str(outputs.get("reports_tables_dir", "reports/tables"))
    figure_out = ROOT / str(outputs.get("reports_figures_dir", "reports/figures"))
    data_out.mkdir(parents=True, exist_ok=True)
    table_out.mkdir(parents=True, exist_ok=True)
    figure_out.mkdir(parents=True, exist_ok=True)
    return data_out, table_out, figure_out


def _artifact_overwrite(config: dict[str, Any]) -> bool:
    return parse_bool(_section(config, "artifacts").get("overwrite", True))


def _cutoff_dates(config: dict[str, Any]) -> list[str]:
    raw = _section(config, "evaluation").get("cutoff_dates", [])
    if isinstance(raw, str):
        return [raw]
    return [str(value) for value in raw]


def _model_labels(model_cfg: dict[str, Any], fallback: str) -> tuple[str, str]:
    model_name = str(model_cfg.get("model_name", fallback))
    model_variant = str(model_cfg.get("model_variant", model_name))
    return model_name, model_variant


def _feature_baseline_params(model_cfg: dict[str, Any]) -> dict[str, float]:
    """Extract optional FeatureAwareBaselineModel calibration parameters."""
    param_names = ("form_weight", "defense_weight", "rating_weight", "rank_weight", "max_log_adjustment")
    return {name: float(model_cfg[name]) for name in param_names if name in model_cfg}


def _sportmonks_enriched_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract Sportmonks-enriched baseline parameters from config."""
    params = _feature_baseline_params(model_cfg)
    sportmonks_names = (
        "sportmonks_goals_weight",
        "sportmonks_defense_weight",
        "sportmonks_xg_weight",
        "sportmonks_shots_weight",
        "sportmonks_shots_on_target_weight",
        "sportmonks_max_log_adjustment",
        "sportmonks_min_team_coverage",
    )
    values = {name: float(model_cfg[name]) for name in sportmonks_names if name in model_cfg}
    if values:
        params["sportmonks_config"] = SportmonksEnrichmentConfig(
            goals_weight=values.get("sportmonks_goals_weight", SportmonksEnrichmentConfig.goals_weight),
            defense_weight=values.get("sportmonks_defense_weight", SportmonksEnrichmentConfig.defense_weight),
            xg_weight=values.get("sportmonks_xg_weight", SportmonksEnrichmentConfig.xg_weight),
            shots_weight=values.get("sportmonks_shots_weight", SportmonksEnrichmentConfig.shots_weight),
            shots_on_target_weight=values.get(
                "sportmonks_shots_on_target_weight",
                SportmonksEnrichmentConfig.shots_on_target_weight,
            ),
            max_log_adjustment=values.get(
                "sportmonks_max_log_adjustment",
                SportmonksEnrichmentConfig.max_log_adjustment,
            ),
            min_team_coverage=values.get("sportmonks_min_team_coverage", SportmonksEnrichmentConfig.min_team_coverage),
        )
    return params


def _team_strength_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract explicit team-strength v1 parameters from config."""
    params: dict[str, Any] = {}
    if "index_path" in model_cfg:
        params["index_path"] = str(model_cfg["index_path"])
    coeff_names = {
        "team_strength_intercept": "intercept",
        "team_strength_attack": "attack",
        "team_strength_defense": "defense",
        "team_strength_form": "form",
        "team_strength_pressure": "pressure",
        "team_strength_rating_prior": "rating_prior",
        "team_strength_home_advantage": "home_advantage",
        "team_strength_max_log_adjustment": "max_log_adjustment",
        "team_strength_h2h_max_log_adjustment": "h2h_max_log_adjustment",
    }
    values = {target: float(model_cfg[source]) for source, target in coeff_names.items() if source in model_cfg}
    if values:
        params["coefficients"] = TeamStrengthCoefficients(**values)
    return params


def _calibrated_ensemble_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract calibrated ensemble parameters from config."""
    params: dict[str, Any] = {}
    if "index_path" in model_cfg:
        params["team_strength_model"] = TeamStrengthModel(index_path=str(model_cfg["index_path"]))
    for name in ("baseline_weight", "team_strength_weight", "sportmonks_weight", "edge_shrinkage", "max_log_edge"):
        if name in model_cfg:
            params[name] = float(model_cfg[name])
    if parse_bool(model_cfg.get("include_sportmonks", False)):
        params["sportmonks_model"] = SportmonksEnrichedBaselineModel()
    if "model_name" in model_cfg:
        params["model_name"] = str(model_cfg["model_name"])
    if "model_variant" in model_cfg:
        params["model_variant"] = str(model_cfg["model_variant"])
    return params


def _calibrated_ensemble_v2_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract calibrated ensemble v2 parameters from config."""
    baseline_params = _feature_baseline_params(model_cfg)
    baseline_model = FeatureAwareBaselineModel(**baseline_params)
    team_strength_model = TeamStrengthModel(index_path=str(model_cfg["index_path"])) if "index_path" in model_cfg else TeamStrengthModel()
    regularized_params = _regularized_worldcup_poisson_params(model_cfg)
    params: dict[str, Any] = {
        "regularized_model": RegularizedWorldCupPoissonModel(**regularized_params),
        "baseline_model": baseline_model,
        "calibrated_v1_model": CalibratedEnsembleModel(
            baseline_model=FeatureAwareBaselineModel(**baseline_params),
            team_strength_model=team_strength_model,
            baseline_weight=float(model_cfg.get("v1_baseline_weight", model_cfg.get("team_strength_baseline_weight", 0.65))),
            team_strength_weight=float(model_cfg.get("v1_team_strength_weight", model_cfg.get("team_strength_weight", 0.35))),
            edge_shrinkage=float(model_cfg.get("v1_edge_shrinkage", model_cfg.get("edge_shrinkage", 0.85))),
            max_log_edge=float(model_cfg.get("v1_max_log_edge", model_cfg.get("max_log_edge", 0.30))),
        ),
    }
    for name in (
        "regularized_weight",
        "calibrated_v1_weight",
        "baseline_weight",
        "edge_shrinkage",
        "max_log_edge",
        "draw_correction",
    ):
        if name in model_cfg:
            params[name] = float(model_cfg[name])
    if "rating_prior_source" in model_cfg:
        params["rating_prior_source"] = str(model_cfg["rating_prior_source"])
    if "model_name" in model_cfg:
        params["model_name"] = str(model_cfg["model_name"])
    if "model_variant" in model_cfg:
        params["model_variant"] = str(model_cfg["model_variant"])
    return params


def _regularized_worldcup_poisson_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract regularized World Cup Poisson parameters from config."""
    names = (
        "use_squad_quality_features",
        "squad_quality_weight",
        "squad_prior_max_log_edge",
        "squad_prior_shrinkage",
    )
    params: dict[str, Any] = {}
    for name in names:
        if name not in model_cfg:
            continue
        if name == "use_squad_quality_features":
            params[name] = parse_bool(model_cfg[name])
        else:
            params[name] = float(model_cfg[name])
    return params


def _regularized_poisson_strength_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract fitted regularized Poisson strength parameters from config."""
    params: dict[str, Any] = {}
    float_names = (
        "team_regularization",
        "covariate_regularization",
        "home_regularization",
        "learning_rate",
        "tolerance",
        "min_rate",
        "max_rate",
    )
    int_names = ("max_iter", "max_goals")
    for name in float_names:
        if name in model_cfg:
            params[name] = float(model_cfg[name])
    for name in int_names:
        if name in model_cfg:
            params[name] = int(model_cfg[name])
    if "covariate_allowlist" in model_cfg:
        params["covariate_allowlist"] = [str(value) for value in model_cfg.get("covariate_allowlist") or []]
    if "model_name" in model_cfg:
        params["model_name"] = str(model_cfg["model_name"])
    if "model_variant" in model_cfg:
        params["model_variant"] = str(model_cfg["model_variant"])
    return params


def _dynamic_strength_params(model_cfg: dict[str, Any]) -> dict[str, Any]:
    """Extract DynamicStrengthModel parameters from config."""
    names = (
        "home_advantage_log",
        "attack_weight",
        "defense_weight",
        "chance_creation_weight",
        "chance_prevention_weight",
        "rating_weight",
        "form_weight",
        "xg_weight",
        "uncertainty_shrinkage_weight",
        "max_log_rate_adjustment",
        "min_rate",
        "max_rate",
        "low_event_coverage_shrinkage",
        "use_xg_when_available",
        "use_dynamic_state_when_available",
    )
    params: dict[str, Any] = {}
    for name in names:
        if name not in model_cfg:
            continue
        if name.startswith("use_"):
            params[name] = parse_bool(model_cfg[name])
        else:
            params[name] = float(model_cfg[name])
    if "model_name" in model_cfg:
        params["model_name"] = str(model_cfg["model_name"])
    if "model_variant" in model_cfg:
        params["model_variant"] = str(model_cfg["model_variant"])
    return params


def _tag_result(result: dict[str, pd.DataFrame], model_name: str, model_variant: str) -> dict[str, pd.DataFrame]:
    tagged = {key: value.copy() for key, value in result.items()}
    for frame in tagged.values():
        frame["model_name"] = model_name
        frame["model_variant"] = model_variant
    return tagged


def _run_backtest(matches: pd.DataFrame, factory: Any, cutoffs: list[str], model_name: str, model_variant: str) -> dict[str, pd.DataFrame]:
    return _tag_result(run_chronological_backtest(matches, factory, cutoffs), model_name, model_variant)


def _predict_fixture_rows(model: Any, fixtures: pd.DataFrame, model_name: str, model_variant: str) -> pd.DataFrame:
    if hasattr(model, "predict_fixture_rows"):
        out = model.predict_fixture_rows(fixtures).copy()
    else:
        rows: list[dict[str, Any]] = []
        for row in fixtures.itertuples(index=False):
            context = pd.Series(row._asdict())
            neutral_site = parse_bool(context.get("neutral_site", True))
            lambda_a, lambda_b = model.predict_score_rates(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
            probs = model.predict_match_outcome_probs(
                str(context["team_a"]),
                str(context["team_b"]),
                neutral_site=neutral_site,
                context=context,
            )
            rows.append(
                {
                    "fixture_id": context.get("fixture_id"),
                    "date": context.get("date"),
                    "stage": context.get("stage"),
                    "group": context.get("group"),
                    "team_a": context["team_a"],
                    "team_b": context["team_b"],
                    "neutral_site": neutral_site,
                    "lambda_a": lambda_a,
                    "lambda_b": lambda_b,
                    "p_team_a_win": probs["team_a_win"],
                    "p_draw": probs["draw"],
                    "p_team_b_win": probs["team_b_win"],
                }
            )
        out = pd.DataFrame(rows)
    out["model_name"] = model_name
    out["model_variant"] = model_variant
    return out


def _placeholder_fixtures(matches: pd.DataFrame) -> pd.DataFrame:
    teams = sorted(set(matches["team_a"].astype(str)).union(set(matches["team_b"].astype(str))))
    extra_needed = max(0, NUM_TEAMS - len(teams))
    teams.extend([f"Placeholder_{idx:02d}" for idx in range(1, extra_needed + 1)])
    groups = {label: teams[i * 4 : (i + 1) * 4] for i, label in enumerate(group_labels())}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["neutral_site"] = True
    return ensure_fixture_ids(fixtures)


def _validate_fixture_input(fixtures: pd.DataFrame) -> pd.DataFrame:
    required = {"stage", "team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture prediction input columns: {sorted(missing)}")
    out = fixtures.copy()
    if "neutral_site" not in out.columns:
        out["neutral_site"] = True
    group_stage = out["stage"].astype(str).str.lower().eq("group")
    if group_stage.any() and "group" not in out.columns:
        raise ValueError("Fixture prediction input must include `group` for group-stage fixtures")
    return ensure_fixture_ids(out)


def _load_fixtures(config: dict[str, Any], matches: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    inputs = _section(config, "inputs")
    fixture_path = ROOT / str(inputs.get("fixture_prediction_input", "data/processed/fixture_prediction_input.csv"))
    notes: list[str] = []
    if fixture_path.exists():
        fixtures = load_csv_frame(fixture_path)
        if "date" in fixtures.columns:
            fixtures["date"] = pd.to_datetime(fixtures["date"])
        return _validate_fixture_input(fixtures), notes
    if parse_bool(inputs.get("allow_placeholder_fixtures", False)):
        notes.append("fixture_prediction_input missing; used deterministic placeholder group fixtures")
        return _placeholder_fixtures(matches), notes
    raise FileNotFoundError(f"{REAL_FIXTURE_REQUIRED_MESSAGE} Missing fixture prediction input: {fixture_path}")


def _write(df: pd.DataFrame, path: Path, artifact_type: str, config_path: str, params: dict[str, Any], overwrite: bool) -> None:
    write_csv_artifact(df, path, artifact_type=artifact_type, config_path=config_path, params=params, overwrite=overwrite)


def _select_simulation_candidate(
    candidates: dict[str, dict[str, Any]],
    requested_variant: str | None,
    notes: list[str],
) -> dict[str, Any]:
    """Select the final tournament simulation model candidate."""
    if requested_variant:
        normalized = SIMULATION_VARIANT_ALIASES.get(str(requested_variant), str(requested_variant))
        if normalized not in candidates:
            available = ", ".join(sorted(candidates)) or "none"
            raise ValueError(
                f"simulation.model_variant requested `{requested_variant}`, but it was not fitted/enabled. "
                f"Available simulation variants: {available}"
            )
        return candidates[normalized]

    if not candidates:
        raise ValueError("No enabled model is available for final simulation")
    selected = next(reversed(candidates.values()))
    notes.append(
        "simulation.model_variant missing; using backward-compatible final simulation model: "
        f"{selected['model_variant']}"
    )
    return selected


def _simulate_candidate(
    candidate: dict[str, Any],
    fixtures: pd.DataFrame,
    *,
    n_sims: int,
    random_seed: int,
    sim_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run tournament simulation for one fitted model candidate."""
    collect_path_traces = parse_bool((sim_cfg or {}).get("collect_path_traces", False))
    if candidate.get("posterior_draws") is not None:
        clean_draws = candidate["posterior_draws"][["fixture_id", "draw_id", "lambda_a", "lambda_b"]]
        knockout_model = build_posterior_knockout_rate_model(fixtures, clean_draws)
        return simulate_tournament_from_posterior_draws(
            fixtures,
            clean_draws,
            n_sims=n_sims,
            rng_seed=random_seed,
            model=knockout_model,
        )

    model = candidate.get("model")
    if model is None:
        raise ValueError(f"Simulation candidate `{candidate['model_variant']}` has no fitted model")
    sim_cfg = sim_cfg or {}
    score_rate_temperature = float(sim_cfg.get("score_rate_temperature", 1.0))
    simulation_model = ScoreRateTemperatureModel(model, temperature=score_rate_temperature) if score_rate_temperature > 1.0 else model
    if (
        parse_bool(sim_cfg.get("dynamic_in_tournament", False))
        and parse_bool(sim_cfg.get("dynamic_match_engine", False))
        and isinstance(model, DynamicStrengthModel)
    ):
        return simulate_dynamic_tournament(
            fixtures,
            n_sims=n_sims,
            rng_seed=random_seed,
            model=simulation_model,
            model_variant=str(candidate["model_variant"]),
            collect_traces=collect_path_traces,
            group_update_weight=float(sim_cfg.get("tournament_update_weight_group", 0.08)),
            knockout_update_weight=float(sim_cfg.get("tournament_update_weight_knockout", 0.12)),
            max_state_delta_per_match=float(sim_cfg.get("max_state_delta_per_match", 0.06)),
            collect_state_traces=parse_bool(sim_cfg.get("collect_dynamic_state_traces", False)),
            penalty_strength_alpha=float(sim_cfg.get("penalty_strength_alpha", 0.15)),
            penalty_min_probability=float(sim_cfg.get("penalty_min_probability", 0.40)),
            penalty_max_probability=float(sim_cfg.get("penalty_max_probability", 0.60)),
        )
    sim_fixtures = _predict_fixture_rows(
        simulation_model,
        fixtures,
        str(candidate["model_name"]),
        str(candidate["model_variant"]),
    )
    return simulate_tournament(
        sim_fixtures,
        n_sims=n_sims,
        rng_seed=random_seed,
        model=simulation_model,
        model_variant=str(candidate["model_variant"]),
        collect_traces=collect_path_traces,
        show_progress=parse_bool(sim_cfg.get("show_progress", False)),
        progress_label=f"{candidate['model_variant']} Monte Carlo",
        progress_update_every=int(sim_cfg.get("progress_update_every", 1000)),
        penalty_strength_alpha=float(sim_cfg.get("penalty_strength_alpha", 0.15)),
        penalty_min_probability=float(sim_cfg.get("penalty_min_probability", 0.40)),
        penalty_max_probability=float(sim_cfg.get("penalty_max_probability", 0.60)),
    )


def _tag_simulation_frame(frame: pd.DataFrame, candidate: dict[str, Any]) -> pd.DataFrame:
    out = frame.copy()
    out.insert(0, "model_variant", str(candidate["model_variant"]))
    out.insert(0, "model_name", str(candidate["model_name"]))
    return out


def _apply_temperature_calibration(
    *,
    config: dict[str, Any],
    predictions: pd.DataFrame,
    fixture_predictions: pd.DataFrame,
    table_out: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cal_cfg = _section(config, "calibration")
    status_rows = [
        {
            "enabled": parse_bool(cal_cfg.get("enabled", False)),
            "method": str(cal_cfg.get("method", "temperature")),
            "model_variant": "",
            "temperature": 1.0,
            "apply_to_fixture_predictions": parse_bool(cal_cfg.get("apply_to_fixture_predictions", False)),
            "apply_to_simulation_outcomes": parse_bool(cal_cfg.get("apply_to_simulation_outcomes", False)),
            "note": "",
        }
    ]
    if not parse_bool(cal_cfg.get("enabled", False)) or predictions.empty or fixture_predictions.empty:
        return fixture_predictions, pd.DataFrame(status_rows)
    if str(cal_cfg.get("method", "temperature")).lower() != "temperature":
        status_rows[0]["note"] = "unsupported calibration method; no calibration applied"
        return fixture_predictions, pd.DataFrame(status_rows)

    calibrated_fixture = fixture_predictions.copy()
    for column in PROBABILITY_COLUMNS:
        if column in calibrated_fixture.columns:
            calibrated_fixture[f"raw_{column}"] = calibrated_fixture[column]
    metric_rows: list[pd.DataFrame] = []
    status_rows = []
    before_bins = []
    after_bins = []
    before_conf = []
    after_conf = []
    variants = sorted(set(predictions.get("model_variant", pd.Series(dtype=str)).astype(str)))
    for variant in variants:
        val = predictions[predictions["model_variant"].astype(str).eq(variant)].copy()
        if val.empty:
            continue
        calibrator = TemperatureCalibrator().fit(val)
        post = calibrator.transform(val)
        before = score_prediction_table(val)
        before.insert(0, "calibration_stage", "before")
        before.insert(0, "model_variant", variant)
        after = score_prediction_table(post)
        after.insert(0, "calibration_stage", "after")
        after.insert(0, "model_variant", variant)
        metric_rows.extend([before, after])
        b_bins = all_outcome_calibration_bins(val, n_bins=10)
        b_bins.insert(0, "model_variant", variant)
        before_bins.append(b_bins)
        a_bins = all_outcome_calibration_bins(post, n_bins=10)
        a_bins.insert(0, "model_variant", variant)
        after_bins.append(a_bins)
        b_conf = confidence_calibration_bins(val, n_bins=10)
        b_conf.insert(0, "model_variant", variant)
        before_conf.append(b_conf)
        a_conf = confidence_calibration_bins(post, n_bins=10)
        a_conf.insert(0, "model_variant", variant)
        after_conf.append(a_conf)
        status_rows.append(
            {
                "enabled": True,
                "method": "temperature",
                "model_variant": variant,
                "temperature": calibrator.temperature,
                "apply_to_fixture_predictions": parse_bool(cal_cfg.get("apply_to_fixture_predictions", False)),
                "apply_to_simulation_outcomes": parse_bool(cal_cfg.get("apply_to_simulation_outcomes", False)),
                "note": "score-rate simulation lambdas are not probability-calibrated"
                if not parse_bool(cal_cfg.get("apply_to_simulation_outcomes", False))
                else "",
            }
        )
        if parse_bool(cal_cfg.get("apply_to_fixture_predictions", False)) and "model_variant" in calibrated_fixture.columns:
            mask = calibrated_fixture["model_variant"].astype(str).eq(variant)
            if mask.any():
                transformed = calibrator.transform(calibrated_fixture.loc[mask].copy())
                for column in PROBABILITY_COLUMNS:
                    calibrated_fixture.loc[mask, f"calibrated_{column}"] = transformed[column].to_numpy()

    pd.DataFrame(status_rows).to_csv(table_out / "calibration_temperature_table.csv", index=False)
    if metric_rows:
        pd.concat(metric_rows, ignore_index=True).to_csv(table_out / "calibration_pre_post_metrics_table.csv", index=False)
    if before_bins:
        pd.concat(before_bins, ignore_index=True).to_csv(table_out / "calibration_by_outcome_before_table.csv", index=False)
        pd.concat(after_bins, ignore_index=True).to_csv(table_out / "calibration_by_outcome_after_table.csv", index=False)
        pd.concat(before_conf, ignore_index=True).to_csv(table_out / "calibration_confidence_before_table.csv", index=False)
        pd.concat(after_conf, ignore_index=True).to_csv(table_out / "calibration_confidence_after_table.csv", index=False)
    return calibrated_fixture, pd.DataFrame(status_rows)


def _simulation_diagnostics_frame(
    result: dict[str, Any],
    candidate: dict[str, Any],
    *,
    n_sims: int,
    random_seed: int,
) -> pd.DataFrame:
    record = dict(result.get("diagnostics", {}))
    record["n_sims"] = int(n_sims)
    record["random_seed"] = int(random_seed)
    out = pd.DataFrame([record])
    out.insert(0, "model_variant", str(candidate["model_variant"]))
    out.insert(0, "model_name", str(candidate["model_name"]))
    return out


def _tagged_simulation_outputs(
    result: dict[str, Any],
    candidate: dict[str, Any],
    *,
    n_sims: int,
    random_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return (
        _tag_simulation_frame(result["stage_rates"], candidate),
        _tag_simulation_frame(result["champion_rates"], candidate),
        _simulation_diagnostics_frame(result, candidate, n_sims=n_sims, random_seed=random_seed),
    )


def _champion_top15_by_model(champion_rates_by_model: pd.DataFrame) -> pd.DataFrame:
    """Return a wide top-15 champion comparison by model variant."""
    if champion_rates_by_model.empty:
        return pd.DataFrame()
    rows: list[pd.DataFrame] = []
    for variant, frame in champion_rates_by_model.groupby("model_variant"):
        top = frame.sort_values("champion_rate", ascending=False).head(15).copy()
        top.insert(0, "rank", range(1, len(top) + 1))
        top["model_variant"] = variant
        rows.append(top[["model_variant", "rank", "team", "champion_rate"]])
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def _champion_disagreement(champion_rates_by_model: pd.DataFrame) -> pd.DataFrame:
    """Summarize teams with largest champion-rate spread across variants."""
    if champion_rates_by_model.empty:
        return pd.DataFrame()
    pivot = champion_rates_by_model.pivot_table(
        index="team",
        columns="model_variant",
        values="champion_rate",
        aggfunc="first",
    ).fillna(0.0)
    out = pivot.reset_index()
    variants = [col for col in out.columns if col != "team"]
    if not variants:
        return pd.DataFrame()
    out["min_champion_rate"] = out[variants].min(axis=1)
    out["max_champion_rate"] = out[variants].max(axis=1)
    out["champion_rate_spread"] = out["max_champion_rate"] - out["min_champion_rate"]
    return out.sort_values("champion_rate_spread", ascending=False, ignore_index=True)


def _opponent_frequencies_from_traces(
    traces: pd.DataFrame,
    fixtures: pd.DataFrame,
    *,
    num_sims: int,
    model_variant: str,
) -> pd.DataFrame:
    """Summarize group and knockout opponent frequencies from path traces."""
    rows: list[dict[str, Any]] = []
    teams = sorted(set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str))))
    for team in teams:
        group_opponents = sorted(
            {
                str(row["team_b"]) if str(row["team_a"]) == team else str(row["team_a"])
                for row in fixtures.to_dict(orient="records")
                if str(row.get("team_a")) == team or str(row.get("team_b")) == team
            }
        )
        for opponent in group_opponents:
            rows.append(
                {
                    "model_variant": model_variant,
                    "team": team,
                    "round": "group",
                    "opponent": opponent,
                    "count": int(num_sims),
                    "frequency_over_all_sims": 1.0,
                    "reached_round_count": int(num_sims),
                    "frequency_given_reached_round": 1.0,
                }
            )
    if not traces.empty:
        for (variant, team), team_df in traces.groupby(["model_variant", "team"]):
            for round_name, col in KNOCKOUT_OPPONENT_COLUMNS.items():
                opponents = team_df[col].dropna().astype(str).str.strip()
                opponents = opponents[opponents.ne("")]
                reached = int(len(opponents))
                for opponent, count in opponents.value_counts().items():
                    rows.append(
                        {
                            "model_variant": variant,
                            "team": team,
                            "round": round_name,
                            "opponent": opponent,
                            "count": int(count),
                            "frequency_over_all_sims": float(count / num_sims),
                            "reached_round_count": reached,
                            "frequency_given_reached_round": float(count / reached) if reached else 0.0,
                        }
                    )
    return pd.DataFrame(rows)


def _team_strength_rank(fixtures: pd.DataFrame, fixture_predictions: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for frame in (fixtures, fixture_predictions):
        for side in ("a", "b"):
            team_col = f"team_{side}"
            for rating_col in (f"team_{side}_rating", f"team_{side}_elo_rating", f"rating_{side}"):
                if {team_col, rating_col}.issubset(frame.columns):
                    values = pd.to_numeric(frame[rating_col], errors="coerce")
                    rows.extend(
                        {"team": str(team), "strength_value": float(value)}
                        for team, value in zip(frame[team_col], values)
                        if pd.notna(value)
                    )
    if not rows and not fixture_predictions.empty:
        for row in fixture_predictions.to_dict("records"):
            if "lambda_a" in row and "lambda_b" in row:
                rows.append({"team": str(row["team_a"]), "strength_value": float(row["lambda_a"]) - float(row["lambda_b"])})
                rows.append({"team": str(row["team_b"]), "strength_value": float(row["lambda_b"]) - float(row["lambda_a"])})
    if not rows:
        return pd.DataFrame(columns=["team", "pairwise_strength_rank", "pairwise_strength_score", "strength_value"])
    out = pd.DataFrame(rows).groupby("team", as_index=False)["strength_value"].mean()
    out["pairwise_strength_score"] = out["strength_value"]
    out["pairwise_strength_rank"] = out["strength_value"].rank(method="first", ascending=False).astype(int)
    return out.sort_values("pairwise_strength_rank", ignore_index=True)


def _pairwise_strength_rank(pairwise: pd.DataFrame) -> pd.DataFrame:
    if pairwise.empty or not {"team_a", "p_team_a_win", "p_draw"}.issubset(pairwise.columns):
        return pd.DataFrame(columns=["team", "pairwise_strength_score", "pairwise_strength_rank", "strength_value"])
    out = pairwise.copy()
    out["pairwise_strength_score"] = 3.0 * pd.to_numeric(out["p_team_a_win"], errors="coerce").fillna(0.0) + pd.to_numeric(out["p_draw"], errors="coerce").fillna(0.0)
    grouped = out.groupby("team_a", as_index=False)["pairwise_strength_score"].mean().rename(columns={"team_a": "team"})
    grouped["strength_value"] = grouped["pairwise_strength_score"]
    grouped["pairwise_strength_rank"] = grouped["pairwise_strength_score"].rank(method="first", ascending=False).astype(int)
    return grouped.sort_values("pairwise_strength_rank", ignore_index=True)


def _champion_decomposition(
    stage_rates: pd.DataFrame,
    opponent_freq: pd.DataFrame,
    strength: pd.DataFrame,
) -> pd.DataFrame:
    out = stage_rates.copy()
    champion_rate = pd.to_numeric(out["champion_rate"], errors="coerce")
    final_rate = pd.to_numeric(out["reach_final_rate"], errors="coerce")
    semifinal_rate = pd.to_numeric(out.get("reach_semi_final_rate", 0.0), errors="coerce")
    quarterfinal_rate = pd.to_numeric(out.get("reach_quarter_final_rate", 0.0), errors="coerce")
    out["champion_given_final"] = (champion_rate / final_rate.where(final_rate.gt(0))).fillna(0.0).astype(float)
    out["final_given_semifinal"] = (final_rate / semifinal_rate.where(semifinal_rate.gt(0))).fillna(0.0).astype(float)
    out["semifinal_given_quarterfinal"] = (semifinal_rate / quarterfinal_rate.where(quarterfinal_rate.gt(0))).fillna(0.0).astype(float)
    strength_lookup = dict(zip(strength["team"], strength["strength_value"])) if not strength.empty else {}
    difficulties = []
    for team, frame in opponent_freq.groupby("team") if not opponent_freq.empty else []:
        knock = frame[frame["round"].ne("group")].copy()
        if knock.empty:
            avg = 0.0
        else:
            values = knock["opponent"].map(strength_lookup).fillna(0.0)
            weights = pd.to_numeric(knock["frequency_over_all_sims"], errors="coerce").fillna(0.0)
            avg = float((values * weights).sum() / weights.sum()) if weights.sum() > 0 else 0.0
        group = frame[frame["round"].eq("group")]
        group_values = group["opponent"].map(strength_lookup).fillna(0.0)
        group_avg = float(group_values.mean()) if len(group_values) else 0.0
        difficulties.append(
            {
                "team": team,
                "average_opponent_strength_faced": group_avg,
                "average_knockout_path_difficulty": avg,
            }
        )
    difficulty = pd.DataFrame(difficulties)
    out = out.merge(difficulty, on="team", how="left").merge(
        strength[[column for column in ["team", "pairwise_strength_rank", "pairwise_strength_score", "strength_value"] if column in strength.columns]],
        on="team",
        how="left",
    )
    out["average_opponent_strength_faced"] = pd.to_numeric(out["average_opponent_strength_faced"], errors="coerce").fillna(0.0)
    out["average_knockout_path_difficulty"] = pd.to_numeric(out["average_knockout_path_difficulty"], errors="coerce").fillna(0.0)
    out["pairwise_strength_rank"] = pd.to_numeric(out["pairwise_strength_rank"], errors="coerce")
    out["pairwise_strength_score"] = pd.to_numeric(out.get("pairwise_strength_score", out.get("strength_value", 0.0)), errors="coerce")
    out["champion_rank"] = pd.to_numeric(out["champion_rate"], errors="coerce").rank(method="first", ascending=False).astype(int)
    out["champion_minus_pairwise_rank"] = out["champion_rank"] - out["pairwise_strength_rank"]
    out["path_difficulty_rank"] = out["average_knockout_path_difficulty"].rank(method="first", ascending=False).astype(int)
    mean_difficulty = float(out["average_knockout_path_difficulty"].mean()) if len(out) else 0.0
    out["path_advantage_score"] = mean_difficulty - out["average_knockout_path_difficulty"]
    out["tournament_path_advantage_score"] = out["path_advantage_score"]
    return out.sort_values("champion_rate", ascending=False, ignore_index=True)


def _suspicion_flags(
    decomposition: pd.DataFrame,
    champion_by_model: pd.DataFrame,
    calibration_confidence: pd.DataFrame,
    *,
    champion_threshold: float = 0.03,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    if not decomposition.empty:
        top_champs = set(decomposition.sort_values("champion_rate", ascending=False).head(10)["team"])
        top_strength = set(decomposition.sort_values("pairwise_strength_rank", na_position="last").head(10)["team"])
        overlap = len(top_champs & top_strength)
        if overlap < 6:
            rows.append({"flag": "low_champion_pairwise_top10_overlap", "team": "", "severity": "warning", "details": f"overlap={overlap}/10"})
        weak_high = decomposition[
            (pd.to_numeric(decomposition["pairwise_strength_rank"], errors="coerce") > 25)
            & (pd.to_numeric(decomposition["champion_rate"], errors="coerce") > champion_threshold)
        ]
        for row in weak_high.itertuples(index=False):
            rows.append({"flag": "high_champion_outside_top25_strength", "team": row.team, "severity": "warning", "details": f"champion_rate={row.champion_rate:.4f}; strength_rank={row.pairwise_strength_rank}"})
        high_conversion = decomposition[
            (pd.to_numeric(decomposition["pairwise_strength_rank"], errors="coerce") > 16)
            & (pd.to_numeric(decomposition["champion_given_final"], errors="coerce") > 0.58)
        ]
        for row in high_conversion.itertuples(index=False):
            rows.append({"flag": "high_champion_given_final_non_elite", "team": row.team, "severity": "warning", "details": f"champion_given_final={row.champion_given_final:.4f}"})
        top_rate = float(pd.to_numeric(decomposition["champion_rate"], errors="coerce").max())
        if top_rate > 0.35:
            rows.append({"flag": "champion_probabilities_too_concentrated", "team": "", "severity": "warning", "details": f"top champion_rate={top_rate:.4f}"})
        if top_rate < 0.06:
            rows.append({"flag": "champion_probabilities_too_flat", "team": "", "severity": "warning", "details": f"top champion_rate={top_rate:.4f}"})
    if not champion_by_model.empty:
        disagreement = _champion_disagreement(champion_by_model)
        for row in disagreement.head(5).itertuples(index=False):
            if getattr(row, "champion_rate_spread", 0.0) > 0.05:
                rows.append({"flag": "large_model_disagreement", "team": row.team, "severity": "info", "details": f"champion_rate_spread={row.champion_rate_spread:.4f}"})
    if not calibration_confidence.empty:
        high_bins = calibration_confidence[pd.to_numeric(calibration_confidence["count"], errors="coerce") > 0].tail(3)
        gap = (pd.to_numeric(high_bins.get("confidence_mean", 0), errors="coerce") - pd.to_numeric(high_bins.get("accuracy", 0), errors="coerce")).abs().max()
        if pd.notna(gap) and float(gap) > 0.08:
            rows.append({"flag": "calibration_confidence_gap", "team": "", "severity": "warning", "details": f"max high-confidence gap={float(gap):.4f}"})
    return pd.DataFrame(rows, columns=["flag", "team", "severity", "details"])


def _write_model_card(
    path: Path,
    *,
    config: dict[str, Any],
    selected_variant: str,
    metrics: pd.DataFrame,
    calibration_confidence: pd.DataFrame,
    calibration_status: pd.DataFrame,
    champion_rates: pd.DataFrame,
    suspicion_flags: pd.DataFrame,
    notes: list[str],
) -> None:
    inputs = _section(config, "inputs")
    features_used = [
        "historical goals for/against",
        "neutral/home context",
        "internal ratings/ranks when present",
        "rolling goals/xG/event covariates when present and leakage-safe",
    ]
    not_used = ["bookmaker odds", "betting-market odds", "market-implied probabilities", "odds-derived features"]
    lines = [
        "# Final Model Card",
        "",
        f"- data cutoff/config cutoffs: `{', '.join(_cutoff_dates(config))}`",
        f"- selected model variant: `{selected_variant}`",
        f"- match features input: `{inputs.get('match_features')}`",
        f"- fixture input: `{inputs.get('fixture_prediction_input')}`",
        f"- mode note: pre-tournament simulations do not update fitted team state unless `dynamic_in_tournament` and `dynamic_match_engine` are explicitly enabled.",
        "",
        "## Features Used",
        "",
        *[f"- {item}" for item in features_used],
        "",
        "## Features Explicitly Not Used",
        "",
        *[f"- {item}" for item in not_used],
        "",
        "## Validation Metrics",
        "",
        _markdown_table(metrics.head(10)),
        "",
        "## Calibration Summary",
        "",
        _markdown_table(calibration_status),
        "",
        "Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.",
        "",
        _markdown_table(calibration_confidence),
        "",
        "## Top Champion Rates",
        "",
        _markdown_table(champion_rates.head(15)),
        "",
        "## Suspicion Flags",
        "",
        _markdown_table(suspicion_flags.head(20)),
        "",
        "## Known Limitations",
        "",
        "- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.",
        "- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.",
        "- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.",
        "- Advanced xG/event/provider features are optional and coverage-gated.",
        "",
        "## Notes",
        "",
        *[f"- {note}" for note in notes],
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_training_universe_model_comparison(
    path: Path,
    *,
    config: dict[str, Any],
    metrics: pd.DataFrame,
    broad_metrics: pd.DataFrame | None = None,
    champion_by_model: pd.DataFrame,
    decomposition: pd.DataFrame,
    suspicion_flags: pd.DataFrame,
    training_enabled: bool,
) -> None:
    score_rate_temperature = float(_section(config, "simulation").get("score_rate_temperature", 1.0))
    rows = []
    broad_summary = broad_metrics if broad_metrics is not None else pd.DataFrame()
    if not broad_summary.empty:
        broad_row = broad_summary.iloc[0].to_dict()
        rows.append(
            {
                "model": "broad historical model",
                "model_variant": "regularized_poisson_v1_broad_opt_in",
                "log_loss": broad_row.get("log_loss", "not_computed"),
                "brier": broad_row.get("brier_score", broad_row.get("brier", "not_computed")),
                "rps": broad_row.get("rps", "not_computed"),
                "notes": "metrics computed on unfiltered/unweighted historical rows; champion simulation not_computed",
            }
        )
    else:
        rows.append(
            {
                "model": "broad historical model",
                "model_variant": "regularized_poisson_v1_broad_opt_in",
                "log_loss": "not_computed",
                "brier": "not_computed",
                "rps": "not_computed",
                "notes": "broad metrics not_computed in this pipeline run",
            }
        )
    if not metrics.empty:
        for row in metrics.to_dict("records"):
            variant = str(row.get("model_variant", ""))
            label = "filtered/weighted FIFA senior men model" if variant == "regularized_poisson_v1" and training_enabled else variant
            rows.append(
                {
                    "model": label,
                    "model_variant": variant,
                    "log_loss": row.get("log_loss"),
                    "brier": row.get("brier_score", row.get("brier")),
                    "rps": row.get("rps"),
                    "notes": "computed",
                }
            )
    summary = pd.DataFrame(rows).fillna("not_computed")
    champ_top = champion_top15_by_model(champion_by_model) if not champion_by_model.empty else pd.DataFrame()
    selected_decomp = decomposition.head(15) if not decomposition.empty else pd.DataFrame()
    lines = [
        "# Training Universe Model Comparison",
        "",
        "The final default is the filtered/weighted FIFA-relevant training universe. The broad historical model is retained as an opt-in comparison by setting `training_universe.enabled: false` and rerunning the same config.",
        "",
        f"Score-rate temperature for champion simulation: `{score_rate_temperature:g}`. If greater than 1.0, champion probabilities use score-rate-tempered lambdas that preserve total expected goals while shrinking matchup edges. Validation metrics in this report are raw model metrics unless explicitly labeled otherwise.",
        "",
        "## Metrics",
        "",
        _markdown_table(summary),
        "",
        "## Champion Top 15 by Model",
        "",
        _markdown_table(champ_top),
        "",
        "## Selected Model Champion vs Pairwise Top 15",
        "",
        _markdown_table(selected_decomp),
        "",
        "## Suspicion Flags",
        "",
        _markdown_table(suspicion_flags),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def _training_universe_comparison_path(table_out: Path) -> Path:
    """Use the canonical report path only for repo report-table outputs."""
    canonical_reports_root = ROOT / "reports" / "tables"
    try:
        table_out.resolve().relative_to(canonical_reports_root.resolve())
    except ValueError:
        return table_out / "training_universe_model_comparison.md"
    return canonical_reports_root / "training_universe_model_comparison.md"


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _write_sportmonks_usage_reports(
    comparison_predictions: pd.DataFrame,
    fixture_predictions: pd.DataFrame,
    table_out: Path,
) -> None:
    """Write diagnostic reports for the explicit Sportmonks experiment."""
    sport = fixture_predictions[fixture_predictions.get("model_variant", pd.Series(dtype=str)).astype(str).eq("sportmonks_enriched_v1")].copy()
    lines = ["# Sportmonks Enriched Feature Usage", ""]
    if sport.empty:
        lines.extend(["No `sportmonks_enriched_v1` fixture predictions were generated.", ""])
    else:
        cov_a = pd.to_numeric(sport.get("sportmonks_team_a_coverage_score", 0.0), errors="coerce").fillna(0.0)
        cov_b = pd.to_numeric(sport.get("sportmonks_team_b_coverage_score", 0.0), errors="coerce").fillna(0.0)
        both = int(((cov_a > 0) & (cov_b > 0)).sum())
        one = int(((cov_a > 0) ^ (cov_b > 0)).sum())
        zero = int(((cov_a <= 0) & (cov_b <= 0)).sum())
        adjustment = pd.to_numeric(sport.get("sportmonks_log_adjustment", 0.0), errors="coerce").fillna(0.0)
        lines.extend(
            [
                f"- fixtures with Sportmonks coverage for both teams: `{both}`",
                f"- fixtures with one-sided Sportmonks coverage: `{one}`",
                f"- fixtures with zero Sportmonks coverage: `{zero}`",
                f"- xG coverage rows: `{_count_pair_coverage(sport, 'xg_coverage_rate')}`",
                f"- lineups coverage rows: `{_count_pair_coverage(sport, 'lineup_coverage_rate')}`",
                f"- pressure coverage rows: `{_count_pair_coverage(sport, 'pressure_coverage_rate')}`",
                "- statistics coverage rows: `not separately tracked in rolling output`",
                f"- average Sportmonks adjustment: `{adjustment.mean():.6f}`",
                f"- max absolute Sportmonks adjustment: `{adjustment.abs().max():.6f}`",
                "",
                "Diagnostic only. Sportmonks is not part of the default rated baseline.",
                "",
            ]
        )
    table_out.mkdir(parents=True, exist_ok=True)
    report_targets = [table_out]
    root_table_out = ROOT / "reports" / "tables"
    table_parts = {part.lower() for part in table_out.parts}
    should_write_root_alias = (
        table_out.resolve() == root_table_out.resolve()
        or any(part.startswith("sportmonks_enriched") for part in table_parts)
    )
    if should_write_root_alias and table_out.resolve() != root_table_out.resolve():
        report_targets.append(root_table_out)
    for target in report_targets:
        target.mkdir(parents=True, exist_ok=True)
        (target / "sportmonks_enriched_feature_usage.md").write_text("\n".join(lines), encoding="utf-8")

    model_lines = ["# Sportmonks Enriched Model Comparison", ""]
    if comparison_predictions.empty:
        model_lines.append("No model predictions available.")
    else:
        available = sorted(comparison_predictions["model_variant"].dropna().astype(str).unique())
        model_lines.append(f"- compared variants: `{', '.join(available)}`")
        model_lines.append("- No improvement claim is made without evaluation evidence.")
    for target in report_targets:
        (target / "sportmonks_enriched_model_comparison.md").write_text("\n".join(model_lines), encoding="utf-8")


def _count_pair_coverage(frame: pd.DataFrame, suffix: str) -> int:
    left = pd.to_numeric(frame.get(f"sportmonks_team_a_{suffix}", 0.0), errors="coerce").fillna(0.0)
    right = pd.to_numeric(frame.get(f"sportmonks_team_b_{suffix}", 0.0), errors="coerce").fillna(0.0)
    return int(((left > 0) & (right > 0)).sum())


def _bayesian_dependencies_available() -> bool:
    return importlib.util.find_spec("pymc") is not None and importlib.util.find_spec("arviz") is not None


def _ensure_bayesian_dependencies(model_cfg: dict[str, Any], notes: list[str], label: str) -> bool:
    if _bayesian_dependencies_available():
        return True
    if parse_bool(model_cfg.get("require_bayesian", False)):
        raise ImportError(BAYESIAN_DEPENDENCY_MESSAGE)
    notes.append(f"skipped {label}: {BAYESIAN_DEPENDENCY_MESSAGE}")
    return False


def _maybe_bayesian_static(
    config: dict[str, Any],
    matches: pd.DataFrame,
    fixtures: pd.DataFrame,
    cutoffs: list[str],
    notes: list[str],
) -> tuple[dict[str, pd.DataFrame] | None, pd.DataFrame | None]:
    model_cfg = _section(_section(config, "models"), "bayesian_static")
    if not parse_bool(model_cfg.get("enabled", False)):
        return None, None
    if not _ensure_bayesian_dependencies(model_cfg, notes, "static Bayesian"):
        return None, None
    from wc26.models.bayesian_static import BayesianStaticPoissonModel
    model_name, model_variant = _model_labels(model_cfg, "bayesian_static_poisson")
    params = {
        "draws": int(model_cfg.get("draws", 10)),
        "tune": int(model_cfg.get("tune", 10)),
        "chains": int(model_cfg.get("chains", 1)),
        "target_accept": float(model_cfg.get("target_accept", 0.9)),
        "random_seed": int(_section(config, "simulation").get("random_seed", 42)),
    }
    result = _run_backtest(matches, lambda: BayesianStaticPoissonModel(**params), cutoffs, model_name, model_variant)
    model = BayesianStaticPoissonModel(**params).fit(matches)
    posterior_draws = model.sample_score_rates(
        fixtures,
        n_draws=int(_section(config, "posterior").get("draws", 10)),
        random_seed=params["random_seed"],
    )
    posterior_draws["model_name"] = model_name
    posterior_draws["model_variant"] = model_variant
    return result, posterior_draws


def _maybe_bayesian_dynamic(
    config: dict[str, Any],
    matches: pd.DataFrame,
    fixtures: pd.DataFrame,
    cutoffs: list[str],
    notes: list[str],
) -> tuple[dict[str, pd.DataFrame] | None, pd.DataFrame | None]:
    model_cfg = _section(_section(config, "models"), "bayesian_dynamic")
    if not parse_bool(model_cfg.get("enabled", False)):
        return None, None
    if not _ensure_bayesian_dependencies(model_cfg, notes, "dynamic Bayesian"):
        return None, None
    from scripts.fit_bayesian_dynamic import _model_params
    from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
    dynamic_cfg_path = ROOT / str(model_cfg.get("config", "configs/bayesian_dynamic.yaml"))
    dynamic_cfg = load_yaml_config(dynamic_cfg_path)
    args = argparse.Namespace(draws=None, tune=None, chains=None, target_accept=None, seed=None)
    params = _model_params(args, _section(dynamic_cfg, "bayesian_dynamic"))
    model_name, model_variant = _model_labels(model_cfg, "dynamic_bayesian_team_model")
    result = _run_backtest(matches, lambda: DynamicBayesianTeamModel(**params), cutoffs, model_name, model_variant)
    model = DynamicBayesianTeamModel(**params).fit(matches)
    posterior_draws = model.sample_score_rates(
        fixtures,
        n_draws=int(_section(config, "posterior").get("draws", 10)),
        random_seed=int(params["random_seed"]),
    )
    posterior_draws["model_name"] = model_name
    posterior_draws["model_variant"] = model_variant
    return result, posterior_draws


def build_parser() -> argparse.ArgumentParser:
    """Build the final pipeline CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline.yaml"))
    return parser


def _write_report_plots(
    config: dict[str, Any],
    figure_out: Path,
    sim_result: dict[str, Any],
    calibration: pd.DataFrame | None,
) -> None:
    if not parse_bool(_section(config, "reporting").get("generate_plots", True)):
        return
    try:
        champion_probability_bar_plot(sim_result["champion_rates"], figure_out / "champion_probability_bar.png")
        stage_probability_plot(sim_result["stage_rates"], figure_out / "stage_probability_bar.png")
        if calibration is not None:
            calibration_plot(calibration, figure_out / "calibration_team_a_win.png")
    except ImportError as exc:
        raise ImportError(REPORT_DEPENDENCY_MESSAGE) from exc


def main(argv: list[str] | None = None) -> None:
    """Run the final Sprint 5 pipeline."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        data_out, table_out, figure_out = _report_dirs(config)
        overwrite = _artifact_overwrite(config)
        cutoffs = _cutoff_dates(config)
        if not cutoffs:
            raise ValueError("final_pipeline.yaml must define at least one evaluation cutoff date")
        inputs = _section(config, "inputs")
        matches_path = ROOT / str(inputs.get("match_features", "data/processed/match_features.csv"))
        raw_matches = load_csv_frame(matches_path, parse_dates=["date"])
        matches = raw_matches
        training_cfg = TrainingUniverseConfig.from_mapping(config.get("training_universe", {}))
        training_audit = pd.DataFrame()
        training_team_audit = pd.DataFrame()
        training_summary = pd.DataFrame()
        if training_cfg.enabled:
            matches, training_audit, training_team_audit = apply_training_universe(raw_matches, training_cfg)
            training_summary = training_universe_summary(training_audit, training_team_audit)
            write_csv_artifact(training_audit, ROOT / "data" / "processed" / "training_universe_audit.csv", artifact_type="training_universe_audit", config_path=args.config)
            write_training_universe_report(training_audit, training_team_audit, str(ROOT / "reports" / "tables" / "training_universe_audit.md"))
        fixtures, notes = _load_fixtures(config, matches)
        if training_cfg.enabled:
            notes.append(f"training universe filtered rows from {int(training_summary.loc[training_summary['metric'].eq('rows_before_filtering'), 'value'].iloc[0])} to {int(training_summary.loc[training_summary['metric'].eq('rows_after_filtering'), 'value'].iloc[0])}")

        metrics_by_model: dict[str, pd.DataFrame] = {}
        predictions_by_model: dict[str, pd.DataFrame] = {}
        fixture_predictions: list[pd.DataFrame] = []
        simulation_candidates: dict[str, dict[str, Any]] = {}
        broad_regularized_metrics = pd.DataFrame()

        models_cfg = _section(config, "models")
        if _enabled(config, "baseline_poisson"):
            model_cfg = _section(models_cfg, "baseline_poisson")
            model_name, model_variant = _model_labels(model_cfg, "baseline_poisson")
            result = _run_backtest(matches, BaselinePoissonModel, cutoffs, model_name, model_variant)
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = BaselinePoissonModel().fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "dynamic_strength"):
            model_cfg = _section(models_cfg, "dynamic_strength")
            model_name, model_variant = _model_labels(model_cfg, "dynamic_strength_model")
            dynamic_params = _dynamic_strength_params(model_cfg)
            dynamic_params["model_name"] = model_name
            dynamic_params["model_variant"] = model_variant
            result = _run_backtest(
                matches,
                lambda: DynamicStrengthModel(**dynamic_params),
                cutoffs,
                model_name,
                model_variant,
            )
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = DynamicStrengthModel(**dynamic_params).fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "feature_baseline"):
            model_cfg = _section(models_cfg, "feature_baseline")
            model_name, model_variant = _model_labels(model_cfg, "feature_aware_baseline_v2")
            feature_params = _feature_baseline_params(model_cfg)
            result = _run_backtest(
                matches,
                lambda: FeatureAwareBaselineModel(**feature_params),
                cutoffs,
                model_name,
                model_variant,
            )
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = FeatureAwareBaselineModel(**feature_params).fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "sportmonks_enriched"):
            model_cfg = _section(models_cfg, "sportmonks_enriched")
            model_name, model_variant = _model_labels(model_cfg, "sportmonks_enriched_baseline")
            params = _sportmonks_enriched_params(model_cfg)
            result = _run_backtest(
                matches,
                lambda: SportmonksEnrichedBaselineModel(**params),
                cutoffs,
                model_name,
                model_variant,
            )
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = SportmonksEnrichedBaselineModel(**params).fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "team_strength"):
            model_cfg = _section(models_cfg, "team_strength")
            model_name, model_variant = _model_labels(model_cfg, "regularized_team_strength")
            params = _team_strength_params(model_cfg)
            result = _run_backtest(
                matches,
                lambda: TeamStrengthModel(**params),
                cutoffs,
                model_name,
                model_variant,
            )
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = TeamStrengthModel(**params).fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "regularized_poisson_strength"):
            model_cfg = _section(models_cfg, "regularized_poisson_strength")
            model_name, model_variant = _model_labels(model_cfg, "regularized_poisson_strength")
            params = _regularized_poisson_strength_params(model_cfg)
            result = _run_backtest(
                raw_matches,
                lambda: TrainingUniverseModelWrapper(lambda: RegularizedPoissonStrengthModel(**params), training_cfg),
                cutoffs,
                model_name,
                model_variant,
            )
            if training_cfg.enabled:
                broad_result = _run_backtest(
                    raw_matches,
                    lambda: RegularizedPoissonStrengthModel(**params),
                    cutoffs,
                    model_name,
                    "regularized_poisson_v1_broad_opt_in",
                )
                broad_regularized_metrics = broad_result["metrics"]
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = TrainingUniverseModelWrapper(lambda: RegularizedPoissonStrengthModel(**params), training_cfg).fit(raw_matches)
            model.set_team_feature_snapshots(fixtures, matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        if _enabled(config, "calibrated_ensemble"):
            model_cfg = _section(models_cfg, "calibrated_ensemble")
            model_name, model_variant = _model_labels(model_cfg, "calibrated_ensemble")
            model_class = CalibratedEnsembleV2Model if model_variant == "calibrated_ensemble_v2" else CalibratedEnsembleModel
            params = _calibrated_ensemble_v2_params(model_cfg) if model_class is CalibratedEnsembleV2Model else _calibrated_ensemble_params(model_cfg)
            params["model_name"] = model_name
            params["model_variant"] = model_variant
            result = _run_backtest(
                matches,
                lambda: model_class(**params),
                cutoffs,
                model_name,
                model_variant,
            )
            metrics_by_model[model_variant] = result["metrics"]
            predictions_by_model[model_variant] = result["predictions"]
            model = model_class(**params).fit(matches)
            fixture_predictions.append(_predict_fixture_rows(model, fixtures, model_name, model_variant))
            simulation_candidates[model_variant] = {
                "model_name": model_name,
                "model_variant": model_variant,
                "model": model,
                "posterior_draws": None,
            }

        static_result, static_draws = _maybe_bayesian_static(config, matches, fixtures, cutoffs, notes)
        if static_result is not None:
            static_variant = str(static_result["metrics"]["model_variant"].iloc[0])
            static_name = str(static_result["metrics"]["model_name"].iloc[0])
            metrics_by_model[static_variant] = static_result["metrics"]
            predictions_by_model[static_variant] = static_result["predictions"]
            simulation_candidates[static_variant] = {
                "model_name": static_name,
                "model_variant": static_variant,
                "model": None,
                "posterior_draws": static_draws,
            }

        dynamic_result, dynamic_draws = _maybe_bayesian_dynamic(config, matches, fixtures, cutoffs, notes)
        if dynamic_result is not None:
            dynamic_variant = str(dynamic_result["metrics"]["model_variant"].iloc[0])
            dynamic_name = str(dynamic_result["metrics"]["model_name"].iloc[0])
            metrics_by_model[dynamic_variant] = dynamic_result["metrics"]
            predictions_by_model[dynamic_variant] = dynamic_result["predictions"]
            simulation_candidates[dynamic_variant] = {
                "model_name": dynamic_name,
                "model_variant": dynamic_variant,
                "model": None,
                "posterior_draws": dynamic_draws,
            }

        comparison = build_model_comparison_table(metrics_by_model, predictions_by_model)
        metrics_path = data_out / "final_model_comparison_metrics.csv"
        predictions_path = data_out / "final_model_comparison_predictions.csv"
        fixture_predictions_path = data_out / "final_fixture_predictions.csv"
        _write(comparison["summary"], metrics_path, "final_model_comparison_metrics", args.config, {}, overwrite)
        _write(comparison["predictions"], predictions_path, "final_model_comparison_predictions", args.config, {}, overwrite)
        calibration_status = pd.DataFrame()
        if fixture_predictions:
            fixture_predictions_frame = pd.concat(fixture_predictions, ignore_index=True)
            fixture_predictions_frame, calibration_status = _apply_temperature_calibration(
                config=config,
                predictions=comparison["predictions"],
                fixture_predictions=fixture_predictions_frame,
                table_out=table_out,
            )
            _write(
                fixture_predictions_frame,
                fixture_predictions_path,
                "final_fixture_predictions",
                args.config,
                {},
                overwrite,
            )
        else:
            fixture_predictions_frame = pd.DataFrame()

        sim_cfg = _section(config, "simulation")
        n_sims = int(sim_cfg.get("n_sims", 20))
        random_seed = int(sim_cfg.get("random_seed", 42))
        requested_variant = sim_cfg.get("model_variant")
        selected_candidate = _select_simulation_candidate(
            simulation_candidates,
            str(requested_variant) if requested_variant is not None else None,
            notes,
        )
        selected_variant = str(selected_candidate["model_variant"])
        notes.append(f"final legacy simulation outputs use model_variant={selected_variant}")

        save_per_model_outputs = parse_bool(sim_cfg.get("save_per_model_outputs", False))
        sim_results_by_variant: dict[str, dict[str, Any]] = {}
        champion_by_model_frame = pd.DataFrame()
        path_traces_by_model_frame = pd.DataFrame()
        opponent_freq_frame = pd.DataFrame()
        if save_per_model_outputs:
            for variant, candidate in simulation_candidates.items():
                sim_results_by_variant[variant] = _simulate_candidate(
                    candidate,
                    fixtures,
                    n_sims=n_sims,
                    random_seed=random_seed,
                    sim_cfg=sim_cfg,
                )
            sim_result = sim_results_by_variant[selected_variant]
        else:
            sim_result = _simulate_candidate(
                selected_candidate,
                fixtures,
                n_sims=n_sims,
                random_seed=random_seed,
                sim_cfg=sim_cfg,
            )
            sim_results_by_variant[selected_variant] = sim_result
            traces = sim_result.get("path_traces")
            if traces is not None and not traces.empty:
                path_traces_by_model_frame = traces.copy()
                _write(
                    path_traces_by_model_frame,
                    data_out / "simulated_path_traces.csv",
                    "simulated_path_traces",
                    args.config,
                    params={"n_sims": n_sims, "random_seed": random_seed, "model_variant": selected_variant},
                    overwrite=overwrite,
                )

        if selected_candidate.get("posterior_draws") is not None:
            notes.append(posterior_simulation_consistency_note())

        full_tournament = bool(sim_result.get("last_result", sim_result).get("last_knockout_results") is not None)
        diagnostics = final_pipeline_diagnostic_summary(
            predictions=comparison["predictions"],
            stage_rates=sim_result["stage_rates"],
            champion_rates=sim_result["champion_rates"],
            full_tournament=full_tournament,
            notes=notes,
        )
        diagnostics.insert(0, "model_variant", str(selected_candidate["model_variant"]))
        diagnostics.insert(0, "model_name", str(selected_candidate["model_name"]))
        stage_path = data_out / "final_stage_rates.csv"
        champion_path = data_out / "final_champion_rates.csv"
        diagnostics_path = data_out / "final_simulation_diagnostics.csv"
        params = {"n_sims": n_sims, "random_seed": random_seed, "model_variant": selected_variant}
        _write(sim_result["stage_rates"], stage_path, "final_stage_rates", args.config, params, overwrite)
        _write(sim_result["champion_rates"], champion_path, "final_champion_rates", args.config, params, overwrite)
        _write(diagnostics, diagnostics_path, "final_simulation_diagnostics", args.config, params, overwrite)
        if selected_variant == "dynamic_v1":
            _write(
                sim_result["stage_rates"],
                data_out / "final_dynamic_stage_rates.csv",
                "final_dynamic_stage_rates",
                args.config,
                params,
                overwrite,
            )
            _write(
                sim_result["champion_rates"],
                data_out / "final_dynamic_champion_rates.csv",
                "final_dynamic_champion_rates",
                args.config,
                params,
                overwrite,
            )
            _write(
                diagnostics,
                data_out / "dynamic_simulation_diagnostics.csv",
                "dynamic_simulation_diagnostics",
                args.config,
                params,
                overwrite,
            )
            state_traces = sim_result.get("dynamic_state_traces")
            if state_traces is not None:
                _write(
                    state_traces,
                    data_out / "dynamic_tournament_state_traces.csv",
                    "dynamic_tournament_state_traces",
                    args.config,
                    params,
                    overwrite,
                )

        if save_per_model_outputs:
            stage_by_model: list[pd.DataFrame] = []
            champion_by_model: list[pd.DataFrame] = []
            diagnostics_by_model: list[pd.DataFrame] = []
            for variant, result in sim_results_by_variant.items():
                stage_frame, champion_frame, diagnostics_frame = _tagged_simulation_outputs(
                    result,
                    simulation_candidates[variant],
                    n_sims=n_sims,
                    random_seed=random_seed,
                )
                stage_by_model.append(stage_frame)
                champion_by_model.append(champion_frame)
                diagnostics_by_model.append(diagnostics_frame)
                traces = result.get("path_traces")
                if traces is not None and not traces.empty:
                    path_traces_by_model_frame = pd.concat([path_traces_by_model_frame, traces], ignore_index=True)
            _write(
                pd.concat(stage_by_model, ignore_index=True),
                data_out / "final_stage_rates_by_model.csv",
                "final_stage_rates_by_model",
                args.config,
                params,
                overwrite,
            )
            _write(
                pd.concat(champion_by_model, ignore_index=True),
                data_out / "final_champion_rates_by_model.csv",
                "final_champion_rates_by_model",
                args.config,
                params,
                overwrite,
            )
            _write(
                pd.concat(diagnostics_by_model, ignore_index=True),
                data_out / "final_simulation_diagnostics_by_model.csv",
                "final_simulation_diagnostics_by_model",
                args.config,
                params,
                overwrite,
            )
            champion_by_model_frame = pd.concat(champion_by_model, ignore_index=True)
            champion_top15_by_model(champion_by_model_frame).to_csv(
                table_out / "champion_top15_by_model.csv",
                index=False,
            )
            champion_disagreement(champion_by_model_frame).to_csv(
                table_out / "champion_disagreement_table.csv",
                index=False,
            )
            if not path_traces_by_model_frame.empty:
                _write(
                    path_traces_by_model_frame,
                    data_out / "simulated_path_traces_by_model.csv",
                    "simulated_path_traces_by_model",
                    args.config,
                    params,
                    overwrite,
                )
                freq_frames = []
                for variant in path_traces_by_model_frame["model_variant"].dropna().astype(str).unique():
                    freq_frames.append(
                        opponent_frequencies_from_traces(
                            path_traces_by_model_frame[path_traces_by_model_frame["model_variant"].astype(str).eq(variant)],
                            fixtures,
                            num_sims=n_sims,
                            model_variant=variant,
                        )
                    )
                opponent_freq_frame = pd.concat(freq_frames, ignore_index=True) if freq_frames else pd.DataFrame()
                _write(
                    opponent_freq_frame,
                    data_out / "simulated_path_opponent_frequencies_by_model.csv",
                    "simulated_path_opponent_frequencies_by_model",
                    args.config,
                    params,
                    overwrite,
                )

        champion_table = champion_probability_table(sim_result["champion_rates"])
        stage_table = top_stage_probability_table(sim_result["stage_rates"], stage_col="reach_final_rate")
        metrics_table = metric_comparison_table(comparison["summary"])
        champion_table.to_csv(table_out / "champion_probability_table.csv", index=False)
        stage_table.to_csv(table_out / "stage_probability_table.csv", index=False)
        metrics_table.to_csv(table_out / "model_comparison_table.csv", index=False)
        diagnostics.to_csv(table_out / "diagnostics_table.csv", index=False)
        calibration = None
        calibration_confidence = pd.DataFrame()
        if not comparison["predictions"].empty:
            calibration = calibration_bins(comparison["predictions"], outcome="team_a_win", n_bins=5)
            calibration.to_csv(table_out / "calibration_table.csv", index=False)
            all_outcome_calibration_bins(comparison["predictions"], n_bins=10).to_csv(
                table_out / "calibration_by_outcome_table.csv",
                index=False,
            )
            calibration_confidence = confidence_calibration_bins(comparison["predictions"], n_bins=10)
            calibration_confidence.to_csv(
                table_out / "calibration_confidence_table.csv",
                index=False,
            )

        if opponent_freq_frame.empty and not path_traces_by_model_frame.empty:
            opponent_freq_frame = opponent_frequencies_from_traces(
                path_traces_by_model_frame,
                fixtures,
                num_sims=n_sims,
                model_variant=selected_variant,
            )
            _write(
                opponent_freq_frame,
                data_out / "simulated_path_opponent_frequencies.csv",
                "simulated_path_opponent_frequencies",
                args.config,
                params,
                overwrite,
            )
        if opponent_freq_frame.empty:
            opponent_freq_frame = opponent_frequencies_from_traces(
                pd.DataFrame(),
                fixtures,
                num_sims=n_sims,
                model_variant=selected_variant,
            )
        pairwise_path = ROOT / "data" / "processed" / "pairwise_top_team_matrix.csv"
        fallback_strength = team_strength_rank(fixtures, fixture_predictions_frame)
        if pairwise_path.exists():
            strength_frame = combine_strength_sources(pairwise_strength_rank(load_csv_frame(pairwise_path)), fallback_strength)
        else:
            strength_frame = combine_strength_sources(pd.DataFrame(), fallback_strength)
        decomposition = build_champion_decomposition(sim_result["stage_rates"], opponent_freq_frame, strength_frame)
        decomposition.to_csv(table_out / "champion_decomposition_table.csv", index=False)
        _write(
            decomposition,
            data_out / "champion_decomposition.csv",
            "champion_decomposition",
            args.config,
            params,
            overwrite,
        )
        suspicion_flags = build_suspicion_flags(decomposition, champion_by_model_frame, calibration_confidence)
        suspicion_flags.to_csv(table_out / "suspicion_flags_table.csv", index=False)
        _write(
            suspicion_flags,
            data_out / "suspicion_flags.csv",
            "suspicion_flags",
            args.config,
            params,
            overwrite,
        )
        _write_training_universe_model_comparison(
            _training_universe_comparison_path(table_out),
            config=config,
            metrics=comparison["summary"],
            broad_metrics=broad_regularized_metrics,
            champion_by_model=champion_by_model_frame,
            decomposition=decomposition,
            suspicion_flags=suspicion_flags,
            training_enabled=training_cfg.enabled,
        )
        write_model_card(
            table_out / "final_model_card.md",
            config=config,
            selected_variant=selected_variant,
            metrics=comparison["summary"],
            calibration_confidence=calibration_confidence,
            calibration_status=calibration_status,
            champion_rates=sim_result["champion_rates"],
            suspicion_flags=suspicion_flags,
            notes=notes,
            training_universe_summary=training_summary,
        )

        if _enabled(config, "sportmonks_enriched"):
            _write_sportmonks_usage_reports(comparison["predictions"], fixture_predictions_frame, table_out)

        _write_report_plots(config, figure_out, sim_result, calibration)

        print(f"wrote final comparison metrics to {metrics_path.resolve()}")
        print(f"wrote final champion rates to {champion_path.resolve()}")
        if notes:
            print("notes: " + " | ".join(notes))

    run_script("wc26.final_pipeline", _run)


if __name__ == "__main__":
    main()
