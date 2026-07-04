"""Search calibrated_ensemble_v2 weights on historical World Cup replays."""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.replay_historical_world_cups import (
    REQUIRED_FILES,
    apply_rating_prior_to_training,
    load_training_matches,
    load_world_cup_inputs,
    parse_list,
    prepare_rating_prior_features,
    simulate_historical_replay,
    tournament_start_date,
)
from wc26.evaluation.tournament_replay_metrics import match_replay_metrics, tournament_replay_metrics
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel, CalibratedEnsembleV2Model
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", default="2010,2014,2018,2022")
    parser.add_argument("--n-sims", type=int, default=20000)
    parser.add_argument("--historical-root", default=str(ROOT / "data" / "historical" / "world_cups"))
    parser.add_argument("--match-features", default=str(ROOT / "data" / "processed" / "match_features_rated.csv"))
    parser.add_argument(
        "--output",
        default=str(ROOT / "data" / "processed" / "historical_replays" / "calibrated_ensemble_v2_weight_search.csv"),
    )
    parser.add_argument(
        "--report",
        default=str(ROOT / "reports" / "tables" / "historical_replays" / "calibrated_ensemble_v2_weight_search.md"),
    )
    parser.add_argument("--seed", type=int, default=42)
    return parser


def grid_rows() -> list[dict[str, float]]:
    """Return requested v2 weight-search grid rows."""
    rows: list[dict[str, float]] = []
    for regularized_weight, calibrated_v1_weight, edge_shrinkage, max_log_edge in itertools.product(
        [0.30, 0.40, 0.50, 0.60],
        [0.20, 0.30, 0.40],
        [0.75, 0.85, 0.95],
        [0.25, 0.30, 0.35],
    ):
        baseline_weight = 1.0 - regularized_weight - calibrated_v1_weight
        if baseline_weight < 0.10:
            continue
        rows.append(
            {
                "regularized_weight": regularized_weight,
                "calibrated_v1_weight": calibrated_v1_weight,
                "baseline_weight": baseline_weight,
                "edge_shrinkage": edge_shrinkage,
                "max_log_edge": max_log_edge,
            }
        )
    return rows


def evaluate_grid(args: argparse.Namespace) -> pd.DataFrame:
    """Evaluate all grid rows and return aggregate metrics."""
    years = [int(year) for year in parse_list(args.years)]
    historical_root = Path(args.historical_root)
    match_features = Path(args.match_features)
    rows: list[dict[str, Any]] = []
    for grid_idx, weights in enumerate(grid_rows()):
        per_year: list[dict[str, Any]] = []
        for year in years:
            loaded, status = load_world_cup_inputs(historical_root, year)
            if loaded is None:
                per_year.append({"year": year, "status": "skipped", "skip_reason": status})
                continue
            start = tournament_start_date(loaded["fixtures"])
            training = load_training_matches(match_features, start)
            if training.empty:
                per_year.append({"year": year, "status": "skipped", "skip_reason": f"no training rows before {start.date()}"})
                continue
            training = apply_rating_prior_to_training(training, rating_prior_source="internal_rating")
            fixtures = prepare_rating_prior_features(loaded["fixtures"], loaded["features"], rating_prior_source="internal_rating")
            model = _build_v2_model(weights, output_dir=Path(args.output).parent, year=year).fit(training)
            predictions = model.predict_fixture_rows(fixtures)
            stage_rates, champion_rates = simulate_historical_replay(
                predictions,
                n_sims=int(args.n_sims),
                seed=int(args.seed) + grid_idx * 1009 + year,
                model=model,
                feature_source=loaded["features"],
            )
            metrics = {
                "year": year,
                "status": "ok",
                **match_replay_metrics(predictions, loaded["actual"]),
                **tournament_replay_metrics(stage_rates, champion_rates, loaded["actual"]),
                **_watched_team_metrics(stage_rates, year),
            }
            per_year.append(metrics)
        rows.append(_aggregate_candidate(weights, per_year, grid_idx=grid_idx, n_sims=int(args.n_sims)))
    return pd.DataFrame(rows).sort_values(["avg_log_loss", "stage_score"], ascending=[True, False], ignore_index=True)


def _build_v2_model(weights: dict[str, float], *, output_dir: Path, year: int) -> CalibratedEnsembleV2Model:
    baseline = FeatureAwareBaselineModel()
    v1_baseline = FeatureAwareBaselineModel()
    return CalibratedEnsembleV2Model(
        regularized_model=RegularizedWorldCupPoissonModel(),
        calibrated_v1_model=CalibratedEnsembleModel(
            baseline_model=v1_baseline,
            team_strength_model=TeamStrengthModel(index_path=output_dir / f"{year}_team_strength_indexes.csv", base_model=v1_baseline),
        ),
        baseline_model=baseline,
        regularized_weight=weights["regularized_weight"],
        calibrated_v1_weight=weights["calibrated_v1_weight"],
        baseline_weight=weights["baseline_weight"],
        edge_shrinkage=weights["edge_shrinkage"],
        max_log_edge=weights["max_log_edge"],
        rating_prior_source="internal_rating",
    )


def _watched_team_metrics(stage_rates: pd.DataFrame, year: int) -> dict[str, float]:
    metrics: dict[str, float] = {}
    watched = {
        2018: ["France"],
        2022: ["Argentina", "Belgium", "Morocco"],
    }.get(year, [])
    for team in watched:
        row = stage_rates[stage_rates["team"].astype(str).eq(team)]
        prefix = f"{team.lower()}_{year}"
        if row.empty:
            metrics[f"{prefix}_champion_rate"] = float("nan")
            metrics[f"{prefix}_semi_rate"] = float("nan")
            continue
        metrics[f"{prefix}_champion_rate"] = float(row["champion_rate"].iloc[0])
        metrics[f"{prefix}_semi_rate"] = float(row["reach_semi_final_rate"].iloc[0])
    return metrics


