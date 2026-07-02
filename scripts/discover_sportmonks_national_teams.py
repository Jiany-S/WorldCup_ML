"""Discover Sportmonks national-team mapping candidates for WC fixture teams."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.providers.sportmonks_client import DEFAULT_BASE_URL, SportmonksClient
from wc26.ingestion.providers.sportmonks_transform import extract_records
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import run_script

CANDIDATE_COLUMNS = [
    "canonical_team",
    "sportmonks_team_id",
    "sportmonks_team_name",
    "country_id",
    "country_name",
    "team_type",
    "is_national_team",
    "confidence_score",
    "match_reason",
    "endpoint_used",
    "needs_manual_review",
]

COVERAGE_COLUMNS = [
    "canonical_team",
    "candidate_count",
    "auto_acceptable_candidates",
    "needs_manual_review",
    "best_confidence_score",
    "notes",
]

DEFAULT_ENDPOINT_PATTERNS = ["teams/search/{query}"]
CLUB_MARKERS = ("club", "fc", "u21", "u20", "u19", "u18", "u17", "women")


def _load_config(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_env_key_from_dotenv(env_key: str, dotenv_path: str | Path = ROOT / ".env") -> bool:
    """Load one local env key without printing or returning its value."""
    if os.getenv(env_key):
        return False
    path = Path(dotenv_path)
    if not path.exists():
        return False
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, value = text.split("=", 1)
            if key.strip() != env_key:
                continue
            value = value.strip().strip('"').strip("'")
            if value:
                os.environ[env_key] = value
                return True
    return False


def fixture_teams(fixture_input: str | Path) -> list[str]:
    """Return sorted unique team names from team_a/team_b fixture columns."""
    fixtures = pd.read_csv(fixture_input)
    missing = {"team_a", "team_b"} - set(fixtures.columns)
    if missing:
        raise ValueError(f"fixture input is missing columns: {sorted(missing)}")
    teams = pd.concat([fixtures["team_a"], fixtures["team_b"]], ignore_index=True)
    return sorted(team for team in teams.dropna().astype(str).str.strip().unique() if team)


def discover_candidates_for_teams(
    teams: list[str],
    client: SportmonksClient,
    *,
    endpoint_patterns: list[str] | None = None,
    max_calls: int = 100,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Query bounded team-search endpoints and return candidates plus coverage rows."""
    patterns = endpoint_patterns or DEFAULT_ENDPOINT_PATTERNS
    rows: list[dict[str, Any]] = []
    coverage_rows: list[dict[str, Any]] = []
    calls = 0
    for canonical_team in teams:
        team_rows: list[dict[str, Any]] = []
        for pattern in patterns:
            if calls >= max_calls:
                break
            endpoint = pattern.format(query=quote(canonical_team), team=quote(canonical_team))
            calls += 1
            pages = client.get(endpoint, params={}, includes=None, entity="teams", paginate=False)
            records = extract_records(pages)
            for record in records:
                candidate = candidate_from_record(canonical_team, record, endpoint)
                team_rows.append(candidate)
        if not team_rows:
            team_rows.append(_empty_candidate(canonical_team))
        rows.extend(team_rows)
        best = max((float(row["confidence_score"]) for row in team_rows), default=0.0)
        auto = [
            row for row in team_rows
            if float(row["confidence_score"]) >= 0.95
            and bool(row["is_national_team"])
            and not bool(row["needs_manual_review"])
        ]
        coverage_rows.append(
            {
                "canonical_team": canonical_team,
                "candidate_count": int(sum(pd.notna(row["sportmonks_team_id"]) for row in team_rows)),
                "auto_acceptable_candidates": len(auto),
                "needs_manual_review": len(auto) != 1,
                "best_confidence_score": round(best, 4),
                "notes": "exact national candidate" if len(auto) == 1 else "manual review required",
            }
        )
    return pd.DataFrame(rows, columns=CANDIDATE_COLUMNS), pd.DataFrame(coverage_rows, columns=COVERAGE_COLUMNS)


def candidate_from_record(canonical_team: str, record: dict[str, Any], endpoint_used: str) -> dict[str, Any]:
    """Convert one Sportmonks team record into a scored mapping candidate."""
    country = _dict_value(record.get("country"))
    sportmonks_name = record.get("name") or record.get("display_name") or record.get("official_name") or ""
    country_name = country.get("name") or record.get("country_name")
    country_id = record.get("country_id") or country.get("id")
    team_type = record.get("type") or record.get("team_type") or _dict_value(record.get("type")).get("name")
    is_national = _is_national_team(record, canonical_team, sportmonks_name, country_name, team_type)
    confidence, reason = _confidence(canonical_team, sportmonks_name, country_name, team_type, is_national)
    needs_review = not (confidence >= 0.95 and is_national)
    return {
        "canonical_team": canonical_team,
        "sportmonks_team_id": record.get("id"),
        "sportmonks_team_name": sportmonks_name,
        "country_id": country_id,
        "country_name": country_name,
        "team_type": team_type,
        "is_national_team": bool(is_national),
        "confidence_score": round(float(confidence), 4),
        "match_reason": reason,
        "endpoint_used": endpoint_used,
        "needs_manual_review": bool(needs_review),
    }


