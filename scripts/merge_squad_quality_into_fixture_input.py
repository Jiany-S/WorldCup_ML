"""Merge 2026 squad-quality features into fixture prediction input."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


SIDE_FEATURES = [
    "squad_quality_score",
    "squad_experience_score",
    "squad_age_balance_score",
    "squad_depth_score",
    "overall_squad_prior_score",
    "squad_value_total",
    "squad_value_mean",
    "average_age",
    "total_caps",
    "average_caps",
    "fifa_ranking_pre_tournament",
    "fifa_rank_score",
    "elo_rating",
    "elo_rating_score",
    "coverage_score",
    "top5_league_players",
    "domestic_league_players",
]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-input", default=str(ROOT / "data" / "processed" / "fixture_prediction_input_sportmonks_national_enriched_h2h.csv"))
    parser.add_argument("--squad-features", default=str(ROOT / "data" / "processed" / "squad_quality_features_2026.csv"))
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "fixture_prediction_input_sportmonks_national_enriched_h2h_squad.csv"))
    return parser


def merge_squad_quality_into_fixture_input(
    fixture_input_path: str | Path,
    squad_features_path: str | Path,
    output_path: str | Path,
) -> pd.DataFrame:
    """Merge squad feature rows onto team_a/team_b fixture rows."""
    fixtures = pd.read_csv(fixture_input_path)
    features = pd.read_csv(squad_features_path)
    if not {"team_a", "team_b"}.issubset(fixtures.columns):
        raise ValueError("fixture input must include team_a and team_b")
    if "team" not in features.columns:
        raise ValueError("squad feature input must include team")
    keep = ["team"] + [col for col in SIDE_FEATURES if col in features.columns]
    feature_subset = features[keep].copy()
    out = fixtures.merge(_prefixed(feature_subset, "team_a"), on="team_a", how="left")
    out = out.merge(_prefixed(feature_subset, "team_b"), on="team_b", how="left")
    out = _add_differences(out)
    write_csv_artifact(
        out,
        output_path,
        artifact_type="fixture_prediction_input_with_squad_quality",
        source_paths=[fixture_input_path, squad_features_path],
    )
    return out


def _prefixed(features: pd.DataFrame, side: str) -> pd.DataFrame:
    return features.rename(columns={"team": side, **{col: f"{side}_{col}" for col in features.columns if col != "team"}})


def _add_differences(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    _diff(out, "squad_quality_diff", "team_a_squad_quality_score", "team_b_squad_quality_score")
    _diff(out, "squad_depth_diff", "team_a_squad_depth_score", "team_b_squad_depth_score")
    _diff(out, "squad_experience_diff", "team_a_squad_experience_score", "team_b_squad_experience_score")
    _diff(out, "squad_age_balance_diff", "team_a_squad_age_balance_score", "team_b_squad_age_balance_score")
    _diff(out, "squad_value_diff", "team_a_squad_value_total", "team_b_squad_value_total")
    _diff(out, "average_age_diff", "team_a_average_age", "team_b_average_age")
    _diff(out, "experience_diff", "team_a_total_caps", "team_b_total_caps")
    _diff(out, "fifa_rank_diff", "team_a_fifa_ranking_pre_tournament", "team_b_fifa_ranking_pre_tournament")
    _diff(out, "elo_rating_diff", "team_a_elo_rating", "team_b_elo_rating")
    _diff(out, "squad_prior_diff", "team_a_overall_squad_prior_score", "team_b_overall_squad_prior_score")
    return out


def _diff(frame: pd.DataFrame, output: str, left: str, right: str) -> None:
    left_values = pd.to_numeric(frame.get(left), errors="coerce")
    right_values = pd.to_numeric(frame.get(right), errors="coerce")
    frame[output] = left_values - right_values


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        out = merge_squad_quality_into_fixture_input(args.fixture_input, args.squad_features, args.output)
        print(f"wrote squad-quality fixture input: {args.output}")
        print(f"rows: {len(out)}")

    run_script("wc26.merge_squad_quality_into_fixture_input", _run)


if __name__ == "__main__":
    main()
