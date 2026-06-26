"""Diagnose tournament path outputs and knockout feature hydration assumptions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _latest_ratings(ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    working = ratings.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date, errors="raise")
    working = working[working["date"] <= cutoff].copy()
    if working.empty:
        return working
    return working.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)


def _markdown_table(frame: pd.DataFrame, columns: list[str], *, max_rows: int = 20) -> str:
    if frame is None or frame.empty:
        return "_No rows available._\n"
    subset = frame.loc[:, [col for col in columns if col in frame.columns]].head(max_rows)
    headers = list(subset.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def _champion_elo_mismatch(champion_rates: pd.DataFrame, latest_ratings: pd.DataFrame) -> pd.DataFrame:
    if champion_rates.empty or latest_ratings.empty:
        return pd.DataFrame()
    champions = champion_rates.copy()
    champions["champion_rank"] = champions["champion_rate"].rank(method="first", ascending=False).astype(int)
    elo = latest_ratings.copy()
    elo["elo_rank"] = pd.to_numeric(elo["rating_rank"], errors="coerce")
    merged = champions.merge(elo[["team", "rating", "rating_rank", "elo_rank"]], on="team", how="outer")
    merged["champion_rate"] = pd.to_numeric(merged["champion_rate"], errors="coerce").fillna(0.0)
    merged["rank_gap_champion_minus_elo"] = merged["champion_rank"] - merged["elo_rank"]
    return merged.sort_values(["champion_rate", "rating"], ascending=False)


def _stage_rates_for_top_elo(stage_rates: pd.DataFrame, latest_ratings: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    if stage_rates.empty or latest_ratings.empty:
        return pd.DataFrame()
    top_elo = latest_ratings.sort_values("rating_rank").head(top_n)[["team", "rating", "rating_rank"]]
    return top_elo.merge(stage_rates, on="team", how="left")


def _knockout_context_warning(fixtures: pd.DataFrame, matches: pd.DataFrame, model_variant: str) -> str:
    fixture_has_ratings = {"team_a_rating", "team_b_rating", "rating_diff"}.issubset(fixtures.columns)
    training_has_ratings = {"team_a_rating", "team_b_rating"}.issubset(matches.columns)
    if model_variant != "baseline_v2":
        return f"- INFO: requested model variant `{model_variant}` may not use feature hydration.\n"
    if not fixture_has_ratings:
        return "- WARNING: fixture rows lack rating feature columns; group-stage fixture predictions may be unrated.\n"
    if not training_has_ratings:
        return "- WARNING: match feature rows lack team ratings, so knockout hydration cannot recover rating edges.\n"
    return (
        "- OK: fixture rows are rated and match features contain ratings. Generated knockout rows should rely on "
        "FeatureAwareBaselineModel hydration because bracket rows do not carry fixture feature columns.\n"
    )


def _sample_hydrated_contexts(
    matches: pd.DataFrame,
    latest_ratings: pd.DataFrame,
    *,
    sample_size: int = 3,
) -> pd.DataFrame:
    if matches.empty or latest_ratings.empty:
        return pd.DataFrame()
    if not {"team_a", "team_b", "goals_a", "goals_b"}.issubset(matches.columns):
        return pd.DataFrame()
    model = FeatureAwareBaselineModel().fit(matches)
    top_teams = latest_ratings.sort_values("rating_rank")["team"].astype(str).head(max(sample_size + 1, 4)).tolist()
    rows: list[dict[str, Any]] = []
    for team_a, team_b in zip(top_teams, reversed(top_teams), strict=False):
        if team_a == team_b:
            continue
        hydrated = model.hydrate_context(team_a, team_b, {"stage": "round_of_32", "team_a": team_a, "team_b": team_b})
        rows.append(
            {
                "team_a": team_a,
                "team_b": team_b,
                "feature_context_source": hydrated.get("feature_context_source"),
                "team_a_rating": hydrated.get("team_a_rating"),
                "team_b_rating": hydrated.get("team_b_rating"),
                "rating_diff": hydrated.get("rating_diff"),
                "rating_rank_diff": hydrated.get("rating_rank_diff"),
            }
        )
        if len(rows) >= sample_size:
            break
    return pd.DataFrame(rows)


def _per_model_champion_summary(champion_rates_by_model: pd.DataFrame) -> list[str]:
    if champion_rates_by_model.empty or "model_variant" not in champion_rates_by_model.columns:
        return ["- Per-model champion outputs are not available."]
    lines: list[str] = []
    top_sets: dict[str, set[str]] = {}
    for variant, frame in champion_rates_by_model.groupby("model_variant"):
        top = frame.sort_values("champion_rate", ascending=False).head(10)
        teams = top["team"].astype(str).tolist()
        top_sets[str(variant)] = set(teams)
        lines.append(f"- `{variant}` top 10: {', '.join(teams)}")
    if {"baseline_v1", "baseline_v2"}.issubset(top_sets):
        overlap = top_sets["baseline_v1"] & top_sets["baseline_v2"]
        lines.append(f"- baseline_v1/baseline_v2 top-10 overlap: {len(overlap)}/10 ({', '.join(sorted(overlap))})")
        for team in ["Argentina", "Morocco", "Belgium"]:
            present = [variant for variant, teams in top_sets.items() if team in teams]
            lines.append(f"- `{team}` appears in top 10 for: {', '.join(present) if present else 'none'}")
    return lines


def build_tournament_path_markdown(
    *,
    matches: pd.DataFrame,
    fixtures: pd.DataFrame,
    fixture_predictions: pd.DataFrame,
    stage_rates: pd.DataFrame,
    champion_rates: pd.DataFrame,
    champion_rates_by_model: pd.DataFrame,
    ratings: pd.DataFrame,
    model_variant: str,
    as_of_date: str,
) -> str:
    """Build markdown diagnostics for tournament-path outputs."""
    latest = _latest_ratings(ratings, as_of_date)
    top_elo = latest.sort_values("rating_rank").head(20) if not latest.empty else latest
    top_champions = champion_rates.sort_values("champion_rate", ascending=False).head(20)
    mismatch = _champion_elo_mismatch(champion_rates, latest)
    top_elo_stage = _stage_rates_for_top_elo(stage_rates, latest)
    hydrated_samples = _sample_hydrated_contexts(matches, latest)
    variants = (
        sorted(fixture_predictions["model_variant"].dropna().astype(str).unique())
        if "model_variant" in fixture_predictions.columns
        else []
    )

    lines = [
        "# Tournament Path Diagnostics",
        "",
        f"- selected legacy final simulation model_variant: `{model_variant}`",
        f"- fixture prediction variants present: {', '.join(variants) if variants else 'none'}",
        f"- as_of_date: `{as_of_date}`",
        "",
        "## Per-Model Champion Comparison",
        *_per_model_champion_summary(champion_rates_by_model),
        "",
        "## Knockout Context Warning",
        _knockout_context_warning(fixtures, matches, model_variant).rstrip(),
        "",
        "## Top Champion Rates",
        _markdown_table(top_champions, ["team", "champion_rate"]),
        "## Top Elo Teams",
        _markdown_table(top_elo, ["rating_rank", "team", "rating", "date", "source"]),
        "## Champion / Elo Mismatch",
        _markdown_table(
            mismatch,
            ["team", "champion_rank", "champion_rate", "rating_rank", "rating", "rank_gap_champion_minus_elo"],
        ),
        "## Stage Rates For Top Elo Teams",
        _markdown_table(
            top_elo_stage,
            [
                "team",
                "rating_rank",
                "rating",
                "qualify_rate",
                "reach_round_of_16_rate",
                "reach_quarter_final_rate",
                "reach_semi_final_rate",
                "reach_final_rate",
                "champion_rate",
            ],
        ),
        "## Sample Hydrated Knockout Contexts",
        _markdown_table(
            hydrated_samples,
            [
                "team_a",
                "team_b",
                "feature_context_source",
                "team_a_rating",
                "team_b_rating",
                "rating_diff",
                "rating_rank_diff",
            ],
        ),
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for tournament path diagnostics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_rated_fast.yaml"))
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--fixture-predictions", default=str(data_dir("processed", "final_fixture_predictions.csv")))
    parser.add_argument("--stage-rates", default=str(data_dir("processed", "final_stage_rates.csv")))
    parser.add_argument("--champion-rates", default=str(data_dir("processed", "final_champion_rates.csv")))
    parser.add_argument(
        "--champion-rates-by-model",
        default=str(data_dir("processed", "final_champion_rates_by_model.csv")),
    )
    parser.add_argument("--ratings", default=str(data_dir("interim", "team_ratings_canonical.csv")))
    parser.add_argument("--model-variant", default=None)
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "tournament_path_diagnostics.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run tournament path diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures)
        fixture_predictions = load_csv_frame(args.fixture_predictions)
        stage_rates = load_csv_frame(args.stage_rates)
        champion_rates = load_csv_frame(args.champion_rates)
        champion_rates_by_model = (
            load_csv_frame(args.champion_rates_by_model)
            if Path(args.champion_rates_by_model).exists()
            else pd.DataFrame()
        )
        ratings = load_csv_frame(args.ratings, parse_dates=["date"])
        config = load_yaml_config(args.config) if Path(args.config).exists() else {}
        selected_variant = args.model_variant or str(dict(config.get("simulation", {})).get("model_variant", "baseline_v2"))
        markdown = build_tournament_path_markdown(
            matches=matches,
            fixtures=fixtures,
            fixture_predictions=fixture_predictions,
            stage_rates=stage_rates,
            champion_rates=champion_rates,
            champion_rates_by_model=champion_rates_by_model,
            ratings=ratings,
            model_variant=selected_variant,
            as_of_date=args.as_of_date,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
        print(markdown)
        print(f"wrote tournament path diagnostics to {output.resolve()}")

    run_script("wc26.diagnose_tournament_path", _run)


if __name__ == "__main__":
    main()
