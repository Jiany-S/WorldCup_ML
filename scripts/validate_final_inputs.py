"""Validate final report-mode inputs before expensive prediction runs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.simulation.posterior import ensure_fixture_ids
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


REAL_FIXTURE_REQUIRED_MESSAGE = (
    "Credible final predictions require a real fixture_prediction_input.csv. "
    "Placeholder fixtures are only for smoke testing."
)
MATCH_REQUIRED_COLUMNS = {"date", "team_a", "team_b", "goals_a", "goals_b"}
FIXTURE_REQUIRED_COLUMNS = {"stage", "team_a", "team_b"}
TEMPLATE_MARKERS = ("example_", "example ", "placeholder_", "template")


def _section(config: dict[str, Any], name: str) -> dict[str, Any]:
    return dict(config.get(name, {}))


def _resolve_repo_path(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    return (ROOT / candidate).resolve()


def _input_paths(args: argparse.Namespace, config: dict[str, Any]) -> tuple[Path, Path]:
    inputs = _section(config, "inputs")
    match_path = _resolve_repo_path(args.matches or inputs.get("match_features", "data/processed/match_features.csv"))
    fixture_path = _resolve_repo_path(
        args.fixtures or inputs.get("fixture_prediction_input", "data/processed/fixture_prediction_input.csv")
    )
    return match_path, fixture_path


def validate_match_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Validate minimum match-feature columns for final model fitting."""
    missing = MATCH_REQUIRED_COLUMNS - set(matches.columns)
    if missing:
        raise ValueError(f"Missing match feature columns: {sorted(missing)}")
    out = matches.copy()
    out["date"] = pd.to_datetime(out["date"], errors="raise")
    out["goals_a"] = pd.to_numeric(out["goals_a"], errors="raise")
    out["goals_b"] = pd.to_numeric(out["goals_b"], errors="raise")
    scored = out.dropna(subset=["goals_a", "goals_b"])
    if scored.empty:
        raise ValueError("match_features.csv must contain at least one scored match")
    return out


def _looks_like_placeholder(fixtures: pd.DataFrame, fixture_path: Path) -> bool:
    path_text = fixture_path.as_posix().lower()
    if "/data/templates/" in path_text or fixture_path.name.endswith("_template.csv"):
        return True
    text_cols = [col for col in ["fixture_id", "team_a", "team_b", "venue"] if col in fixtures.columns]
    if not text_cols:
        return False
    values = fixtures[text_cols].astype(str).stack().str.lower()
    return values.str.contains("|".join(TEMPLATE_MARKERS), regex=True).any()


def validate_fixture_prediction_input(fixtures: pd.DataFrame, fixture_path: Path) -> pd.DataFrame:
    """Validate final fixture inputs and return fixture rows with stable IDs."""
    missing = FIXTURE_REQUIRED_COLUMNS - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture prediction input columns: {sorted(missing)}")
    if _looks_like_placeholder(fixtures, fixture_path):
        raise ValueError(f"{REAL_FIXTURE_REQUIRED_MESSAGE} The fixture input appears to be a template or placeholder file.")
    out = fixtures.copy()
    if "neutral_site" not in out.columns:
        out["neutral_site"] = True
    group_stage = out["stage"].astype(str).str.lower().eq("group")
    if group_stage.any() and "group" not in out.columns:
        raise ValueError("Fixture prediction input must include `group` for group-stage rows")
    if "group" in out.columns and group_stage.any() and out.loc[group_stage, "group"].isna().any():
        raise ValueError("Group-stage fixture rows must have non-missing `group` values")
    return ensure_fixture_ids(out)


def validate_final_inputs(config_path: str | Path, matches: str | Path | None = None, fixtures: str | Path | None = None) -> dict[str, Any]:
    """Validate configured final inputs and return a summary dictionary."""
    config = load_yaml_config(config_path)
    args = argparse.Namespace(matches=matches, fixtures=fixtures)
    match_path, fixture_path = _input_paths(args, config)
    if not match_path.exists():
        raise FileNotFoundError(f"Missing match features file: {match_path}")
    if not fixture_path.exists():
        raise FileNotFoundError(f"{REAL_FIXTURE_REQUIRED_MESSAGE} Missing fixture prediction input: {fixture_path}")

    match_features = validate_match_features(load_csv_frame(match_path, parse_dates=["date"]))
    fixture_input = validate_fixture_prediction_input(load_csv_frame(fixture_path), fixture_path)
    return {
        "match_features_path": str(match_path),
        "fixture_prediction_input_path": str(fixture_path),
        "match_rows": int(len(match_features)),
        "fixture_rows": int(len(fixture_input)),
        "fixture_ids_ready": True,
        "neutral_site_present_or_defaulted": True,
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for final input validation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report.yaml"))
    parser.add_argument("--matches", default=None, help="Optional match_features.csv override.")
    parser.add_argument("--fixtures", default=None, help="Optional fixture_prediction_input.csv override.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Validate final inputs and print a short success summary."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        summary = validate_final_inputs(args.config, matches=args.matches, fixtures=args.fixtures)
        print("final input validation passed")
        print(f"match_features: {summary['match_rows']} rows ({summary['match_features_path']})")
        print(f"fixture_prediction_input: {summary['fixture_rows']} rows ({summary['fixture_prediction_input_path']})")
        print("fixture IDs: ready")

    run_script("wc26.validate_final_inputs", _run)


if __name__ == "__main__":
    main()
