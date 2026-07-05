"""Run and report 2026 squad-prior sensitivity over squad_quality_weight."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


WATCHED_TEAMS = ["Belgium", "Morocco", "France", "Spain", "Argentina", "Brazil", "England", "Portugal"]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-config", default=str(ROOT / "configs" / "final_pipeline_report_squad_quality_2026_full.yaml"))
    parser.add_argument("--baseline-champions", default=str(ROOT / "data" / "processed" / "calibrated_ensemble_v2" / "full" / "final_champion_rates.csv"))
    parser.add_argument("--weights", default="0.00,0.04,0.08,0.12,0.16")
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "squad_quality_2026" / "squad_prior_sensitivity.csv"))
    parser.add_argument("--report", default=str(ROOT / "reports" / "tables" / "squad_prior_sensitivity_2026.md"))
    parser.add_argument("--config-dir", default=str(ROOT / "data" / "processed" / "squad_quality_2026" / "sensitivity_configs"))
    parser.add_argument("--skip-runs", action="store_true")
    return parser


def run_sensitivity(args: argparse.Namespace) -> pd.DataFrame:
    """Run pipeline once per weight and summarize outputs."""
    weights = [float(value.strip()) for value in str(args.weights).split(",") if value.strip()]
    base_config = Path(args.base_config)
    config_template = yaml.safe_load(base_config.read_text(encoding="utf-8"))
    config_dir = Path(args.config_dir)
    config_dir.mkdir(parents=True, exist_ok=True)
    baseline = _read_champions(args.baseline_champions)
    rows: list[dict[str, Any]] = []
    for weight in weights:
        label = _weight_label(weight)
        data_dir = ROOT / "data" / "processed" / "squad_quality_2026" / "sensitivity" / label
        report_dir = ROOT / "reports" / "tables" / "squad_quality_2026" / "sensitivity" / label
        config_path = config_dir / f"squad_prior_{label}.yaml"
        config = _config_for_weight(config_template, weight, data_dir, report_dir)
        config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        if not args.skip_runs:
            subprocess.run([sys.executable, str(ROOT / "scripts" / "run_final_pipeline.py"), "--config", str(config_path)], check=True)
        rows.extend(_summarize_weight(weight, data_dir, baseline))
    summary = pd.DataFrame(rows)
    write_csv_artifact(summary, args.output, artifact_type="squad_prior_sensitivity_2026", source_paths=[base_config])
    write_report(summary, args.report)
    return summary


def _config_for_weight(template: dict[str, Any], weight: float, data_dir: Path, report_dir: Path) -> dict[str, Any]:
    config = yaml.safe_load(yaml.safe_dump(template))
    config["outputs"]["data_dir"] = str(data_dir.relative_to(ROOT))
    config["outputs"]["reports_tables_dir"] = str(report_dir.relative_to(ROOT))
    config["outputs"]["reports_figures_dir"] = str((ROOT / "reports" / "figures" / "squad_quality_2026" / "sensitivity" / _weight_label(weight)).relative_to(ROOT))
    config["models"]["calibrated_ensemble"]["squad_quality_weight"] = float(weight)
    config["simulation"]["show_progress"] = False
    return config


def _summarize_weight(weight: float, data_dir: Path, baseline: pd.DataFrame) -> list[dict[str, Any]]:
    metrics = _read_csv(data_dir / "final_model_comparison_metrics.csv")
    champions = _read_champions(data_dir / "final_champion_rates.csv")
    if champions.empty:
        return [{"row_type": "status", "squad_quality_weight": weight, "status": "missing_outputs"}]
    deltas = champions.merge(baseline, on="team", how="left", suffixes=("_squad", "_baseline"))
    if "champion_rate_baseline" in deltas:
        deltas["champion_rate_delta"] = deltas["champion_rate_squad"] - deltas["champion_rate_baseline"]
    else:
        deltas["champion_rate_delta"] = pd.NA
    model_metrics = metrics[metrics.get("model_variant", pd.Series(dtype=str)).astype(str).eq("calibrated_ensemble_v2")]
    metric_row = model_metrics.iloc[0].to_dict() if not model_metrics.empty else {}
    rows: list[dict[str, Any]] = [
        {
            "row_type": "metrics",
            "squad_quality_weight": weight,
            "log_loss": metric_row.get("log_loss"),
            "brier_score": metric_row.get("brier_score"),
            "status": "ok",
        }
    ]
    for rank, row in enumerate(champions.head(15).to_dict("records"), start=1):
        rows.append({"row_type": "champion_top15", "squad_quality_weight": weight, "rank": rank, **row})
    for row in deltas[deltas["team"].isin(WATCHED_TEAMS)].to_dict("records"):
        rows.append({"row_type": "watched_delta", "squad_quality_weight": weight, **row})
    for direction, frame in (
        ("increase", deltas.sort_values("champion_rate_delta", ascending=False).head(15)),
        ("decrease", deltas.sort_values("champion_rate_delta").head(15)),
    ):
        for rank, row in enumerate(frame.to_dict("records"), start=1):
            rows.append({"row_type": f"biggest_{direction}", "squad_quality_weight": weight, "rank": rank, **row})
    return rows


def write_report(summary: pd.DataFrame, path: str | Path) -> None:
    """Write markdown squad-prior sensitivity report."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 2026 Squad Prior Sensitivity",
        "",
        "Diagnostic only. No country-specific values, completed 2026 match/event/lineup/player-stat files, or betting data were used.",
        "",
    ]
    if summary.empty:
        lines.append("No sensitivity rows were generated.")
    else:
        metrics = summary[summary["row_type"].eq("metrics")][["squad_quality_weight", "log_loss", "brier_score", "status"]]
        lines.extend(["## Evaluation Metrics", "", _markdown_table(metrics), ""])
        lines.extend([_metrics_note(metrics), ""])
        top = summary[summary["row_type"].eq("champion_top15")][["squad_quality_weight", "rank", "team", "champion_rate"]]
        lines.extend(["## Champion Top 15 By Weight", "", _markdown_table(top, max_rows=100), ""])
        watched = summary[summary["row_type"].eq("watched_delta")][
            ["squad_quality_weight", "team", "champion_rate_squad", "champion_rate_baseline", "champion_rate_delta"]
        ]
        lines.extend(["## Watched Team Changes", "", _markdown_table(watched, max_rows=80), ""])
        increases = summary[summary["row_type"].eq("biggest_increase")][
            ["squad_quality_weight", "rank", "team", "champion_rate_squad", "champion_rate_baseline", "champion_rate_delta"]
        ]
        decreases = summary[summary["row_type"].eq("biggest_decrease")][
            ["squad_quality_weight", "rank", "team", "champion_rate_squad", "champion_rate_baseline", "champion_rate_delta"]
        ]
        lines.extend(["## Biggest Champion Probability Increases", "", _markdown_table(increases, max_rows=100), ""])
        lines.extend(["## Biggest Champion Probability Decreases", "", _markdown_table(decreases, max_rows=100), ""])
        lines.extend(["## France/Spain Versus Belgium/Morocco", "", _france_spain_note(watched), ""])
    report.write_text("\n".join(lines), encoding="utf-8")


