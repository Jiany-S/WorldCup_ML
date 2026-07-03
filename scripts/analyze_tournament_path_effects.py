"""Estimate tournament path effects from stage rates and fixture predictions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

PATH_COLUMNS = [
    "team",
    "group",
    "qualify_rate",
    "round_of_32_average_opponent_strength",
    "round_of_16_average_opponent_strength",
    "quarter_final_average_opponent_strength",
    "reach_final_rate",
    "champion_rate",
    "champion_per_final_rate",
    "path_advantage_score",
    "model_fixture_strength_score",
]


def analyze_path_effects(stage_rates: str | Path, fixture_input: str | Path, predictions: str | Path) -> pd.DataFrame:
    """Build approximate path-effect rows by team."""
    stage = pd.read_csv(stage_rates)
    fixtures = pd.read_csv(fixture_input)
    preds_path = _prediction_path(predictions)
    preds = pd.read_csv(preds_path) if preds_path.exists() else pd.DataFrame()
    strength = _fixture_strength_scores(preds)
    groups = _team_groups(fixtures)
    stage = stage.merge(groups, on="team", how="left").merge(strength, on="team", how="left")
    stage["model_fixture_strength_score"] = pd.to_numeric(stage["model_fixture_strength_score"], errors="coerce").fillna(0.0)
    strength_lookup = dict(zip(stage["team"], stage["model_fixture_strength_score"]))
    rows = []
    for row in stage.to_dict("records"):
        team = row["team"]
        group = row.get("group")
        group_opp = _group_opponent_strength(fixtures, team, strength_lookup)
        r32 = _weighted_opponent_strength(stage, team, "qualify_rate")
        r16 = _weighted_opponent_strength(stage, team, "reach_round_of_16_rate")
        qf = _weighted_opponent_strength(stage, team, "reach_quarter_final_rate")
        champion = float(row.get("champion_rate", 0.0) or 0.0)
        final = float(row.get("reach_final_rate", 0.0) or 0.0)
        path_advantage = -_mean_present([group_opp, r32, r16, qf])
        rows.append(
            {
                "team": team,
                "group": group,
                "qualify_rate": row.get("qualify_rate"),
                "round_of_32_average_opponent_strength": group_opp,
                "round_of_16_average_opponent_strength": r32,
                "quarter_final_average_opponent_strength": qf,
                "reach_final_rate": final,
                "champion_rate": champion,
                "champion_per_final_rate": champion / final if final > 0 else 0.0,
                "path_advantage_score": path_advantage,
                "model_fixture_strength_score": row.get("model_fixture_strength_score"),
            }
        )
    return pd.DataFrame(rows, columns=PATH_COLUMNS).sort_values("champion_rate", ascending=False).reset_index(drop=True)


def build_report(frame: pd.DataFrame) -> str:
    """Build markdown path-effects report."""
    lines = [
        "# Path Effects Analysis",
        "",
        "Diagnostic only. Opponent-strength estimates are lightweight aggregates and do not require storing per-simulation traces.",
        "",
    ]
    if frame.empty:
        lines.append("No rows.")
        return "\n".join(lines)
    lines.extend(
        [
            "## Top Champion Rates",
            "",
            _markdown_table(frame.head(12)),
            "",
            "## Highest Path Advantage Scores",
            "",
            _markdown_table(frame.sort_values("path_advantage_score", ascending=False).head(12)),
            "",
            "## High Final Rate, Lower Champion Conversion",
            "",
            _markdown_table(frame.sort_values(["reach_final_rate", "champion_per_final_rate"], ascending=[False, True]).head(12)),
            "",
        ]
    )
    return "\n".join(lines)


def _fixture_strength_scores(preds: pd.DataFrame) -> pd.DataFrame:
    if preds.empty:
        return pd.DataFrame(columns=["team", "model_fixture_strength_score"])
    rows = []
    for row in preds.to_dict("records"):
        lambda_a = pd.to_numeric(row.get("lambda_a"), errors="coerce")
        lambda_b = pd.to_numeric(row.get("lambda_b"), errors="coerce")
        if pd.isna(lambda_a) or pd.isna(lambda_b):
            continue
        rows.append({"team": row.get("team_a"), "edge": float(lambda_a) - float(lambda_b)})
        rows.append({"team": row.get("team_b"), "edge": float(lambda_b) - float(lambda_a)})
    if not rows:
        return pd.DataFrame(columns=["team", "model_fixture_strength_score"])
    return pd.DataFrame(rows).groupby("team", as_index=False)["edge"].mean().rename(columns={"edge": "model_fixture_strength_score"})


def _team_groups(fixtures: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in fixtures.iterrows():
        rows.append({"team": row["team_a"], "group": row.get("group")})
        rows.append({"team": row["team_b"], "group": row.get("group")})
    return pd.DataFrame(rows).drop_duplicates("team")


def _group_opponent_strength(fixtures: pd.DataFrame, team: str, strength_lookup: dict[str, float]) -> float:
    opponents = []
    for row in fixtures.to_dict("records"):
        if row.get("team_a") == team:
            opponents.append(strength_lookup.get(row.get("team_b"), 0.0))
        elif row.get("team_b") == team:
            opponents.append(strength_lookup.get(row.get("team_a"), 0.0))
    return _mean_present(opponents)


def _weighted_opponent_strength(stage: pd.DataFrame, team: str, weight_col: str) -> float:
    if weight_col not in stage.columns:
        return 0.0
    others = stage[stage["team"].ne(team)].copy()
    weights = pd.to_numeric(others[weight_col], errors="coerce").fillna(0.0)
    values = pd.to_numeric(others["model_fixture_strength_score"], errors="coerce").fillna(0.0)
    if weights.sum() <= 0:
        return float(values.mean()) if len(values) else 0.0
    return float((values * weights).sum() / weights.sum())


def _mean_present(values: list[float]) -> float:
    clean = [float(value) for value in values if not pd.isna(value)]
    return sum(clean) / len(clean) if clean else 0.0


def _prediction_path(path: str | Path) -> Path:
    requested = Path(path)
    if requested.exists():
        return requested
    fallback = requested.with_name("final_fixture_predictions.csv")
    return fallback


def _markdown_table(frame: pd.DataFrame) -> str:
    headers = list(frame.columns)
    rows = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in frame.iterrows():
        rows.append("| " + " | ".join(_fmt(row[col]) for col in headers) + " |")
    return "\n".join(rows)


def _fmt(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-rates", default=str(data_dir("processed", "team_strength_time_decay", "full", "final_stage_rates.csv")))
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched_h2h.csv")))
    parser.add_argument("--predictions", default=str(data_dir("processed", "team_strength_time_decay", "full", "fixture_predictions.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "path_effects_analysis.md"))
    parser.add_argument("--csv-output", default=str(data_dir("processed", "path_effects_analysis.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write path-effects diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        effects = analyze_path_effects(args.stage_rates, args.fixture_input, args.predictions)
        write_csv_artifact(
            effects,
            args.csv_output,
            artifact_type="path_effects_analysis",
            source_paths=[args.stage_rates, args.fixture_input, _prediction_path(args.predictions)],
            params={"note": "diagnostic path-strength decomposition"},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(build_report(effects), encoding="utf-8")
        print(f"wrote path effects analysis to {output.resolve()}")
        print(f"path rows: {len(effects)}")

    run_script("wc26.analyze_tournament_path_effects", _run)


if __name__ == "__main__":
    main()

