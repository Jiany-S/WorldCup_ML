"""Audit historical replay sensitivity to rating-prior sources."""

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


WATCH_TEAMS = {
    2010: ["Spain", "Netherlands", "Germany", "Uruguay"],
    2014: ["Germany", "Argentina", "Netherlands", "Brazil", "Spain"],
    2018: ["France", "Croatia", "Belgium", "England"],
    2022: ["Argentina", "France", "Croatia", "Morocco", "Belgium"],
    2026: ["Morocco"],
}


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default=str(ROOT / "data" / "processed" / "historical_replays" / "replay_metrics.csv"))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "historical_replays" / "rating_prior_source_audit.md"))
    parser.add_argument("--csv-output", default=str(ROOT / "data" / "processed" / "historical_replays" / "rating_prior_source_audit.csv"))
    parser.add_argument("--stage-dir", default=str(ROOT / "data" / "processed" / "historical_replays"))
    return parser


def build_rating_prior_audit(metrics: pd.DataFrame, stage_dir: str | Path) -> pd.DataFrame:
    """Build rating-prior audit rows from replay metrics and stage outputs."""
    if metrics.empty:
        return pd.DataFrame()
    data = metrics.copy()
    if "rating_prior_source" not in data.columns:
        data["rating_prior_source"] = "internal_rating"
    complete = data[data["status"].astype(str).eq("ok")].copy()
    rows: list[dict[str, object]] = []
    if not complete.empty:
        summary = (
            complete.groupby("rating_prior_source", as_index=False)
            .agg(
                average_log_loss=("match_log_loss", "mean"),
                average_brier=("match_brier_score", "mean"),
                average_stage_calibration=("average_probability_assigned_to_actual_stage", "mean"),
                average_actual_champion_probability=("actual_champion_probability", "mean"),
                average_actual_finalist_probability=("actual_runner_up_reach_final_probability", "mean"),
                replay_rows=("year", "count"),
            )
        )
        for row in summary.to_dict("records"):
            row["audit_type"] = "source_summary"
            rows.append(row)
    skipped = data[~data["status"].astype(str).eq("ok")]
    for row in skipped[["year", "model_variant", "rating_prior_source", "skip_reason"]].drop_duplicates().to_dict("records"):
        row["audit_type"] = "skipped_source"
        rows.append(row)

    rows.extend(_sensitivity_rows(complete, Path(stage_dir)))
    return pd.DataFrame(rows)


