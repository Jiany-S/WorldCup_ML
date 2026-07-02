"""Report Sportmonks national-team coverage for WC fixture teams."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_wc_team_coverage_report(
    fixture_input: str | Path,
    mapping_path: str | Path,
    rolling_features: str | Path,
) -> tuple[str, pd.DataFrame]:
    """Build a markdown summary plus per-team coverage table."""
    teams = _fixture_teams(fixture_input)
    mapping = _read_mapping(mapping_path)
    rolling = _read_rolling(rolling_features)
    rows: list[dict[str, Any]] = []
    for team in teams:
        mapped = mapping[mapping["canonical_team"].astype(str).eq(team)].copy()
        accepted = mapped[mapped["mapping_status"].astype(str).str.casefold().eq("accepted")]
        mapping_status = accepted["mapping_status"].iloc[0] if not accepted.empty else (
            mapped["mapping_status"].iloc[0] if not mapped.empty else "unmapped"
        )
        team_id = _id_text(accepted["sportmonks_team_id"].iloc[0]) if not accepted.empty else pd.NA
        team_roll = rolling[rolling["team_id"].astype("string").eq(str(team_id))].copy() if pd.notna(team_id) else pd.DataFrame()
        latest = team_roll.sort_values("date").tail(1) if not team_roll.empty else pd.DataFrame()
        rows.append(
            {
                "canonical_team": team,
                "mapping_status": mapping_status,
                "sportmonks_team_id": team_id,
                "has_prior_matches": _numeric_latest(latest, "prior_matches") > 0,
                "stats_coverage": _numeric_latest(latest, "sportmonks_coverage_score") > 0,
                "xg_coverage": _numeric_latest(latest, "xg_coverage_rate") > 0,
                "lineup_coverage": _numeric_latest(latest, "lineup_coverage_rate") > 0,
                "pressure_coverage": _numeric_latest(latest, "pressure_coverage_rate") > 0,
                "manual_review_needed": str(mapping_status).casefold() != "accepted",
            }
        )
    coverage = pd.DataFrame(rows)
    markdown = _markdown(coverage, fixture_input, mapping_path, rolling_features)
    return markdown, coverage


def _fixture_teams(fixture_input: str | Path) -> list[str]:
    fixtures = pd.read_csv(fixture_input)
    teams = pd.concat([fixtures["team_a"], fixtures["team_b"]], ignore_index=True)
    return sorted(teams.dropna().astype(str).str.strip().unique())


def _read_mapping(path: str | Path) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame(columns=["canonical_team", "sportmonks_team_id", "mapping_status"])
    mapping = pd.read_csv(path)
    for column in ("canonical_team", "sportmonks_team_id", "mapping_status"):
        if column not in mapping.columns:
            mapping[column] = pd.NA
    mapping["sportmonks_team_id"] = mapping["sportmonks_team_id"].map(_id_text).astype("string")
    return mapping


def _read_rolling(path: str | Path) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame(columns=["team_id"])
    rolling = pd.read_csv(path)
    if "team_id" not in rolling.columns:
        rolling["team_id"] = pd.NA
    if "date" not in rolling.columns:
        rolling["date"] = pd.NA
    rolling["team_id"] = rolling["team_id"].map(_id_text).astype("string")
    rolling["date"] = pd.to_datetime(rolling["date"], errors="coerce")
    return rolling


def _numeric_latest(frame: pd.DataFrame, column: str) -> float:
    if frame.empty or column not in frame.columns:
        return 0.0
    value = pd.to_numeric(frame[column], errors="coerce").dropna()
    return float(value.iloc[-1]) if not value.empty else 0.0


def _id_text(value: Any) -> str | Any:
    if value is None or pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def _markdown(coverage: pd.DataFrame, fixture_input: str | Path, mapping_path: str | Path, rolling_features: str | Path) -> str:
    total = len(coverage)
    mapped = int(coverage["mapping_status"].astype(str).str.casefold().eq("accepted").sum()) if total else 0
    unmapped = total - mapped
    prior = int(coverage["has_prior_matches"].sum()) if total else 0
    stats = int(coverage["stats_coverage"].sum()) if total else 0
    xg = int(coverage["xg_coverage"].sum()) if total else 0
    lineups = int(coverage["lineup_coverage"].sum()) if total else 0
    pressure = int(coverage["pressure_coverage"].sum()) if total else 0
    zero = int((~coverage[["has_prior_matches", "stats_coverage", "xg_coverage", "lineup_coverage", "pressure_coverage"]].any(axis=1)).sum()) if total else 0
    review = int(coverage["manual_review_needed"].sum()) if total else 0
    unmapped_names = ", ".join(coverage.loc[coverage["mapping_status"].astype(str).str.casefold().ne("accepted"), "canonical_team"].astype(str))
    lines = [
        "# Sportmonks WC Team Coverage",
        "",
        f"- fixture input: `{fixture_input}`",
        f"- mapping: `{mapping_path}`",
        f"- rolling features: `{rolling_features}`",
        f"- total WC teams in fixture input: `{total}`",
        f"- mapped teams: `{mapped}`",
        f"- unmapped teams: `{unmapped}`",
        f"- teams with prior Sportmonks matches: `{prior}`",
        f"- teams with stats coverage: `{stats}`",
        f"- teams with xG coverage: `{xg}`",
        f"- teams with lineups coverage: `{lineups}`",
        f"- teams with pressure coverage: `{pressure}`",
        f"- teams with zero coverage: `{zero}`",
        f"- manual review needed: `{review}`",
        "",
        "Diagnostic only. No model weights, tournament rules, or baseline artifacts were changed.",
        "",
    ]
    if unmapped_names:
        lines.extend(["## Unmapped Or Review Needed", "", unmapped_names, ""])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for the WC team coverage report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--mapping", default=str(data_dir("processed", "sportmonks_national_team_mapping_resolved.csv")))
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_national_team_rolling_features.csv")))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "sportmonks_wc_team_coverage.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write the Sportmonks WC team coverage markdown report."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        markdown, _ = build_wc_team_coverage_report(args.fixture_input, args.mapping, args.rolling_features)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
        print(f"wrote Sportmonks WC team coverage report to {output.resolve()}")

    run_script("wc26.report_sportmonks_wc_team_coverage", _run)


if __name__ == "__main__":
    main()
