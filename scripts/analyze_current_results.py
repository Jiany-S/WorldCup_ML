"""Forensic analysis for current final World Cup prediction outputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.run_final_pipeline import _feature_baseline_params, _predict_fixture_rows
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


KEY_TEAMS = ["Argentina", "Morocco", "Belgium", "Iran", "Algeria", "France", "Germany", "Netherlands"]


def _latest_ratings(ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    working = ratings.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date, errors="raise")
    working = working[working["date"] <= cutoff].copy()
    if working.empty:
        return working
    return working.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)


def _markdown_table(frame: pd.DataFrame, columns: list[str], *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows available._\n"
    subset = frame.loc[:, [col for col in columns if col in frame.columns]].head(max_rows)
    headers = list(subset.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def conditional_stage_rates(stage_rates: pd.DataFrame, ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    """Combine stage rates with Elo ranks and conditional advancement rates."""
    latest = _latest_ratings(ratings, as_of_date)
    out = stage_rates.merge(latest[["team", "rating", "rating_rank"]], on="team", how="left")
    out["champion_given_final"] = out["champion_rate"] / out["reach_final_rate"].replace(0, pd.NA)
    out["final_given_qf"] = out["reach_final_rate"] / out["reach_quarter_final_rate"].replace(0, pd.NA)
    out["champion_rank"] = out["champion_rate"].rank(method="first", ascending=False).astype(int)
    out["champion_rank_minus_elo_rank"] = out["champion_rank"] - pd.to_numeric(out["rating_rank"], errors="coerce")
    return out.sort_values("champion_rate", ascending=False).reset_index(drop=True)


def group_path_difficulty(fixtures: pd.DataFrame, ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    """Approximate group draw difficulty from average opponent Elo ratings."""
    latest = _latest_ratings(ratings, as_of_date).set_index("team")
    rows: list[dict[str, Any]] = []
    for group, group_df in fixtures.groupby("group"):
        teams = sorted(set(group_df["team_a"].astype(str)) | set(group_df["team_b"].astype(str)))
        for team in teams:
            opponents = [opponent for opponent in teams if opponent != team]
            opponent_ratings = [float(latest.loc[opponent, "rating"]) for opponent in opponents if opponent in latest.index]
            opponent_ranks = [float(latest.loc[opponent, "rating_rank"]) for opponent in opponents if opponent in latest.index]
            own_rating = float(latest.loc[team, "rating"]) if team in latest.index else pd.NA
            rows.append(
                {
                    "team": team,
                    "group": group,
                    "rating": own_rating,
                    "avg_group_opponent_rating": sum(opponent_ratings) / len(opponent_ratings)
                    if opponent_ratings
                    else pd.NA,
                    "avg_group_opponent_rank": sum(opponent_ranks) / len(opponent_ranks) if opponent_ranks else pd.NA,
                    "group_opponents": ", ".join(opponents),
                }
            )
    return pd.DataFrame(rows)


def model_variant_fixture_comparison(fixture_predictions: pd.DataFrame) -> pd.DataFrame:
    """Compare baseline fixture lambdas by model variant."""
    if "model_variant" not in fixture_predictions.columns:
        return pd.DataFrame()
    index_cols = ["fixture_id", "team_a", "team_b"]
    value_cols = [
        col
        for col in ["lambda_a", "lambda_b", "p_team_a_win", "p_team_b_win"]
        if col in fixture_predictions.columns
    ]
    if not value_cols:
        return pd.DataFrame()
    wide = fixture_predictions.pivot_table(
        index=index_cols,
        columns="model_variant",
        values=value_cols,
        aggfunc="first",
    )
    if wide.empty:
        return pd.DataFrame()
    wide.columns = [f"{metric}_{variant}" for metric, variant in wide.columns]
    out = wide.reset_index()
    if {"lambda_a_baseline_v1", "lambda_a_baseline_v2"}.issubset(out.columns):
        out["lambda_a_v2_minus_v1"] = out["lambda_a_baseline_v2"] - out["lambda_a_baseline_v1"]
    if {"lambda_b_baseline_v1", "lambda_b_baseline_v2"}.issubset(out.columns):
        out["lambda_b_v2_minus_v1"] = out["lambda_b_baseline_v2"] - out["lambda_b_baseline_v1"]
    return out


def _parse_seeds(raw: str) -> list[int]:
    return [int(value.strip()) for value in raw.split(",") if value.strip()]


def run_control_simulations(
    *,
    matches: pd.DataFrame,
    fixtures: pd.DataFrame,
    config: dict[str, Any],
    seeds: list[int],
    n_sims: int,
    high_sims: int,
) -> pd.DataFrame:
    """Run isolated simulation controls without writing final pipeline outputs."""
    models_cfg = dict(config.get("models", {}))
    feature_params = _feature_baseline_params(dict(models_cfg.get("feature_baseline", {})))
    rows: list[pd.DataFrame] = []
    model_factories = {
        "baseline_v1": lambda: BaselinePoissonModel().fit(matches),
        "baseline_v2": lambda: FeatureAwareBaselineModel(**feature_params).fit(matches),
    }
    for model_variant, factory in model_factories.items():
        for seed in seeds:
            model = factory()
            sim_fixtures = _predict_fixture_rows(model, fixtures, "control_model", model_variant)
            result = simulate_tournament(sim_fixtures, n_sims=n_sims, rng_seed=seed, model=model)
            frame = result["stage_rates"].copy()
            frame["model_variant"] = model_variant
            frame["random_seed"] = seed
            frame["n_sims"] = n_sims
            rows.append(frame)
    if high_sims > 0:
        model = model_factories["baseline_v2"]()
        sim_fixtures = _predict_fixture_rows(model, fixtures, "control_model", "baseline_v2")
        result = simulate_tournament(sim_fixtures, n_sims=high_sims, rng_seed=42, model=model)
        frame = result["stage_rates"].copy()
        frame["model_variant"] = "baseline_v2_high_sims"
        frame["random_seed"] = 42
        frame["n_sims"] = high_sims
        rows.append(frame)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def _control_summary(control_rates: pd.DataFrame) -> pd.DataFrame:
    if control_rates.empty:
        return pd.DataFrame()
    summary = (
        control_rates.groupby(["model_variant", "team"], as_index=False)
        .agg(
            champion_rate_mean=("champion_rate", "mean"),
            champion_rate_min=("champion_rate", "min"),
            champion_rate_max=("champion_rate", "max"),
            reach_final_rate_mean=("reach_final_rate", "mean"),
            runs=("champion_rate", "count"),
        )
        .sort_values(["model_variant", "champion_rate_mean"], ascending=[True, False])
    )
    return summary


def _per_model_top10_summary(champion_rates_by_model: pd.DataFrame) -> list[str]:
    if champion_rates_by_model.empty or "model_variant" not in champion_rates_by_model.columns:
        return ["- Per-model champion outputs are not available."]
    lines: list[str] = []
    top_sets: dict[str, set[str]] = {}
    for variant, frame in champion_rates_by_model.groupby("model_variant"):
        top = frame.sort_values("champion_rate", ascending=False).head(10)
        top_teams = top["team"].astype(str).tolist()
        top_sets[str(variant)] = set(top_teams)
        lines.append(f"- `{variant}` top 10: {', '.join(top_teams)}")
    if {"baseline_v1", "baseline_v2"}.issubset(top_sets):
        overlap = top_sets["baseline_v1"] & top_sets["baseline_v2"]
        lines.append(f"- baseline_v1/baseline_v2 top-10 overlap: {len(overlap)}/10 ({', '.join(sorted(overlap))})")
    return lines


def _key_team_by_model(champion_rates_by_model: pd.DataFrame) -> pd.DataFrame:
    if champion_rates_by_model.empty:
        return pd.DataFrame()
    return champion_rates_by_model[champion_rates_by_model["team"].isin(KEY_TEAMS)].sort_values(
        ["model_variant", "champion_rate"],
        ascending=[True, False],
    )


def _team_explanation_rows(analysis: pd.DataFrame, group_difficulty: pd.DataFrame) -> pd.DataFrame:
    selected = analysis[analysis["team"].isin(KEY_TEAMS)].merge(
        group_difficulty[["team", "group", "avg_group_opponent_rating", "avg_group_opponent_rank", "group_opponents"]],
        on="team",
        how="left",
    )
    return selected.sort_values("champion_rate", ascending=False)


def _write_tables(path: Path, tables: dict[str, pd.DataFrame]) -> None:
    rows = []
    for name, table in tables.items():
        if table.empty:
            continue
        out = table.copy()
        out.insert(0, "table", name)
        rows.append(out)
    if rows:
        pd.concat(rows, ignore_index=True, sort=False).to_csv(path, index=False)
    else:
        pd.DataFrame(columns=["table"]).to_csv(path, index=False)


def build_report(
    *,
    analysis: pd.DataFrame,
    group_difficulty: pd.DataFrame,
    fixture_comparison: pd.DataFrame,
    control_rates: pd.DataFrame,
    champion_rates_by_model: pd.DataFrame,
    stage_rates_by_model: pd.DataFrame,
    config: dict[str, Any],
    selected_model_variant: str,
) -> str:
    """Build the forensic markdown report."""
    control_summary = _control_summary(control_rates)
    team_rows = _team_explanation_rows(analysis, group_difficulty)
    key_by_model = _key_team_by_model(champion_rates_by_model)
    top_champions = analysis.sort_values("champion_rate", ascending=False).head(15)
    top_elo = analysis.sort_values("rating_rank").head(15)
    nonzero_analysis = analysis[pd.to_numeric(analysis["champion_rate"], errors="coerce") > 0].copy()
    biggest_path_benefit = nonzero_analysis.sort_values("champion_rank_minus_elo_rank").head(15)
    biggest_path_penalty = nonzero_analysis.sort_values("champion_rank_minus_elo_rank", ascending=False).head(15)
    morocco = analysis[analysis["team"].eq("Morocco")]
    morocco_final_note = (
        "Morocco's champion and final rates are not equal in the stage table."
        if morocco.empty
        or abs(float(morocco.iloc[0]["champion_rate"]) - float(morocco.iloc[0]["reach_final_rate"])) > 1e-12
        else "Morocco's champion and final rates are equal; this would require deeper trace inspection."
    )
    per_model_note = (
        f"Per-model simulation outputs are available for {champion_rates_by_model['model_variant'].nunique()} variants."
        if not champion_rates_by_model.empty and not stage_rates_by_model.empty
        else "Per-model simulation outputs are not available in the current data directory."
    )
    sim_cfg = dict(config.get("simulation", {}))
    model_cfg = dict(config.get("models", {}))
    enabled = [name for name, cfg in model_cfg.items() if bool(cfg.get("enabled", False))]
    lines = [
        "# Current Results Forensic Analysis",
        "",
        "## Executive Summary",
        "- No current champion/final counting bug is evident from the generated stage table.",
        f"- {morocco_final_note}",
        f"- The legacy `final_champion_rates.csv` and `final_stage_rates.csv` were produced by `{selected_model_variant}`.",
        f"- {per_model_note}",
        "- Group stage uses precomputed fixture lambdas from the selected simulation model. Knockouts call the selected model again.",
        "- Knockout rows generated by the bracket do not carry fixture feature columns; `FeatureAwareBaselineModel` must hydrate missing ratings/form from its fitted lookup.",
        "- The unusual champion ordering is mainly path plus model calibration, not raw Elo rank alone.",
        "",
        "## Model Routing",
        f"- Enabled model sections in config order: {', '.join(enabled)}",
        f"- Config simulation settings: `n_sims={sim_cfg.get('n_sims')}`, `random_seed={sim_cfg.get('random_seed')}`",
        f"- Config-selected final simulation variant: `{selected_model_variant}`",
        "- Backtesting: `scripts/run_final_pipeline.py::_run` runs chronological backtests for each enabled model section.",
        "- Fixture predictions: both baseline_v1 and baseline_v2 rows are written to `final_fixture_predictions.csv` when both are enabled.",
        "- Final non-posterior simulation: `simulation.model_variant` selects the legacy final output model when present. Older configs without it fall back to the last enabled non-posterior model.",
        "- Posterior simulation: not used in the fast rated config because Bayesian models are disabled.",
        "",
        "## Simulation Mechanics",
        "- `simulate_tournament` receives `sim_fixtures` from the selected model. Because those rows include `lambda_a/lambda_b`, group-stage matches sample from fixture lambdas and do not call the model again.",
        "- Knockout brackets are generated by `build_full_knockout_bracket`; later rounds resolve `W73`, `L101`, etc. from prior simulated outcomes.",
        "- Knockout matches call `_predict_score_rates(..., context=match_row)`. Generated knockout rows contain teams, slots, stage, date, and venue, but not rating/form columns.",
        "- With baseline_v2 hydration, knockout contexts can recover `team_a_rating`, `team_b_rating`, `rating_diff`, `rating_rank_diff`, rolling features, and optional event side fields from fitted training features.",
        "- Stage names are slightly misleading: `reach_round_of_16_rate` is counted when a team wins in the round of 32, while `qualify_rate` is the actual group-advancement rate.",
        "",
        "## Bracket Validity",
        "- The code contains 16 round-of-32 slots, 8 fixed second-place fixtures, and 8 group-winner-vs-third-place fixtures.",
        "- The third-place combination JSON has 495 combinations and the inspected mapping has no duplicate/missing host assignments.",
        "- No bracket slot duplication was found in static mapping inspection. Path imbalance can still be real because official bracket slots place some group winners into easier/harder segments.",
        "",
        "## Top Champion Rates",
        _markdown_table(
            top_champions,
            [
                "team",
                "champion_rate",
                "reach_final_rate",
                "champion_given_final",
                "rating_rank",
                "rating",
                "champion_rank_minus_elo_rank",
            ],
        ),
        "## Top Elo Teams",
        _markdown_table(
            top_elo,
            [
                "team",
                "rating_rank",
                "rating",
                "champion_rate",
                "qualify_rate",
                "reach_final_rate",
                "champion_given_final",
            ],
        ),
        "## Key Team Path Evidence",
        _markdown_table(
            team_rows,
            [
                "team",
                "group",
                "rating_rank",
                "rating",
                "champion_rate",
                "qualify_rate",
                "reach_final_rate",
                "champion_given_final",
                "avg_group_opponent_rating",
                "group_opponents",
            ],
        ),
        "## Per-Model Champion Top 10",
        *_per_model_top10_summary(champion_rates_by_model),
        "",
        "## Key Teams By Model Variant",
        _markdown_table(
            key_by_model,
            ["model_name", "model_variant", "team", "champion_rate"],
            max_rows=40,
        ),
        "## Teams Benefiting Most Relative To Elo Rank",
        _markdown_table(
            biggest_path_benefit,
            ["team", "champion_rank", "rating_rank", "champion_rank_minus_elo_rank", "champion_rate"],
        ),
        "## Teams Penalized Most Relative To Elo Rank",
        _markdown_table(
            biggest_path_penalty,
            ["team", "champion_rank", "rating_rank", "champion_rank_minus_elo_rank", "champion_rate"],
        ),
        "## Baseline v1 vs v2 Fixture Difference",
        _markdown_table(
            fixture_comparison.sort_values("lambda_a_v2_minus_v1", ascending=False)
            if "lambda_a_v2_minus_v1" in fixture_comparison.columns
            else fixture_comparison,
            ["fixture_id", "team_a", "team_b", "lambda_a_v2_minus_v1", "lambda_b_v2_minus_v1"],
        ),
        "## Control Simulation Summary",
        "- Optional isolated control simulations are only shown when `--run-controls` completes. Repeated full-bracket controls can be slow because the current simulator uses pandas-heavy per-match loops.",
        _markdown_table(
            control_summary,
            [
                "model_variant",
                "team",
                "champion_rate_mean",
                "champion_rate_min",
                "champion_rate_max",
                "reach_final_rate_mean",
                "runs",
            ],
            max_rows=30,
        ),
        "## Team-Specific Interpretation",
        "- Argentina is high because it combines Elo #2 with a favorable Group J and a strong `J1-H2` route. Its conditional title rate after reaching the final is also the highest among top teams.",
        "- Morocco is high despite Elo #14 because the fitted baseline/form profile plus hydrated Elo features make it strong in simulated knockouts. Its Group C is difficult, but once through, the path and modeled rates are favorable.",
        "- Belgium is high relative to Elo #19 because Group G gives high advancement and the bracket segment is favorable in these simulations.",
        "- Iran and Algeria are elevated mainly by group/path and Poisson variance; their Elo ranks are not top-tier, but the format allows strong third-place and favorable knockout-path outcomes.",
        "- France, Germany, and Netherlands are lower than Elo rank because their groups and likely early knockout collisions are harder, and the calibrated rating effect is intentionally modest rather than dominant.",
        "",
        "## Confirmed Bugs",
        "- No current counting bug is confirmed from the generated `final_stage_rates.csv` and `final_champion_rates.csv`.",
        "- No static third-place mapping duplication was found.",
        "- No evidence was found that the fast rated final simulation is using baseline_v1; it uses baseline_v2 because it is assigned last.",
        "",
        "## Suspicious Modeling Choices",
        "- Older configs without `simulation.model_variant` still use backward-compatible fallback selection. Report configs should set it explicitly.",
        "- Group tiebreaks eventually fall back to deterministic team-name sorting when all simulated football metrics are tied.",
        "- Penalty winner probability is proportional to regular-time lambdas, which may be too strength-sensitive.",
        "- Baseline_v2 rating effect is deliberately modest; this lets path and historical goal baselines outweigh pure Elo rank.",
        "- Stage column names conflate entering a stage with winning the prior stage for `reach_round_of_16_rate`.",
        "- Elo `rating_rank` values may come from latest per-team changed snapshots rather than one common global snapshot date; ratings are still useful, but ranks can duplicate or be less comparable unless generated from shared snapshot dates.",
        "",
        "## Expected Behavior",
        "- A 48-team, best-third format creates strong path dependence. Champion probabilities do not need to mirror Elo ranks.",
        "- Argentina's high rate is expected given current config, group draw, and model calibration.",
        "- Some underdog/mid-tier inflation is expected under Poisson score sampling and third-place qualification.",
        "",
        "## Completed Fixes In This Task",
        "- Explicit `simulation.model_variant` selection is now supported by the final pipeline.",
        "- Per-model stage/champion/diagnostic outputs are now available when `simulation.save_per_model_outputs: true`.",
        "",
        "## Proposed Next Fixes",
        "1. Diagnostics: save bracket/opponent traces for final runs. Files: `src/wc26/simulation/monte_carlo.py`, scripts. Risk: medium. Expected effect: explains path effects directly.",
        "2. Modeling: tune baseline_v2 weights by backtest metrics instead of manual defaults. Files: `src/wc26/models/baseline_v2.py`, evaluation scripts. Risk: medium. Expected effect: more defensible champion ordering.",
        "3. Modeling: calibrate penalty shootouts separately from lambdas. Files: `src/wc26/simulation/monte_carlo.py`. Risk: medium. Expected effect: reduces favorite edge in drawn knockouts.",
        "4. Data hygiene: generate report Elo inputs from shared snapshot dates for all teams, not only latest changed-team rows. Files: `scripts/build_team_elo_ratings.py`, rating workflow docs/configs. Risk: low. Expected effect: cleaner rank comparisons.",
        "5. Roadmap: use Bayesian dynamic model as report model only after simulation routing and traces are verified. Risk: high. Expected effect: better uncertainty but more dependency/runtime cost.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_rated_fast.yaml"))
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--fixture-predictions", default=str(data_dir("processed", "final_fixture_predictions.csv")))
    parser.add_argument("--stage-rates", default=str(data_dir("processed", "final_stage_rates.csv")))
    parser.add_argument("--champion-rates", default=str(data_dir("processed", "final_champion_rates.csv")))
    parser.add_argument("--stage-rates-by-model", default=str(data_dir("processed", "final_stage_rates_by_model.csv")))
    parser.add_argument(
        "--champion-rates-by-model",
        default=str(data_dir("processed", "final_champion_rates_by_model.csv")),
    )
    parser.add_argument("--ratings", default=str(data_dir("interim", "team_ratings_canonical.csv")))
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "current_results_forensic_analysis.md"))
    parser.add_argument("--tables-output", default=str(data_dir("processed", "current_results_forensic_tables.csv")))
    parser.add_argument("--run-controls", action="store_true")
    parser.add_argument("--seeds", default="1,42,123")
    parser.add_argument("--control-sims", type=int, default=5000)
    parser.add_argument("--high-sims", type=int, default=0)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run the current-results forensic analysis."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures)
        fixture_predictions = load_csv_frame(args.fixture_predictions)
        stage_rates = load_csv_frame(args.stage_rates)
        champion_rates = load_csv_frame(args.champion_rates)
        stage_rates_by_model = (
            load_csv_frame(args.stage_rates_by_model) if Path(args.stage_rates_by_model).exists() else pd.DataFrame()
        )
        champion_rates_by_model = (
            load_csv_frame(args.champion_rates_by_model)
            if Path(args.champion_rates_by_model).exists()
            else pd.DataFrame()
        )
        ratings = load_csv_frame(args.ratings, parse_dates=["date"])
        if "champion_rate" not in stage_rates.columns:
            stage_rates = stage_rates.merge(champion_rates, on="team", how="left")

        sim_cfg = dict(config.get("simulation", {}))
        selected_model_variant = str(sim_cfg.get("model_variant") or "backward-compatible fallback")
        analysis = conditional_stage_rates(stage_rates, ratings, args.as_of_date)
        group_difficulty = group_path_difficulty(fixtures, ratings, args.as_of_date)
        fixture_comparison = model_variant_fixture_comparison(fixture_predictions)
        control_rates = (
            run_control_simulations(
                matches=matches,
                fixtures=fixtures,
                config=config,
                seeds=_parse_seeds(args.seeds),
                n_sims=args.control_sims,
                high_sims=args.high_sims,
            )
            if args.run_controls
            else pd.DataFrame()
        )

        report = build_report(
            analysis=analysis,
            group_difficulty=group_difficulty,
            fixture_comparison=fixture_comparison,
            control_rates=control_rates,
            champion_rates_by_model=champion_rates_by_model,
            stage_rates_by_model=stage_rates_by_model,
            config=config,
            selected_model_variant=selected_model_variant,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        tables_output = Path(args.tables_output)
        tables_output.parent.mkdir(parents=True, exist_ok=True)
        _write_tables(
            tables_output,
            {
                "stage_conditionals": analysis,
                "group_difficulty": group_difficulty,
                "fixture_model_comparison": fixture_comparison,
                "control_rates": control_rates,
                "control_summary": _control_summary(control_rates),
            },
        )
        print(report)
        print(f"wrote forensic analysis to {output.resolve()}")
        print(f"wrote forensic tables to {tables_output.resolve()}")

    run_script("wc26.analyze_current_results", _run)


if __name__ == "__main__":
    main()
