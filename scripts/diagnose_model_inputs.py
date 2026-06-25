"""Diagnose rated model inputs and final prediction extremeness."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def _latest_ratings(ratings: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    working = ratings.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date, errors="raise")
    working = working[working["date"] <= cutoff].copy()
    if working.empty:
        return working
    return working.sort_values(["team", "date"]).groupby("team", as_index=False).tail(1)


def _markdown_table(frame: pd.DataFrame, columns: list[str], *, max_rows: int = 30) -> str:
    if frame is None or frame.empty:
        return "_No rows available._\n"
    subset = frame.loc[:, [col for col in columns if col in frame.columns]].head(max_rows)
    headers = list(subset.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def _distribution_lines(frame: pd.DataFrame, columns: list[str]) -> list[str]:
    lines: list[str] = []
    for col in columns:
        if col not in frame.columns:
            lines.append(f"- `{col}`: missing")
            continue
        values = pd.to_numeric(frame[col], errors="coerce").dropna()
        if values.empty:
            lines.append(f"- `{col}`: no numeric values")
            continue
        quantiles = values.quantile([0, 0.1, 0.5, 0.9, 1.0])
        lines.append(
            f"- `{col}`: count={len(values)}, min={quantiles.iloc[0]:.3f}, "
            f"p10={quantiles.iloc[1]:.3f}, median={quantiles.iloc[2]:.3f}, "
            f"p90={quantiles.iloc[3]:.3f}, max={quantiles.iloc[4]:.3f}"
        )
    return lines


def _extreme_prediction_warning(predictions: pd.DataFrame) -> str:
    prob_cols = [col for col in ["p_team_a_win", "p_draw", "p_team_b_win"] if col in predictions.columns]
    if not prob_cols:
        return "- Prediction probabilities missing.\n"
    max_prob = predictions[prob_cols].apply(pd.to_numeric, errors="coerce").max(axis=1)
    extreme_count = int((max_prob > 0.85).sum())
    rate = extreme_count / len(predictions) if len(predictions) else 0.0
    level = "WARNING" if rate > 0.20 else "OK"
    return f"- {level}: {extreme_count}/{len(predictions)} fixture prediction rows have max outcome probability > 0.85.\n"


def _champion_elo_warning(champions: pd.DataFrame, ratings: pd.DataFrame) -> str:
    if champions.empty or ratings.empty or "team" not in champions.columns:
        return "- Champion/Elo top-10 comparison unavailable.\n"
    champion_rate_col = "champion_rate" if "champion_rate" in champions.columns else champions.columns[-1]
    champion_top = set(champions.sort_values(champion_rate_col, ascending=False).head(10)["team"].astype(str))
    elo_top = set(ratings.sort_values("rating_rank").head(10)["team"].astype(str))
    overlap = champion_top & elo_top
    level = "WARNING" if len(overlap) < 5 else "OK"
    return f"- {level}: champion top 10 and Elo top 10 overlap on {len(overlap)} teams.\n"


def build_diagnostic_markdown(
    *,
    matches: pd.DataFrame,
    fixtures: pd.DataFrame,
    ratings: pd.DataFrame,
    fixture_predictions: pd.DataFrame,
    champion_rates: pd.DataFrame,
    as_of_date: str,
) -> str:
    """Build markdown diagnostics for rated model inputs and outputs."""
    latest = _latest_ratings(ratings, as_of_date)
    top_elo = latest.sort_values("rating_rank").head(30) if not latest.empty else latest
    top_champions = (
        champion_rates.sort_values("champion_rate", ascending=False).head(30)
        if "champion_rate" in champion_rates.columns
        else champion_rates.head(30)
    )
    model_variants = (
        sorted(fixture_predictions["model_variant"].dropna().astype(str).unique())
        if "model_variant" in fixture_predictions.columns
        else []
    )
    fixture_edges = fixtures.copy()
    edge_cols = [col for col in ["rating_diff", "rating_rank_diff"] if col in fixture_edges.columns]
    if edge_cols:
        fixture_edges["_max_abs_edge"] = fixture_edges[edge_cols].apply(pd.to_numeric, errors="coerce").abs().max(axis=1)
        fixture_edges = fixture_edges.sort_values("_max_abs_edge", ascending=False)
    lambda_gaps = fixture_predictions.copy()
    if {"lambda_a", "lambda_b"}.issubset(lambda_gaps.columns):
        lambda_gaps["lambda_gap_abs"] = (
            pd.to_numeric(lambda_gaps["lambda_a"], errors="coerce")
            - pd.to_numeric(lambda_gaps["lambda_b"], errors="coerce")
        ).abs()
        lambda_gaps = lambda_gaps.sort_values("lambda_gap_abs", ascending=False)

    lines = [
        "# Model Input Diagnostics",
        "",
        f"- as_of_date: `{as_of_date}`",
        f"- model variants present: {', '.join(model_variants) if model_variants else 'none'}",
        "",
        "## Warnings",
        _extreme_prediction_warning(fixture_predictions).rstrip(),
        _champion_elo_warning(champion_rates, top_elo).rstrip(),
        "",
        "## Latest Top 30 Elo Teams",
        _markdown_table(top_elo, ["rating_rank", "team", "rating", "date", "source", "rating_type"]),
        "## Top 30 Champion Rates",
        _markdown_table(top_champions, ["team", "champion_rate"]),
        "## Rating Edge Distributions",
        *_distribution_lines(fixtures, ["rating_diff", "rating_rank_diff"]),
        "",
        "## Largest Fixture Rating Edges",
        _markdown_table(
            fixture_edges,
            ["fixture_id", "team_a", "team_b", "rating_diff", "rating_rank_diff", "team_a_rating", "team_b_rating"],
        ),
        "## Largest Lambda Gaps",
        _markdown_table(
            lambda_gaps,
            ["fixture_id", "model_variant", "team_a", "team_b", "lambda_a", "lambda_b", "lambda_gap_abs", "p_team_a_win", "p_team_b_win"],
        ),
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for model input diagnostics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--ratings", default=str(data_dir("interim", "team_ratings_canonical.csv")))
    parser.add_argument("--fixture-predictions", default=str(data_dir("processed", "final_fixture_predictions.csv")))
    parser.add_argument("--champion-rates", default=str(data_dir("processed", "final_champion_rates.csv")))
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "model_input_diagnostics.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run model input diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        fixtures = load_csv_frame(args.fixtures)
        ratings = load_csv_frame(args.ratings, parse_dates=["date"])
        fixture_predictions = load_csv_frame(args.fixture_predictions)
        champion_rates = load_csv_frame(args.champion_rates)
        markdown = build_diagnostic_markdown(
            matches=matches,
            fixtures=fixtures,
            ratings=ratings,
            fixture_predictions=fixture_predictions,
            champion_rates=champion_rates,
            as_of_date=args.as_of_date,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
        print(markdown)
        print(f"wrote model input diagnostics to {output.resolve()}")

    run_script("wc26.diagnose_model_inputs", _run)


if __name__ == "__main__":
    main()
