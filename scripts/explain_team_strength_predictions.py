"""Write fixture-level explanations for experimental team_strength_v1 predictions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


EXPLANATION_COLUMNS = [
    "team_a",
    "team_b",
    "team_a_attack_score",
    "team_b_attack_score",
    "team_a_defense_score",
    "team_b_defense_score",
    "attack_edge",
    "defense_edge",
    "form_edge",
    "pressure_edge",
    "rating_prior_edge",
    "xg_used",
    "coverage_pair",
    "final_lambda_a",
    "final_lambda_b",
    "model_adjustment_summary",
]


def build_explanations(matches: pd.DataFrame, fixtures: pd.DataFrame, index_path: str | Path) -> pd.DataFrame:
    """Predict fixtures and return explanation rows."""
    model = TeamStrengthModel(index_path=index_path).fit(matches)
    predictions = model.predict_fixture_rows(fixtures)
    out = pd.DataFrame(
        {
            "team_a": predictions["team_a"],
            "team_b": predictions["team_b"],
            "team_a_attack_score": predictions["team_a_attack_score"],
            "team_b_attack_score": predictions["team_b_attack_score"],
            "team_a_defense_score": predictions["team_a_defense_score"],
            "team_b_defense_score": predictions["team_b_defense_score"],
            "attack_edge": predictions["attack_edge"],
            "defense_edge": predictions["defense_edge"],
            "form_edge": predictions["form_edge"],
            "pressure_edge": predictions["pressure_edge"],
            "rating_prior_edge": predictions["rating_prior_edge"],
            "xg_used": predictions["xg_used"],
            "coverage_pair": predictions["coverage_pair"],
            "final_lambda_a": predictions["lambda_a"],
            "final_lambda_b": predictions["lambda_b"],
            "model_adjustment_summary": predictions["team_strength_reason"].astype(str)
            + "; log_adj="
            + predictions["team_strength_log_adjustment"].map(lambda value: f"{float(value):.4f}"),
        }
    )
    return out[EXPLANATION_COLUMNS]


def markdown_report(explanations: pd.DataFrame) -> str:
    """Build a compact markdown explanation report."""
    largest = explanations.copy()
    largest["abs_lambda_edge"] = (largest["final_lambda_a"] - largest["final_lambda_b"]).abs()
    largest = largest.sort_values("abs_lambda_edge", ascending=False).head(15)
    lines = [
        "# Team Strength Fixture Explanations",
        "",
        "Experimental only. These explanations show index effects for `team_strength_v1`.",
        "",
        f"- fixture rows: `{len(explanations)}`",
        f"- xG used rows: `{int(explanations['xg_used'].fillna(False).astype(bool).sum())}`",
        f"- average coverage pair: `{pd.to_numeric(explanations['coverage_pair'], errors='coerce').mean():.3f}`",
        "",
        "## Largest Lambda Edges",
        "",
        _markdown_table(
            largest[
                [
                    "team_a",
                    "team_b",
                    "attack_edge",
                    "defense_edge",
                    "pressure_edge",
                    "final_lambda_a",
                    "final_lambda_b",
                    "model_adjustment_summary",
                ]
            ]
        ),
        "",
    ]
    return "\n".join(lines)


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
        return f"{value:.4f}"
    return str(value)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched.csv")))
    parser.add_argument("--indexes", default=str(data_dir("processed", "team_strength_indexes.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "team_strength_fixture_explanations.md"))
    parser.add_argument("--csv-output", default=str(data_dir("processed", "team_strength_fixture_explanations.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write team-strength fixture explanations."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matches = load_csv_frame(args.matches)
        fixtures = load_csv_frame(args.fixtures)
        explanations = build_explanations(matches, fixtures, args.indexes)
        write_csv_artifact(
            explanations,
            args.csv_output,
            artifact_type="team_strength_fixture_explanations",
            source_paths=[args.matches, args.fixtures, args.indexes],
            params={},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown_report(explanations), encoding="utf-8")
        print(f"wrote team-strength fixture explanations to {output.resolve()}")
        print(f"wrote explanation rows to {Path(args.csv_output).resolve()}")

    run_script("wc26.explain_team_strength_predictions", _run)


if __name__ == "__main__":
    main()