def _france_spain_note(watched: pd.DataFrame) -> str:
    rows = []
    for weight, frame in watched.groupby("squad_quality_weight"):
        deltas = frame.set_index("team")["champion_rate_delta"].to_dict()
        france_spain_rise = deltas.get("France", 0) > 0 and deltas.get("Spain", 0) > 0
        belgium_morocco_rise = deltas.get("Belgium", 0) > 0 or deltas.get("Morocco", 0) > 0
        rows.append(
            f"- `{weight:.2f}`: France/Spain both rise: `{france_spain_rise}`; "
            f"Belgium or Morocco re-inflated: `{belgium_morocco_rise}`."
        )
    return "\n".join(rows) if rows else "_No watched-team rows._"


def _metrics_note(metrics: pd.DataFrame) -> str:
    if metrics.empty:
        return "_No evaluation metrics were available._"
    numeric = metrics[["log_loss", "brier_score"]].dropna(how="all")
    if numeric.nunique(dropna=False).max() <= 1:
        return (
            "_The available evaluation split is unchanged across squad-prior weights; "
            "use the champion-rate movement below as the 2026 squad-prior sensitivity signal._"
        )
    return "_Evaluation metrics vary across squad-prior weights._"


def _read_csv(path: str | Path) -> pd.DataFrame:
    csv_path = Path(path)
    return pd.read_csv(csv_path) if csv_path.exists() else pd.DataFrame()


def _read_champions(path: str | Path) -> pd.DataFrame:
    frame = _read_csv(path)
    if frame.empty:
        return frame
    return frame[["team", "champion_rate"]].copy()


def _weight_label(weight: float) -> str:
    return f"w_{weight:.2f}".replace(".", "_")


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 40) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        result = run_sensitivity(args)
        print(f"wrote squad-prior sensitivity csv: {args.output}")
        print(f"wrote squad-prior sensitivity report: {args.report}")
        print(f"rows: {len(result)}")

    run_script("wc26.report_squad_prior_sensitivity_2026", _run)


if __name__ == "__main__":
    main()
