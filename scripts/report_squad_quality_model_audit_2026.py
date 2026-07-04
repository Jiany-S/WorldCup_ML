"""Report 2026 squad-quality model output deltas."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.script_runner import run_script


WATCHED_TEAMS = ["Belgium", "Morocco", "France", "Spain", "Argentina", "Brazil", "England", "Portugal"]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--squad-stage", default=str(ROOT / "data" / "processed" / "squad_quality_2026" / "full" / "final_stage_rates.csv"))
    parser.add_argument("--squad-champions", default=str(ROOT / "data" / "processed" / "squad_quality_2026" / "full" / "final_champion_rates.csv"))
    parser.add_argument("--baseline-stage", default=str(ROOT / "data" / "processed" / "calibrated_ensemble_v2" / "full" / "final_stage_rates.csv"))
    parser.add_argument("--baseline-champions", default=str(ROOT / "data" / "processed" / "calibrated_ensemble_v2" / "full" / "final_champion_rates.csv"))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "squad_quality_model_audit_2026.md"))
    return parser


def write_squad_quality_model_audit(
    squad_stage_path: str | Path,
    squad_champions_path: str | Path,
    baseline_stage_path: str | Path,
    baseline_champions_path: str | Path,
    output_path: str | Path,
) -> pd.DataFrame:
    """Write squad-quality model audit report."""
    squad_stage = _read_csv(squad_stage_path)
    squad_champs = _read_csv(squad_champions_path)
    baseline_stage = _read_csv(baseline_stage_path)
    baseline_champs = _read_csv(baseline_champions_path)
    deltas = _champion_deltas(squad_champs, baseline_champs)
    watched = deltas[deltas["team"].isin(WATCHED_TEAMS)] if not deltas.empty else pd.DataFrame()
    lines = [
        "# 2026 Squad Quality Model Audit",
        "",
        "Diagnostic only. This compares generated model outputs and does not use betting data or completed-match 2026 data.",
        "",
        "## Squad Model Champion Top 15",
        "",
        _markdown_table(squad_champs.sort_values("champion_rate", ascending=False), max_rows=15),
        "",
        "## Squad Model Final Top 15",
        "",
        _markdown_table(squad_stage.sort_values("reach_final_rate", ascending=False)[["team", "reach_final_rate", "champion_rate"]], max_rows=15),
        "",
        "## Squad Model Semi-Final Top 15",
        "",
        _markdown_table(squad_stage.sort_values("reach_semi_final_rate", ascending=False)[["team", "reach_semi_final_rate", "reach_final_rate", "champion_rate"]], max_rows=15),
        "",
        "## Biggest Champion Probability Increases",
        "",
        _markdown_table(deltas.sort_values("champion_rate_delta", ascending=False), max_rows=15),
        "",
        "## Biggest Champion Probability Decreases",
        "",
        _markdown_table(deltas.sort_values("champion_rate_delta"), max_rows=15),
        "",
        "## Watched Team Changes",
        "",
        _markdown_table(watched.sort_values("team"), max_rows=20),
        "",
    ]
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
    return deltas


def _champion_deltas(squad_champs: pd.DataFrame, baseline_champs: pd.DataFrame) -> pd.DataFrame:
    if squad_champs.empty:
        return pd.DataFrame()
    squad = squad_champs[["team", "champion_rate"]].rename(columns={"champion_rate": "squad_champion_rate"})
    if baseline_champs.empty:
        squad["baseline_champion_rate"] = pd.NA
        squad["champion_rate_delta"] = pd.NA
        return squad
    base = baseline_champs[["team", "champion_rate"]].rename(columns={"champion_rate": "baseline_champion_rate"})
    out = squad.merge(base, on="team", how="left")
    out["champion_rate_delta"] = pd.to_numeric(out["squad_champion_rate"], errors="coerce") - pd.to_numeric(
        out["baseline_champion_rate"], errors="coerce"
    )
    return out


def _read_csv(path: str | Path) -> pd.DataFrame:
    csv_path = Path(path)
    return pd.read_csv(csv_path) if csv_path.exists() else pd.DataFrame()


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        write_squad_quality_model_audit(
            args.squad_stage,
            args.squad_champions,
            args.baseline_stage,
            args.baseline_champions,
            args.output,
        )
        print(f"wrote squad-quality model audit: {args.output}")

    run_script("wc26.report_squad_quality_model_audit_2026", _run)


if __name__ == "__main__":
    main()
