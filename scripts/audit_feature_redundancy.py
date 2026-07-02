"""Audit feature redundancy before summing Sportmonks-derived signals."""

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

PRIMARY_FEATURES = [
    "goals_for_per_match",
    "goals_against_per_match",
    "xg_for_per_match",
    "xg_against_per_match",
    "shots_for_per_match",
    "shots_against_per_match",
    "shots_on_target_for_per_match",
    "shots_on_target_against_per_match",
    "pressure_coverage_rate",
    "sportmonks_coverage_score",
]

INDEX_FEEDS = {
    "attack_creation_score": ["xg_for_per_match", "shots_for_per_match", "shots_on_target_for_per_match"],
    "attack_finishing_score": ["goals_for_per_match - xg_for_per_match"],
    "defense_prevention_score": ["xg_against_per_match", "shots_against_per_match", "shots_on_target_against_per_match"],
    "defense_outcome_score": ["goals_against_per_match"],
    "pressure_score": ["pressure_for_per_match - pressure_against_per_match"],
    "form_score": ["goals_for_per_match - goals_against_per_match"],
    "rating_prior_score": ["fixture rating/Elo prior when available"],
}


def build_redundancy_audit(
    rolling_features: str | Path,
    indexes_path: str | Path,
    *,
    threshold: float = 0.80,
) -> tuple[pd.DataFrame, str]:
    """Build correlation matrix and markdown audit."""
    rolling = pd.read_csv(rolling_features)
    indexes = pd.read_csv(indexes_path)
    numeric = rolling[[col for col in PRIMARY_FEATURES if col in rolling.columns]].apply(pd.to_numeric, errors="coerce")
    corr = numeric.corr()
    high_pairs = []
    for i, left in enumerate(corr.columns):
        for right in corr.columns[i + 1 :]:
            value = corr.loc[left, right]
            if pd.notna(value) and abs(value) > threshold:
                high_pairs.append((left, right, float(value)))
    missingness = numeric.isna().mean().sort_values(ascending=False)
    coverage_cols = [col for col in indexes.columns if col.endswith("coverage_rate") or col == "data_coverage_score"]
    coverage = indexes[coverage_cols].apply(pd.to_numeric, errors="coerce").mean().sort_values()

    lines = [
        "# Feature Redundancy Audit",
        "",
        f"- correlation threshold: `{threshold:.2f}`",
        f"- rolling rows: `{len(rolling)}`",
        f"- index rows: `{len(indexes)}`",
        "",
        "## Highly Correlated Feature Pairs",
        "",
    ]
    if high_pairs:
        lines.extend(["| feature_a | feature_b | correlation |", "| --- | --- | --- |"])
        for left, right, value in high_pairs:
            lines.append(f"| {left} | {right} | {value:.3f} |")
    else:
        lines.append("No feature pairs exceeded the threshold.")
    lines.extend(["", "## Features That Should Not Be Summed Directly", ""])
    lines.extend(
        [
            "- `goals_for_per_match`, `xg_for_per_match`, `shots_for_per_match`, and `shots_on_target_for_per_match` overlap as attacking output/creation signals.",
            "- `goals_against_per_match`, `xg_against_per_match`, shots against, and shots-on-target against overlap as defensive outcome/prevention signals.",
            "- Pressure should remain separate from shots/xG because it can describe territory and tempo rather than direct shot quality.",
            "",
            "## Raw Feature To Index Map",
            "",
        ]
    )
    for index, feeds in INDEX_FEEDS.items():
        lines.append(f"- `{index}`: {', '.join(f'`{feed}`' for feed in feeds)}")
    lines.extend(["", "## Missingness By Feature", ""])
    lines.extend([f"- `{feature}`: `{rate:.3f}`" for feature, rate in missingness.items()])
    lines.extend(["", "## Coverage By Feature", ""])
    lines.extend([f"- `{feature}`: `{rate:.3f}`" for feature, rate in coverage.items()])
    lines.extend(
        [
            "",
            "## Recommendation",
            "",
            "Use the index columns as primary model inputs. Treat raw goals/xG/shots/SOT columns as diagnostic or fallback signals, not additive terms in the same formula.",
            "",
        ]
    )
    return corr.reset_index().rename(columns={"index": "feature"}), "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_national_team_rolling_features.csv")))
    parser.add_argument("--indexes", default=str(data_dir("processed", "team_strength_indexes.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "feature_redundancy_audit.md"))
    parser.add_argument("--corr-output", default=str(data_dir("processed", "feature_correlation_matrix.csv")))
    parser.add_argument("--threshold", type=float, default=0.80)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run the redundancy audit."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        corr, markdown = build_redundancy_audit(args.rolling_features, args.indexes, threshold=args.threshold)
        write_csv_artifact(
            corr,
            args.corr_output,
            artifact_type="feature_correlation_matrix",
            source_paths=[args.rolling_features, args.indexes],
            params={"threshold": args.threshold},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
        print(f"wrote redundancy audit to {output.resolve()}")
        print(f"wrote correlation matrix to {Path(args.corr_output).resolve()}")

    run_script("wc26.audit_feature_redundancy", _run)


if __name__ == "__main__":
    main()
