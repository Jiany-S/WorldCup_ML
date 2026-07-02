"""Create an optional Sportmonks-enriched fixture input without overwriting the base file."""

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

MERGE_EXCLUDE_COLUMNS = {"date", "team_id", "team_name", "source"}


def merge_sportmonks_features(
    rolling_features: str | Path,
    fixture_input: str | Path,
    *,
    team_mapping: str | Path | None = None,
    allow_exact_name_fallback: bool = False,
    as_of_date: str = "2026-06-10",
) -> pd.DataFrame:
    """Merge latest pre-cutoff Sportmonks rolling rows onto fixtures by mapping ID or explicit name fallback."""
    fixtures = pd.read_csv(fixture_input)
    rolling = pd.read_csv(rolling_features) if Path(rolling_features).exists() else pd.DataFrame()
    enriched = fixtures.copy()
    mapping = _load_mapping(team_mapping)
    enriched = _attach_mapping_columns(enriched, mapping)
    if rolling.empty:
        return _attach_empty_coverage(enriched)

    rolling = rolling.copy()
    rolling["date"] = pd.to_datetime(rolling["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date)
    rolling = rolling[rolling["date"].notna() & (rolling["date"] <= cutoff)].copy()
    if rolling.empty:
        return _attach_empty_coverage(enriched)
    rolling["team_id"] = rolling["team_id"].astype("string")
    rolling["merge_team_name"] = rolling["team_name"].map(_match_key)
    latest_by_name = rolling.sort_values(["merge_team_name", "date"]).groupby("merge_team_name", as_index=False).tail(1)
    latest_by_id = rolling.sort_values(["team_id", "date"]).groupby("team_id", as_index=False).tail(1)

    for side_col, side_prefix in (("team_a", "team_a"), ("team_b", "team_b")):
        if mapping.empty:
            if not allow_exact_name_fallback:
                continue
            enriched["merge_team_name"] = enriched[side_col].map(_match_key)
            side = latest_by_name.rename(columns={col: f"sportmonks_{side_prefix}_{col}" for col in latest_by_name.columns if col not in {"merge_team_name"}})
            enriched = enriched.merge(side, on="merge_team_name", how="left")
            enriched = enriched.drop(columns=["merge_team_name"])
        else:
            merge_id = f"sportmonks_{side_prefix}_id"
            enriched[merge_id] = enriched[merge_id].astype("string")
            side = latest_by_id.rename(columns={col: f"sportmonks_{side_prefix}_{col}" for col in latest_by_id.columns if col != "team_id"})
            enriched = enriched.merge(side, left_on=merge_id, right_on="team_id", how="left")
            enriched = enriched.drop(columns=["team_id"])
        coverage_col = f"sportmonks_{side_prefix}_coverage_score"
        source_col = f"sportmonks_{side_prefix}_source"
        if f"sportmonks_{side_prefix}_sportmonks_coverage_score" in enriched.columns:
            enriched[coverage_col] = pd.to_numeric(
                enriched[f"sportmonks_{side_prefix}_sportmonks_coverage_score"], errors="coerce"
            ).fillna(0.0)
        else:
            enriched[coverage_col] = 0.0
        enriched[source_col] = enriched[f"sportmonks_{side_prefix}_source"].fillna("missing") if f"sportmonks_{side_prefix}_source" in enriched.columns else "missing"
    return _attach_empty_coverage(enriched)


def _attach_empty_coverage(enriched: pd.DataFrame) -> pd.DataFrame:
    for side in ("team_a", "team_b"):
        coverage_col = f"sportmonks_{side}_coverage_score"
        source_col = f"sportmonks_{side}_source"
        if coverage_col not in enriched.columns:
            enriched[coverage_col] = 0.0
        else:
            enriched[coverage_col] = pd.to_numeric(enriched[coverage_col], errors="coerce").fillna(0.0)
        if source_col not in enriched.columns:
            enriched[source_col] = "missing"
        else:
            enriched[source_col] = enriched[source_col].fillna("missing")
        if f"sportmonks_{side}_mapping_status" not in enriched.columns:
            enriched[f"sportmonks_{side}_mapping_status"] = "unmapped"
        if f"sportmonks_{side}_id" not in enriched.columns:
            enriched[f"sportmonks_{side}_id"] = pd.NA
    return enriched


def _load_mapping(path: str | Path | None) -> pd.DataFrame:
    if path is None or not Path(path).exists():
        return pd.DataFrame()
    mapping = pd.read_csv(path)
    required = {"canonical_team", "sportmonks_team_id", "mapping_status"}
    missing = required - set(mapping.columns)
    if missing:
        raise ValueError(f"Sportmonks team mapping is missing columns: {sorted(missing)}")
    if "sportmonks_team_name" not in mapping.columns:
        mapping["sportmonks_team_name"] = pd.NA
    mapping = mapping.copy()
    mapping["mapping_status"] = mapping["mapping_status"].fillna("unmapped").astype(str)
    mapping = mapping[mapping["mapping_status"].str.casefold().eq("accepted")].copy()
    mapping["sportmonks_team_id"] = mapping["sportmonks_team_id"].map(_id_text).astype("string")
    mapping["merge_team_name"] = mapping["canonical_team"].map(_match_key)
    return mapping


def _attach_mapping_columns(fixtures: pd.DataFrame, mapping: pd.DataFrame) -> pd.DataFrame:
    enriched = fixtures.copy()
    for side_col, side_prefix in (("team_a", "team_a"), ("team_b", "team_b")):
        if mapping.empty:
            enriched[f"sportmonks_{side_prefix}_mapping_status"] = "unmapped"
            enriched[f"sportmonks_{side_prefix}_id"] = pd.NA
            continue
        side_map = mapping[[
            "merge_team_name",
            "sportmonks_team_id",
            "sportmonks_team_name",
            "mapping_status",
        ]].rename(
            columns={
                "sportmonks_team_id": f"sportmonks_{side_prefix}_id",
                "sportmonks_team_name": f"sportmonks_{side_prefix}_mapped_name",
                "mapping_status": f"sportmonks_{side_prefix}_mapping_status",
            }
        )
        enriched["merge_team_name"] = enriched[side_col].map(_match_key)
        enriched = enriched.merge(side_map, on="merge_team_name", how="left")
        enriched = enriched.drop(columns=["merge_team_name"])
        enriched[f"sportmonks_{side_prefix}_mapping_status"] = enriched[f"sportmonks_{side_prefix}_mapping_status"].fillna("unmapped")
    return enriched


def _match_key(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).casefold().strip().split())


def _id_text(value: object) -> object:
    if value is None or pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for optional Sportmonks feature merging."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_team_rolling_features.csv")))
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_enriched.csv")))
    parser.add_argument("--team-mapping", default=None)
    parser.add_argument("--allow-exact-name-fallback", action="store_true")
    parser.add_argument("--as-of-date", default="2026-06-10")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write an optional Sportmonks-enriched fixture input."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        enriched = merge_sportmonks_features(
            args.rolling_features,
            args.fixture_input,
            team_mapping=args.team_mapping,
            allow_exact_name_fallback=args.allow_exact_name_fallback,
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            enriched,
            args.output,
            artifact_type="fixture_prediction_input_sportmonks_enriched",
            source_paths=[args.rolling_features, args.fixture_input],
            params={
                "as_of_date": args.as_of_date,
                "team_mapping": args.team_mapping,
                "allow_exact_name_fallback": args.allow_exact_name_fallback,
                "merge_key": "sportmonks_team_id" if args.team_mapping else "exact_team_name" if args.allow_exact_name_fallback else "none",
            },
            overwrite=True,
        )
        print(f"wrote Sportmonks-enriched fixture input to {Path(args.output).resolve()}")
        print(f"rows: {len(enriched)}")
        print(f"base fixture input was not overwritten: {Path(args.fixture_input).resolve()}")

    run_script("wc26.merge_sportmonks_features", _run)


if __name__ == "__main__":
    main()
