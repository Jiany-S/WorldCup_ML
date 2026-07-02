"""Resolve Sportmonks national-team mapping candidates with optional manual overrides."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

RESOLVED_COLUMNS = [
    "canonical_team",
    "sportmonks_team_id",
    "sportmonks_team_name",
    "mapping_source",
    "confidence_score",
    "mapping_status",
]

UNMAPPED_COLUMNS = [
    "canonical_team",
    "reason",
    "best_candidate_name",
    "best_confidence_score",
]

MANUAL_ACCEPT_STATUSES = {"accepted", "approved", "confirmed", "resolved", "manual"}


def resolve_team_mapping(
    candidates_path: str | Path,
    manual_mapping_path: str | Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Resolve mapping candidates into accepted/manual-review/unmapped outputs."""
    candidates = _read_candidates(candidates_path)
    manual = _read_manual_mapping(manual_mapping_path)
    teams = sorted(set(candidates["canonical_team"].dropna().astype(str)).union(set(manual["canonical_team"].dropna().astype(str))))
    resolved_rows: list[dict[str, Any]] = []
    unmapped_rows: list[dict[str, Any]] = []
    for team in teams:
        manual_row = _manual_row(manual, team)
        if manual_row is not None:
            resolved_rows.append(
                {
                    "canonical_team": team,
                    "sportmonks_team_id": _id_text(manual_row.get("sportmonks_team_id")),
                    "sportmonks_team_name": manual_row.get("sportmonks_team_name"),
                    "mapping_source": "manual",
                    "confidence_score": 1.0,
                    "mapping_status": "accepted",
                }
            )
            continue
        team_candidates = candidates[candidates["canonical_team"].astype(str).eq(team)].copy()
        accepted = _auto_accepted(team_candidates)
        if accepted is not None:
            resolved_rows.append(
                {
                    "canonical_team": team,
                    "sportmonks_team_id": _id_text(accepted.get("sportmonks_team_id")),
                    "sportmonks_team_name": accepted.get("sportmonks_team_name"),
                    "mapping_source": "auto",
                    "confidence_score": float(accepted.get("confidence_score", 0.0)),
                    "mapping_status": "accepted",
                }
            )
            continue
        best = _best_candidate(team_candidates)
        status = "manual_review" if best is not None and pd.notna(best.get("sportmonks_team_id")) else "unmapped"
        resolved_rows.append(
            {
                "canonical_team": team,
                "sportmonks_team_id": _id_text(best.get("sportmonks_team_id")) if best is not None else pd.NA,
                "sportmonks_team_name": best.get("sportmonks_team_name") if best is not None else pd.NA,
                "mapping_source": "candidate" if status == "manual_review" else "none",
                "confidence_score": float(best.get("confidence_score", 0.0)) if best is not None else 0.0,
                "mapping_status": status,
            }
        )
        unmapped_rows.append(
            {
                "canonical_team": team,
                "reason": "manual_review_required" if status == "manual_review" else "no_candidate",
                "best_candidate_name": best.get("sportmonks_team_name") if best is not None else pd.NA,
                "best_confidence_score": float(best.get("confidence_score", 0.0)) if best is not None else 0.0,
            }
        )
    return (
        pd.DataFrame(resolved_rows, columns=RESOLVED_COLUMNS),
        pd.DataFrame(unmapped_rows, columns=UNMAPPED_COLUMNS),
    )


def _read_candidates(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    missing = {"canonical_team", "sportmonks_team_id", "sportmonks_team_name", "confidence_score"} - set(frame.columns)
    if missing:
        raise ValueError(f"candidate file is missing columns: {sorted(missing)}")
    if "is_national_team" not in frame.columns:
        frame["is_national_team"] = False
    if "needs_manual_review" not in frame.columns:
        frame["needs_manual_review"] = True
    return frame


def _read_manual_mapping(path: str | Path | None) -> pd.DataFrame:
    columns = ["canonical_team", "sportmonks_team_id", "sportmonks_team_name", "country_name", "mapping_status", "notes"]
    if path is None or not Path(path).exists():
        return pd.DataFrame(columns=columns)
    frame = pd.read_csv(path)
    for column in columns:
        if column not in frame.columns:
            frame[column] = pd.NA
    return frame[columns]


def _manual_row(manual: pd.DataFrame, team: str) -> dict[str, Any] | None:
    if manual.empty:
        return None
    rows = manual[manual["canonical_team"].astype(str).eq(team)].copy()
    if rows.empty:
        return None
    rows["mapping_status"] = rows["mapping_status"].fillna("manual").astype(str).str.casefold()
    rows = rows[rows["mapping_status"].isin(MANUAL_ACCEPT_STATUSES)]
    rows = rows[rows["sportmonks_team_id"].notna() & rows["sportmonks_team_id"].astype(str).str.strip().ne("")]
    if rows.empty:
        return None
    return rows.iloc[0].to_dict()


def _auto_accepted(candidates: pd.DataFrame) -> dict[str, Any] | None:
    if candidates.empty:
        return None
    clean = candidates.copy()
    clean["confidence_score"] = pd.to_numeric(clean["confidence_score"], errors="coerce").fillna(0.0)
    clean["is_national_team"] = clean["is_national_team"].map(_bool_value)
    clean["needs_manual_review"] = clean["needs_manual_review"].map(_bool_value)
    eligible = clean[
        clean["sportmonks_team_id"].notna()
        & clean["confidence_score"].ge(0.95)
        & clean["is_national_team"]
        & ~clean["needs_manual_review"]
    ].copy()
    if len(eligible) != 1:
        return None
    return eligible.iloc[0].to_dict()


def _best_candidate(candidates: pd.DataFrame) -> dict[str, Any] | None:
    if candidates.empty:
        return None
    clean = candidates.copy()
    clean["confidence_score"] = pd.to_numeric(clean["confidence_score"], errors="coerce").fillna(0.0)
    clean = clean.sort_values("confidence_score", ascending=False)
    return clean.iloc[0].to_dict()


def _bool_value(value: Any) -> bool:
    if value is None or pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "1", "yes", "y"}
    return bool(value)


def _id_text(value: Any) -> str | Any:
    if value is None or pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for mapping resolution."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", default=str(data_dir("processed", "sportmonks_national_team_mapping_candidates.csv")))
    parser.add_argument("--manual-mapping", default=str(data_dir("raw", "sportmonks", "sportmonks_national_team_mapping.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_national_team_mapping_resolved.csv")))
    parser.add_argument("--unmapped-output", default=str(data_dir("processed", "sportmonks_unmapped_wc_teams.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Resolve Sportmonks team mapping candidates."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        resolved, unmapped = resolve_team_mapping(args.candidates, args.manual_mapping)
        write_csv_artifact(
            resolved,
            args.output,
            artifact_type="sportmonks_national_team_mapping_resolved",
            source_paths=[args.candidates, args.manual_mapping],
            params={"manual_mapping": args.manual_mapping},
            overwrite=True,
        )
        write_csv_artifact(
            unmapped,
            args.unmapped_output,
            artifact_type="sportmonks_unmapped_wc_teams",
            source_paths=[args.output],
            params={},
            overwrite=True,
        )
        accepted = int(resolved["mapping_status"].astype(str).eq("accepted").sum()) if not resolved.empty else 0
        print(f"wrote resolved Sportmonks national-team mapping to {Path(args.output).resolve()}")
        print(f"accepted mappings: {accepted}")
        print(f"unmapped/manual-review teams: {len(unmapped)}")

    run_script("wc26.resolve_sportmonks_team_mapping", _run)


if __name__ == "__main__":
    main()