def _sensitivity_rows(metrics: pd.DataFrame, stage_dir: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    if metrics.empty:
        return rows
    for year in sorted(metrics["year"].dropna().astype(int).unique()):
        teams = WATCH_TEAMS.get(year, [])
        variants = metrics.loc[metrics["year"].astype(int).eq(year), "model_variant"].dropna().astype(str).unique()
        for variant in variants:
            internal = _load_stage(stage_dir, year, variant, "internal_rating")
            if internal.empty:
                continue
            for source in sorted(set(metrics["rating_prior_source"].astype(str)) - {"internal_rating"}):
                other = _load_stage(stage_dir, year, variant, source)
                if other.empty:
                    continue
                merged = internal[["team", "champion_rate"]].merge(
                    other[["team", "champion_rate"]],
                    on="team",
                    suffixes=("_internal", f"_{source}"),
                )
                merged["champion_rate_delta"] = merged[f"champion_rate_{source}"] - merged["champion_rate_internal"]
                for direction, frame in (
                    ("inflated_most", merged.sort_values("champion_rate_delta", ascending=False).head(10)),
                    ("deflated_most", merged.sort_values("champion_rate_delta").head(10)),
                ):
                    for record in frame.to_dict("records"):
                        rows.append(
                            {
                                "audit_type": direction,
                                "year": year,
                                "model_variant": variant,
                                "rating_prior_source": source,
                                "team": record["team"],
                                "champion_rate_internal": record["champion_rate_internal"],
                                "champion_rate_source": record[f"champion_rate_{source}"],
                                "champion_rate_delta": record["champion_rate_delta"],
                            }
                        )
                watched = merged[merged["team"].isin(teams)]
                for record in watched.to_dict("records"):
                    rows.append(
                        {
                            "audit_type": "watch_team_sensitivity",
                            "year": year,
                            "model_variant": variant,
                            "rating_prior_source": source,
                            "team": record["team"],
                            "champion_rate_internal": record["champion_rate_internal"],
                            "champion_rate_source": record[f"champion_rate_{source}"],
                            "champion_rate_delta": record["champion_rate_delta"],
                        }
                    )
    return rows


def _load_stage(stage_dir: Path, year: int, variant: str, source: str) -> pd.DataFrame:
    path = stage_dir / f"{year}_{variant}_{source}_stage_rates.csv"
    if path.exists():
        return pd.read_csv(path)
    legacy = stage_dir / f"{year}_{variant}_stage_rates.csv"
    if source == "internal_rating" and legacy.exists():
        return pd.read_csv(legacy)
    return pd.DataFrame()


def write_audit_report(audit: pd.DataFrame, path: str | Path) -> None:
    """Write markdown rating-prior audit."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Rating Prior Source Audit",
        "",
        "Diagnostic only. This report compares requested rating-prior sources and does not claim a source is better unless metrics support it.",
        "",
    ]
    if audit.empty:
        lines.extend(["No audit rows were available.", ""])
    else:
        summary = audit[audit["audit_type"].eq("source_summary")].copy()
        skipped = audit[audit["audit_type"].eq("skipped_source")].copy()
        watch = audit[audit["audit_type"].eq("watch_team_sensitivity")].copy()
        summary_cols = [
            "rating_prior_source",
            "average_log_loss",
            "average_brier",
            "average_stage_calibration",
            "average_actual_champion_probability",
            "average_actual_finalist_probability",
            "replay_rows",
        ]
        skipped_cols = ["year", "model_variant", "rating_prior_source", "skip_reason"]
        watch_cols = [
            "year",
            "model_variant",
            "rating_prior_source",
            "team",
            "champion_rate_internal",
            "champion_rate_source",
            "champion_rate_delta",
        ]
        lines.extend(["## Source Metrics", "", _markdown_table(_select_columns(summary, summary_cols)), ""])
        lines.extend(["## Skipped Rating Sources", "", _markdown_table(_select_columns(skipped, skipped_cols), max_rows=120), ""])
        if not watch.empty:
            lines.extend(["## Watched Team Sensitivity", "", _markdown_table(_select_columns(watch, watch_cols), max_rows=120), ""])
        lines.extend(
            [
                "## Interpretation Notes",
                "",
                "- Missing FIFA ranking files cause FIFA source variants to skip; no values were invented.",
                "- Belgium/Morocco/France/Spain/Argentina/Germany sensitivity can only be judged for sources with completed stage outputs.",
                "- If only `internal_rating` and `none` complete, FIFA rank/points cannot yet be judged.",
                "",
            ]
        )
    report.write_text("\n".join(lines), encoding="utf-8")


def _select_columns(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Return requested report columns that are present."""
    if frame.empty:
        return frame
    return frame[[col for col in columns if col in frame.columns]]


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 40) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        metrics = pd.read_csv(args.metrics) if Path(args.metrics).exists() else pd.DataFrame()
        audit = build_rating_prior_audit(metrics, args.stage_dir)
        write_csv_artifact(audit, args.csv_output, artifact_type="rating_prior_source_audit", source_paths=[args.metrics])
        write_audit_report(audit, args.output)
        print(f"wrote rating prior audit: {args.output}")
        print(f"wrote rating prior audit csv: {args.csv_output}")

    run_script("wc26.audit_rating_prior_sources", _run)


if __name__ == "__main__":
    main()
