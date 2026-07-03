"""Audit model realism without team-name-specific tuning."""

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


AUDIT_COLUMNS = [
    "team",
    "baseline_champion_rate",
    "team_strength_champion_rate",
    "champion_rate_delta",
    "reach_final_rate",
    "champion_per_final_rate",
    "overall_team_strength_score",
    "rating_prior_score",
    "overall_defense_score",
    "xg_coverage_rate",
    "flag_high_champion_weak_rating_prior",
    "flag_high_champion_path_driven",
    "flag_high_champion_poor_defense",
    "flag_high_champion_low_xg_coverage",
]


def build_realism_audit(
    baseline: str | Path,
    team_strength: str | Path,
    stage_rates: str | Path,
    indexes: str | Path,
    fixture_input: str | Path | None = None,
) -> pd.DataFrame:
    """Build team-level realism audit rows."""
    base = _champion_frame(baseline, "baseline_champion_rate")
    strength = _champion_frame(team_strength, "team_strength_champion_rate")
    stage = pd.read_csv(stage_rates) if Path(stage_rates).exists() else pd.DataFrame(columns=["team"])
    idx = pd.read_csv(indexes) if Path(indexes).exists() else pd.DataFrame(columns=["team_name"])
    if not idx.empty:
        idx = idx.rename(columns={"team_name": "team"})
    out = base.merge(strength, on="team", how="outer").merge(stage, on="team", how="left")
    keep_idx = [
        col
        for col in [
            "team",
            "overall_team_strength_score",
            "rating_prior_score",
            "overall_defense_score",
            "xg_coverage_rate",
            "score_confidence",
        ]
        if col in idx.columns
    ]
    if keep_idx:
        out = out.merge(idx[keep_idx], on="team", how="left")
    out["baseline_champion_rate"] = pd.to_numeric(out["baseline_champion_rate"], errors="coerce").fillna(0.0)
    out["team_strength_champion_rate"] = pd.to_numeric(out["team_strength_champion_rate"], errors="coerce").fillna(0.0)
    out["champion_rate_delta"] = out["team_strength_champion_rate"] - out["baseline_champion_rate"]
    if "reach_final_rate" not in out.columns:
        out["reach_final_rate"] = 0.0
    out["reach_final_rate"] = pd.to_numeric(out["reach_final_rate"], errors="coerce").fillna(0.0)
    out["champion_per_final_rate"] = (out["team_strength_champion_rate"] / out["reach_final_rate"].where(out["reach_final_rate"].gt(0))).fillna(0.0)
    for col in ["overall_team_strength_score", "rating_prior_score", "overall_defense_score", "xg_coverage_rate"]:
        if col not in out.columns:
            out[col] = pd.NA
        out[col] = pd.to_numeric(out[col], errors="coerce")

    high_champ = out["team_strength_champion_rate"] >= out["team_strength_champion_rate"].quantile(0.85)
    weak_rating = out["rating_prior_score"] < out["rating_prior_score"].median()
    poor_defense = out["overall_defense_score"] < out["overall_defense_score"].median()
    low_xg = out["xg_coverage_rate"].fillna(0.0) < 0.25
    high_final_low_conversion = (out["reach_final_rate"] >= out["reach_final_rate"].quantile(0.85)) & (
        out["champion_per_final_rate"] <= out["champion_per_final_rate"].median()
    )
    out["flag_high_champion_weak_rating_prior"] = high_champ & weak_rating
    out["flag_high_champion_path_driven"] = high_champ & high_final_low_conversion
    out["flag_high_champion_poor_defense"] = high_champ & poor_defense
    out["flag_high_champion_low_xg_coverage"] = high_champ & low_xg
    return out.reindex(columns=AUDIT_COLUMNS).sort_values("team_strength_champion_rate", ascending=False).reset_index(drop=True)


def build_report(audit: pd.DataFrame) -> str:
    """Build markdown realism audit."""
    lines = [
        "# Model Realism Audit",
        "",
        "Diagnostic only. No team-specific manual boosts, nerfs, or hardcoded champion probabilities are applied.",
        "",
    ]
    if audit.empty:
        lines.append("No rows.")
        return "\n".join(lines)
    lines.extend(
        [
            "## Top Team-Strength Champion Rates",
            "",
            _markdown_table(audit.sort_values("team_strength_champion_rate", ascending=False).head(12)[[
                "team",
                "team_strength_champion_rate",
                "reach_final_rate",
                "champion_per_final_rate",
                "overall_team_strength_score",
                "rating_prior_score",
            ]]),
            "",
            "## Largest Champion Rate Increases Vs Baseline",
            "",
            _markdown_table(audit.sort_values("champion_rate_delta", ascending=False).head(12)[["team", "baseline_champion_rate", "team_strength_champion_rate", "champion_rate_delta"]]),
            "",
            "## Largest Champion Rate Falls Vs Baseline",
            "",
            _markdown_table(audit.sort_values("champion_rate_delta").head(12)[["team", "baseline_champion_rate", "team_strength_champion_rate", "champion_rate_delta"]]),
            "",
            "## Flagged Rows",
            "",
            _markdown_table(
                audit[
                    audit[
                        [
                            "flag_high_champion_weak_rating_prior",
                            "flag_high_champion_path_driven",
                            "flag_high_champion_poor_defense",
                            "flag_high_champion_low_xg_coverage",
                        ]
                    ].any(axis=1)
                ].head(20)
            ),
            "",
        ]
    )
    return "\n".join(lines)


def _champion_frame(path: str | Path, column: str) -> pd.DataFrame:
    frame = pd.read_csv(path) if Path(path).exists() else pd.DataFrame(columns=["team", "champion_rate"])
    if "champion_rate" not in frame.columns:
        raise ValueError(f"{path} must include champion_rate")
    return frame[["team", "champion_rate"]].rename(columns={"champion_rate": column})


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
    parser.add_argument("--baseline", default=str(data_dir("processed", "final_champion_rates.csv")))
    parser.add_argument("--team-strength", default=str(data_dir("processed", "team_strength_time_decay", "full", "final_champion_rates.csv")))
    parser.add_argument("--stage-rates", default=str(data_dir("processed", "team_strength_time_decay", "full", "final_stage_rates.csv")))
    parser.add_argument("--indexes", default=str(data_dir("processed", "team_strength_indexes_time_decay.csv")))
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched_h2h.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "model_realism_audit.md"))
    parser.add_argument("--csv-output", default=str(data_dir("processed", "model_realism_audit.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write model realism audit artifacts."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        audit = build_realism_audit(args.baseline, args.team_strength, args.stage_rates, args.indexes, args.fixture_input)
        write_csv_artifact(
            audit,
            args.csv_output,
            artifact_type="model_realism_audit",
            source_paths=[args.baseline, args.team_strength, args.stage_rates, args.indexes, args.fixture_input],
            params={"note": "diagnostic only; no team-specific tuning"},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(build_report(audit), encoding="utf-8")
        print(f"wrote model realism audit to {output.resolve()}")
        print(f"audit rows: {len(audit)}")

    run_script("wc26.audit_model_realism", _run)


if __name__ == "__main__":
    main()