def _empty_candidate(canonical_team: str) -> dict[str, Any]:
    return {
        "canonical_team": canonical_team,
        "sportmonks_team_id": pd.NA,
        "sportmonks_team_name": pd.NA,
        "country_id": pd.NA,
        "country_name": pd.NA,
        "team_type": pd.NA,
        "is_national_team": False,
        "confidence_score": 0.0,
        "match_reason": "no_candidate",
        "endpoint_used": pd.NA,
        "needs_manual_review": True,
    }


def _dict_value(value: Any) -> dict[str, Any]:
    if isinstance(value, dict) and isinstance(value.get("data"), dict):
        return value["data"]
    return value if isinstance(value, dict) else {}


def _is_national_team(
    record: dict[str, Any],
    canonical_team: str,
    sportmonks_name: Any,
    country_name: Any,
    team_type: Any,
) -> bool:
    for key in ("national_team", "is_national_team", "is_national"):
        if key in record:
            return _bool_value(record.get(key))
    type_text = _norm(team_type)
    name_text = _norm(sportmonks_name)
    canonical_text = _norm(canonical_team)
    country_text = _norm(country_name)
    if "club" in type_text:
        return False
    if "national" in type_text or "national" in name_text:
        return True
    if canonical_text and name_text == canonical_text and country_text == canonical_text:
        return True
    if any(marker in f" {name_text} " for marker in CLUB_MARKERS):
        return False
    return False


def _confidence(
    canonical_team: str,
    sportmonks_name: Any,
    country_name: Any,
    team_type: Any,
    is_national: bool,
) -> tuple[float, str]:
    canonical_text = _norm(canonical_team)
    name_text = _norm(sportmonks_name)
    country_text = _norm(country_name)
    type_text = _norm(team_type)
    if not name_text:
        return 0.0, "missing_candidate_name"
    if "club" in type_text:
        return 0.0, "club_team_rejected"
    if name_text == canonical_text and is_national:
        return 1.0, "exact_name_national"
    if country_text == canonical_text and is_national:
        return 0.95, "exact_country_national"
    if name_text == canonical_text:
        return 0.85, "exact_name_unverified_national_status"
    if canonical_text and (canonical_text in name_text or name_text in canonical_text):
        return 0.65 if is_national else 0.45, "partial_name_match"
    return 0.2 if is_national else 0.05, "weak_match"


def _norm(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).casefold()).strip()


def _bool_value(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "1", "yes", "y"}
    return bool(value) and not pd.isna(value)


def endpoint_patterns_from_config(config: dict[str, Any]) -> list[str]:
    """Return configured endpoint patterns or conservative defaults."""
    section = config.get("national_team_discovery", {})
    patterns = section.get("endpoint_patterns") if isinstance(section, dict) else None
    if patterns:
        return [str(pattern) for pattern in patterns]
    return list(DEFAULT_ENDPOINT_PATTERNS)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for national-team discovery."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input.csv")))
    parser.add_argument("--config", default=str(config_dir("providers", "sportmonks.yaml")))
    parser.add_argument("--api-token-env", default=None)
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_national_team_mapping_candidates.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "sportmonks_national_team_coverage.csv")))
    parser.add_argument("--raw-output-dir", default=None)
    parser.add_argument("--no-raw", action="store_true")
    parser.add_argument("--max-calls", type=int, default=100)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run bounded Sportmonks national-team discovery."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = _load_config(args.config)
        token_env = args.api_token_env or str(config.get("api_token_env") or "SPORTMONKS_API_TOKEN")
        _load_env_key_from_dotenv(token_env)
        teams = fixture_teams(args.fixture_input)
        client = SportmonksClient(
            api_token_env=token_env,
            base_url=str(config.get("base_url") or DEFAULT_BASE_URL),
            raw_output_dir=None if args.no_raw else args.raw_output_dir,
            usage_log_path=Path(config.get("processed_output_dir", data_dir("processed"))) / "sportmonks_api_usage_log.csv",
        )
        client.token()
        candidates, coverage = discover_candidates_for_teams(
            teams,
            client,
            endpoint_patterns=endpoint_patterns_from_config(config),
            max_calls=args.max_calls,
        )
        write_csv_artifact(
            candidates,
            args.output,
            artifact_type="sportmonks_national_team_mapping_candidates",
            source_paths=[args.fixture_input],
            config_path=args.config,
            params={"as_of_date": args.as_of_date, "api_token_env": token_env, "max_calls": args.max_calls},
            overwrite=True,
        )
        write_csv_artifact(
            coverage,
            args.coverage_output,
            artifact_type="sportmonks_national_team_coverage",
            source_paths=[args.output],
            config_path=args.config,
            params={"as_of_date": args.as_of_date, "max_calls": args.max_calls},
            overwrite=True,
        )
        print(f"wrote national-team mapping candidates to {Path(args.output).resolve()}")
        print(f"teams searched: {len(teams)}")
        print(f"candidate rows: {len(candidates)}")
        print(f"manual review teams: {int(coverage['needs_manual_review'].sum()) if not coverage.empty else 0}")

    run_script("wc26.discover_sportmonks_national_teams", _run)


if __name__ == "__main__":
    main()
