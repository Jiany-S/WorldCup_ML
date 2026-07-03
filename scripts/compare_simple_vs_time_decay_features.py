"""Compare simple rolling Sportmonks features with recency-weighted features."""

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


COMPARE_COLUMNS = [
    "team_id",
    "team_name",
    "simple_prior_matches",
    "time_decay_prior_matches",
    "simple_goals_for_per_match",
    "time_decay_goals_for_per_match",
    "delta_goals_for_per_match",
    "simple_goals_against_per_match",
    "time_decay_goals_against_per_match",
    "delta_goals_against_per_match",
    "simple_xg_diff_per_match",
    "time_decay_xg_diff_per_match",
    "delta_xg_diff_per_match",
    "simple_pressure_for_per_match",
    "time_decay_pressure_for_per_match",
    "delta_pressure_for_per_match",
    "time_decay_form_effective_matches",
    "time_decay_profile_effective_matches",
    "time_decay_mean_match_age_days_weighted",
    "index_attack_score",
    "index_defense_score",
    "index_form_score",
    "index_score_confidence",
]


def compare_features(simple_rolling: str | Path, time_decay_rolling: str | Path, indexes: str | Path) -> pd.DataFrame:
    """Return latest-row feature deltas by team."""
    simple = _latest(pd.read_csv(simple_rolling), prefix="simple")
    decay = _latest(pd.read_csv(time_decay_rolling), prefix="time_decay")
    merged = simple.merge(decay, on=["team_id", "team_name"], how="outer")
    idx = pd.read_csv(indexes) if Path(indexes).exists() else pd.DataFrame()
    if not idx.empty:
        idx["team_id"] = idx["team_id"].astype("string")
        idx = idx.rename(
            columns={
                "overall_attack_score": "index_attack_score",
                "overall_defense_score": "index_defense_score",
                "form_score": "index_form_score",
                "score_confidence": "index_score_confidence",
            }
        )
        merged = merged.merge(
            idx[["team_id", "index_attack_score", "index_defense_score", "index_form_score", "index_score_confidence"]],
            on="team_id",
            how="left",
        )
    for col in ["goals_for_per_match", "goals_against_per_match", "xg_diff_per_match", "pressure_for_per_match"]:
        merged[f"delta_{col}"] = pd.to_numeric(merged.get(f"time_decay_{col}"), errors="coerce") - pd.to_numeric(
            merged.get(f"simple_{col}"), errors="coerce"
        )
    out = merged.reindex(columns=COMPARE_COLUMNS)
    return out.loc[:, ~out.columns.duplicated()].copy()


def build_report(delta: pd.DataFrame) -> str:
    """Build markdown comparison report."""
    lines = ["# Simple Vs Time Decay Comparison", "", "Experimental diagnostics comparing equal-weight and exponential rolling features.", ""]
    if delta.empty:
        lines.append("No rows.")
        return "\n".join(lines)
    lines.extend(
        [
            f"- teams compared: `{len(delta)}`",
            f"- teams with changed goals-for feature: `{int(delta['delta_goals_for_per_match'].fillna(0).ne(0).sum())}`",
            f"- average time-decay form effective matches: `{delta['time_decay_form_effective_matches'].mean():.3f}`",
            "",
        ]
    )
    sections = [
        ("Biggest Goals-For Changes", "delta_goals_for_per_match"),
        ("Biggest Goals-Against Changes", "delta_goals_against_per_match"),
        ("Biggest xG Diff Changes", "delta_xg_diff_per_match"),
        ("Lowest Time-Decay Effective Samples", "time_decay_form_effective_matches"),
    ]
    for title, column in sections:
        lines.extend([f"## {title}", ""])
        if column not in delta.columns:
            lines.extend(["No rows.", ""])
            continue
        if column.startswith("delta_"):
            subset = delta.assign(_abs=delta[column].abs()).sort_values("_abs", ascending=False).head(15).drop(columns=["_abs"])
        else:
            subset = delta.sort_values(column).head(15)
        cols = list(dict.fromkeys([col for col in ["team_name", column, "simple_prior_matches", "time_decay_prior_matches", "time_decay_form_effective_matches", "time_decay_mean_match_age_days_weighted", "index_score_confidence"] if col in subset.columns]))
        lines.extend([_markdown_table(subset[cols]), ""])
    return "\n".join(lines)


def _latest(frame: pd.DataFrame, *, prefix: str) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["team_id", "team_name"])
    work = frame.copy()
    work["date"] = pd.to_datetime(work["date"], errors="coerce")
    work = work[work["date"].notna()].copy()
    work["team_id"] = work["team_id"].astype("string")
    latest = work.sort_values(["team_id", "date"]).groupby("team_id", as_index=False).tail(1)
    keep = [
        "team_id",
        "team_name",
        "prior_matches",
        "goals_for_per_match",
        "goals_against_per_match",
        "xg_diff_per_match",
        "pressure_for_per_match",
        "form_effective_matches",
        "profile_effective_matches",
        "mean_match_age_days_weighted",
    ]
    cols = [col for col in keep if col in latest.columns]
    latest = latest[cols].copy()
    return latest.rename(columns={col: f"{prefix}_{col}" for col in latest.columns if col not in {"team_id", "team_name"}})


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
    parser.add_argument("--simple-rolling", default=str(data_dir("processed", "sportmonks_national_team_rolling_features.csv")))
    parser.add_argument("--time-decay-rolling", default=str(data_dir("processed", "sportmonks_national_team_rolling_features_time_decay.csv")))
    parser.add_argument("--indexes", default=str(data_dir("processed", "team_strength_indexes_time_decay.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "simple_vs_time_decay_comparison.md"))
    parser.add_argument("--delta-output", default=str(data_dir("processed", "simple_vs_time_decay_feature_delta.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write simple-vs-decay comparison artifacts."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        delta = compare_features(args.simple_rolling, args.time_decay_rolling, args.indexes)
        write_csv_artifact(
            delta,
            args.delta_output,
            artifact_type="simple_vs_time_decay_feature_delta",
            source_paths=[args.simple_rolling, args.time_decay_rolling, args.indexes],
            params={},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(build_report(delta), encoding="utf-8")
        print(f"wrote time-decay comparison to {output.resolve()}")
        print(f"teams compared: {len(delta)}")

    run_script("wc26.compare_simple_vs_time_decay_features", _run)


if __name__ == "__main__":
    main()
