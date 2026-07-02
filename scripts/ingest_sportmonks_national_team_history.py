"""Ingest accessible Sportmonks fixture history for resolved national-team IDs."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.ingest_sportmonks import INCLUDE_SETS, resolve_includes
from wc26.ingestion.providers.sportmonks_client import DEFAULT_BASE_URL, SportmonksClient
from wc26.ingestion.providers.sportmonks_transform import extract_records, transform_all
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import run_script

DEFAULT_TEAM_FIXTURE_ENDPOINT_PATTERNS = ["fixtures/between/{date_from}/{date_to}/{team_id}"]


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


def resolved_team_ids(mapping_path: str | Path) -> list[str]:
    """Return accepted Sportmonks team IDs from the resolved mapping file."""
    mapping = pd.read_csv(mapping_path)
    required = {"sportmonks_team_id", "mapping_status"}
    missing = required - set(mapping.columns)
    if missing:
        raise ValueError(f"mapping is missing columns: {sorted(missing)}")
    accepted = mapping[mapping["mapping_status"].astype(str).str.casefold().eq("accepted")].copy()
    ids = accepted["sportmonks_team_id"].dropna().map(_id_text).astype(str).str.strip()
    return sorted(ids[ids.ne("")].unique())


def ingest_national_team_history(
    team_ids: list[str],
    client: SportmonksClient,
    *,
    date_from: str,
    date_to: str,
    includes: list[str],
    endpoint_patterns: list[str] | None = None,
    max_calls: int = 300,
) -> dict[str, pd.DataFrame]:
    """Fetch and normalize bounded national-team fixture history."""
    patterns = endpoint_patterns or DEFAULT_TEAM_FIXTURE_ENDPOINT_PATTERNS
    pages: list[dict[str, Any]] = []
    calls = 0
    for team_id in team_ids:
        for pattern in patterns:
            if calls >= max_calls:
                break
            endpoint = pattern.format(team_id=team_id, date_from=date_from, date_to=date_to)
            calls += 1
            pages.extend(client.get(endpoint, params={}, includes=includes, entity="fixtures", paginate=True))
        if calls >= max_calls:
            break
    records = extract_records(pages)
    records = _deduplicate_records(records)
    return transform_all(records)


def _deduplicate_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for record in records:
        fixture_id = record.get("id")
        key = str(fixture_id) if fixture_id is not None else repr(sorted(record.items()))
        if key in seen:
            continue
        seen.add(key)
        out.append(record)
    return out


def _id_text(value: Any) -> str:
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def endpoint_patterns_from_config(config: dict[str, Any]) -> list[str]:
    """Return configured history endpoint patterns or conservative defaults."""
    section = config.get("national_team_history", {})
    patterns = section.get("endpoint_patterns") if isinstance(section, dict) else None
    if patterns:
        return [str(pattern) for pattern in patterns]
    return list(DEFAULT_TEAM_FIXTURE_ENDPOINT_PATTERNS)


def _output_paths(interim_dir: str | Path, processed_dir: str | Path, prefix: str) -> dict[str, Path]:
    interim = Path(interim_dir)
    processed = Path(processed_dir)
    return {
        "fixtures": interim / f"{prefix}_fixtures.csv",
        "fixture_statistics": interim / f"{prefix}_fixture_statistics.csv",
        "lineups": interim / f"{prefix}_lineups.csv",
        "xg_team": interim / f"{prefix}_xg_team.csv",
        "xg_player": interim / f"{prefix}_xg_player.csv",
        "pressure": interim / f"{prefix}_pressure.csv",
        "coverage": processed / f"{prefix}_provider_coverage.csv",
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for national-team fixture history ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", default=str(data_dir("processed", "sportmonks_national_team_mapping_resolved.csv")))
    parser.add_argument("--config", default=str(config_dir("providers", "sportmonks.yaml")))
    parser.add_argument("--api-token-env", default=None)
    parser.add_argument("--date-from", default="2022-01-01")
    parser.add_argument("--date-to", default="2026-06-10")
    parser.add_argument("--include-set", choices=sorted(INCLUDE_SETS), default="all_non_betting")
    parser.add_argument("--include", default=None)
    parser.add_argument("--no-includes", action="store_true")
    parser.add_argument("--output-prefix", default="sportmonks_national")
    parser.add_argument("--raw-output-dir", default=None)
    parser.add_argument("--no-raw", action="store_true")
    parser.add_argument("--max-calls", type=int, default=300)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run bounded Sportmonks national-team history ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = _load_config(args.config)
        token_env = args.api_token_env or str(config.get("api_token_env") or "SPORTMONKS_API_TOKEN")
        _load_env_key_from_dotenv(token_env)
        ids = resolved_team_ids(args.mapping)
        includes = resolve_includes(args, config)
        client = SportmonksClient(
            api_token_env=token_env,
            base_url=str(config.get("base_url") or DEFAULT_BASE_URL),
            raw_output_dir=None if args.no_raw else args.raw_output_dir,
            usage_log_path=Path(config.get("processed_output_dir", data_dir("processed"))) / "sportmonks_api_usage_log.csv",
        )
        client.token()
        outputs = ingest_national_team_history(
            ids,
            client,
            date_from=args.date_from,
            date_to=args.date_to,
            includes=includes,
            endpoint_patterns=endpoint_patterns_from_config(config),
            max_calls=args.max_calls,
        )
        paths = _output_paths(
            config.get("interim_output_dir", data_dir("interim")),
            config.get("processed_output_dir", data_dir("processed")),
            args.output_prefix,
        )
        for key, frame in outputs.items():
            write_csv_artifact(
                frame,
                paths[key],
                artifact_type=f"{args.output_prefix}_{key}",
                source_paths=[args.mapping],
                config_path=args.config,
                params={
                    "date_from": args.date_from,
                    "date_to": args.date_to,
                    "include_set": args.include_set,
                    "max_calls": args.max_calls,
                    "raw_written": not args.no_raw and bool(args.raw_output_dir),
                },
                overwrite=True,
            )
            print(f"wrote {key}: {len(frame)} rows -> {paths[key].resolve()}")
        print(f"resolved national team IDs requested: {len(ids)}")

    run_script("wc26.ingest_sportmonks_national_team_history", _run)


if __name__ == "__main__":
    main()