def _aggregate_candidate(weights: dict[str, float], per_year: list[dict[str, Any]], *, grid_idx: int, n_sims: int) -> dict[str, Any]:
    frame = pd.DataFrame(per_year)
    complete = frame[frame["status"].astype(str).eq("ok")] if "status" in frame.columns else pd.DataFrame()
    row: dict[str, Any] = {
        "grid_id": grid_idx,
        **weights,
        "n_sims": n_sims,
        "completed_years": int(complete["year"].nunique()) if not complete.empty else 0,
        "skipped_years": int(len(frame) - len(complete)),
    }
    if complete.empty:
        row.update(
            {
                "avg_log_loss": np.nan,
                "avg_brier": np.nan,
                "stage_score": np.nan,
                "avg_actual_champion_probability": np.nan,
                "finalist_semi_stage_score": np.nan,
                "avg_overconfidence_score": np.nan,
            }
        )
        return row
    row.update(
        {
            "avg_log_loss": float(pd.to_numeric(complete["match_log_loss"], errors="coerce").mean()),
            "avg_brier": float(pd.to_numeric(complete["match_brier_score"], errors="coerce").mean()),
            "stage_score": float(pd.to_numeric(complete["average_probability_assigned_to_actual_stage"], errors="coerce").mean()),
            "avg_actual_champion_probability": float(pd.to_numeric(complete["actual_champion_probability"], errors="coerce").mean()),
            "finalist_semi_stage_score": float(
                pd.concat(
                    [
                        pd.to_numeric(complete["actual_runner_up_reach_final_probability"], errors="coerce"),
                        pd.to_numeric(complete["actual_semi_finalists_reach_semi_probability"], errors="coerce"),
                    ],
                    ignore_index=True,
                ).mean()
            ),
            "avg_overconfidence_score": float(pd.to_numeric(complete["overconfidence_score"], errors="coerce").mean()),
            "belgium_2022_champion_rate": _first_metric(complete, "belgium_2022_champion_rate"),
            "belgium_2022_semi_rate": _first_metric(complete, "belgium_2022_semi_rate"),
            "morocco_2022_champion_rate": _first_metric(complete, "morocco_2022_champion_rate"),
            "morocco_2022_semi_rate": _first_metric(complete, "morocco_2022_semi_rate"),
            "france_2018_champion_rate": _first_metric(complete, "france_2018_champion_rate"),
            "argentina_2022_champion_rate": _first_metric(complete, "argentina_2022_champion_rate"),
        }
    )
    return row


def _first_metric(frame: pd.DataFrame, column: str) -> float:
    if column not in frame.columns:
        return float("nan")
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    return float(values.iloc[0]) if not values.empty else float("nan")


def write_weight_search_report(results: pd.DataFrame, path: str | Path) -> None:
    """Write markdown weight-search diagnostics."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Calibrated Ensemble v2 Weight Search",
        "",
        "Diagnostic only. No team-specific tuning, betting data, raw-data changes, or tournament-rule changes were performed.",
        "",
    ]
    if results.empty:
        lines.extend(["No grid rows were evaluated.", ""])
    else:
        best_log = results.dropna(subset=["avg_log_loss"]).sort_values(["avg_log_loss", "stage_score"], ascending=[True, False]).head(1)
        best_stage = results.dropna(subset=["stage_score"]).sort_values(["stage_score", "avg_log_loss"], ascending=[False, True]).head(1)
        lines.extend(["## Best By Log Loss", "", best_log.to_markdown(index=False), ""])
        lines.extend(["## Best By Stage Score", "", best_stage.to_markdown(index=False), ""])
        top_cols = [
            "grid_id",
            "regularized_weight",
            "calibrated_v1_weight",
            "baseline_weight",
            "edge_shrinkage",
            "max_log_edge",
            "avg_log_loss",
            "avg_brier",
            "stage_score",
            "avg_actual_champion_probability",
            "finalist_semi_stage_score",
            "avg_overconfidence_score",
            "belgium_2022_champion_rate",
            "belgium_2022_semi_rate",
            "france_2018_champion_rate",
            "argentina_2022_champion_rate",
            "morocco_2022_semi_rate",
        ]
        lines.extend(["## Top Grid Rows", "", results[[col for col in top_cols if col in results.columns]].head(20).to_markdown(index=False), ""])
        lines.extend(
            [
                "## Selection Rule",
                "",
                "- Primary metric: average match log loss.",
                "- Secondary metric: tournament-stage score.",
                "- Champion probability diagnostics are reported but are not the selection criterion.",
                "",
            ]
        )
    report.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        results = evaluate_grid(args)
        write_csv_artifact(
            results,
            args.output,
            artifact_type="calibrated_ensemble_v2_weight_search",
            source_paths=[Path(args.historical_root) / year / name for year in parse_list(args.years) for name in REQUIRED_FILES],
            params={"years": parse_list(args.years), "n_sims": args.n_sims, "seed": args.seed},
        )
        write_weight_search_report(results, args.report)
        print(f"wrote calibrated ensemble v2 weight search: {args.output}")
        print(f"grid rows: {len(results)}")

    run_script("wc26.search_calibrated_ensemble_v2_weights", _run)


if __name__ == "__main__":
    main()
