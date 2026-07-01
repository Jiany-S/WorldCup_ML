"""Probe accessible Sportmonks API response shapes with scoped low-call diagnostics."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

try:  # noqa: E402
    from scripts.ingest_sportmonks import (
        INCLUDE_SETS,
        _csv_arg,
        _is_unscoped_broad_request,
        _load_config,
        _load_env_key_from_dotenv,
        _planned_requests,
        _parse_include_string,
        _validate_includes,
    )
except ModuleNotFoundError:  # pragma: no cover - direct script execution fallback
    from ingest_sportmonks import (
        INCLUDE_SETS,
        _csv_arg,
        _is_unscoped_broad_request,
        _load_config,
        _load_env_key_from_dotenv,
        _planned_requests,
        _parse_include_string,
        _validate_includes,
    )
from wc26.ingestion.providers.sportmonks_client import DEFAULT_BASE_URL, SportmonksClient  # noqa: E402
from wc26.ingestion.providers.sportmonks_transform import (  # noqa: E402
    extract_records,
    include_presence_summary,
    nested_keys_seen,
    summarize_payload_shape,
    transform_all,
)
from wc26.utils.artifacts import write_csv_artifact  # noqa: E402
from wc26.utils.io import ensure_parent_dir  # noqa: E402
from wc26.utils.paths import config_dir, data_dir  # noqa: E402
from wc26.utils.script_runner import run_script  # noqa: E402

PROBE_INCLUDE_SETS = [
    "base",
    "participants_scores_state",
    "statistics",
    "lineups",
    "events",
    "formations",
    "xg",
    "pressure",
    "all_non_betting",
]
SEPARATE_ENDPOINT_PATTERNS = {
    "fixture_statistics_endpoint": "fixtures/{fixture_id}/statistics",
    "fixture_lineups_endpoint": "fixtures/{fixture_id}/lineups",
    "fixture_xg_endpoint": "fixtures/{fixture_id}/xg",
    "fixture_pressure_endpoint": "fixtures/{fixture_id}/pressure",
}

PROBE_COLUMNS = [
    "endpoint",
    "include_set",
    "include",
    "status",
    "fixtures_returned",
    "top_level_keys",
    "first_data_keys",
    "nested_include_keys_seen",
    "has_participants",
    "has_scores",
    "has_statistics",
    "has_lineups",
    "has_events",
    "has_xg",
    "has_pressure",
    "error_type",
    "error_message_redacted",
    "notes",
]

SHAPE_COLUMNS = [
    "probe_name",
    "endpoint",
    "include",
    "status",
    "records",
    "first_data_keys",
    "include_keys_seen",
    "statistics_shape",
    "lineups_shape",
    "xg_shape",
    "pressure_shape",
    "transform_supported",
    "notes",
]


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks API probing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("providers", "sportmonks.yaml")))
    parser.add_argument("--api-token-env", default=None)
    parser.add_argument("--date-from", default=None)
    parser.add_argument("--date-to", default=None)
    parser.add_argument("--fixture-ids", action="append", default=None)
    parser.add_argument("--season-id", action="append", default=None)
    parser.add_argument("--league-id", action="append", default=None)
    parser.add_argument("--team-ids", action="append", default=None)
    parser.add_argument("--sample-size", type=int, default=5)
    parser.add_argument("--max-calls", type=int, default=30)
    parser.add_argument("--raw-output-dir", default=str(data_dir("raw", "sportmonks_probe")))
    parser.add_argument("--no-raw", action="store_true")
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_api_probe_report.csv")))
    parser.add_argument("--json-summary", default=str(data_dir("processed", "sportmonks_api_probe_summary.json")))
    parser.add_argument("--shape-output", default=str(data_dir("processed", "sportmonks_response_shape_report.csv")))
    parser.add_argument("--include", default=None, help="Optional custom semicolon-separated include string to probe in addition to standard sets.")
    return parser


def run_probe(args: argparse.Namespace) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Run scoped Sportmonks probes and return report tables plus summary."""
    config = _load_config(args.config)
    token_env = args.api_token_env or str(config.get("api_token_env") or "SPORTMONKS_API_TOKEN")
    _load_env_key_from_dotenv(token_env)
    planned = _planned_requests(args, config)
    if _is_unscoped_broad_request(planned):
        raise ValueError(
            "Refusing broad Sportmonks probe without a scope. Provide --fixture-ids, --season-id, "
            "--date-from/--date-to, or --league-id with a season/date range."
        )
    raw_dir = None if args.no_raw else args.raw_output_dir
    client = SportmonksClient(
        api_token_env=token_env,
        base_url=str(config.get("base_url") or DEFAULT_BASE_URL),
        raw_output_dir=raw_dir,
        usage_log_path=Path(config.get("processed_output_dir", data_dir("processed"))) / "sportmonks_api_usage_log.csv",
    )
    client.token()

    calls = 0
    rows: list[dict[str, Any]] = []
    shape_rows: list[dict[str, Any]] = []

    seed_endpoint, seed_params, _ = planned[0]
    seed_pages, calls = _safe_get(client, seed_endpoint, seed_params, [], "base", calls, args.max_calls)
    seed_records = extract_records(seed_pages)
    fixture_ids = _fixture_sample(seed_records, _csv_arg(args.fixture_ids), args.sample_size)
    if not fixture_ids and seed_records:
        fixture_ids = [str(record.get("id")) for record in seed_records[: args.sample_size] if record.get("id") is not None]

    include_sets = [(name, list(INCLUDE_SETS[name])) for name in PROBE_INCLUDE_SETS]
    custom = _parse_include_string(args.include)
    if custom is not None:
        include_sets.append(("custom", _validate_includes(custom)))

    for include_set, includes in include_sets:
        if calls >= args.max_calls:
            break
        endpoints = [f"fixtures/{fixture_id}" for fixture_id in fixture_ids] or [seed_endpoint]
        for endpoint in endpoints:
            if calls >= args.max_calls:
                break
            pages, calls, error = _safe_get_with_error(
                client,
                endpoint,
                {},
                includes,
                include_set,
                calls,
                args.max_calls,
            )
            records = extract_records(pages)
            shape = summarize_payload_shape(pages)
            row = {
                "endpoint": endpoint,
                "include_set": include_set,
                "include": ";".join(includes),
                "status": "ok" if error is None else "error",
                "fixtures_returned": len(records),
                "top_level_keys": ";".join(shape["top_level_keys"]),
                "first_data_keys": ";".join(shape["first_data_keys"]),
                "nested_include_keys_seen": ";".join(shape["nested_include_keys_seen"]),
                **include_presence_summary(records),
                "error_type": type(error).__name__ if error else "",
                "error_message_redacted": _redact(str(error)) if error else "",
                "notes": _probe_notes(records, error),
            }
            rows.append(row)
            shape_rows.append(_shape_row(include_set, endpoint, includes, pages, records, error))

    for include_set, pattern in SEPARATE_ENDPOINT_PATTERNS.items():
        if calls >= args.max_calls or not fixture_ids:
            break
        endpoint = pattern.format(fixture_id=fixture_ids[0])
        pages, calls, error = _safe_get_with_error(client, endpoint, {}, [], include_set, calls, args.max_calls)
        records = extract_records(pages)
        shape = summarize_payload_shape(pages)
        rows.append(
            {
                "endpoint": endpoint,
                "include_set": include_set,
                "include": "",
                "status": "ok" if error is None else "error",
                "fixtures_returned": len(records),
                "top_level_keys": ";".join(shape["top_level_keys"]),
                "first_data_keys": ";".join(shape["first_data_keys"]),
                "nested_include_keys_seen": ";".join(shape["nested_include_keys_seen"]),
                **include_presence_summary(records),
                "error_type": type(error).__name__ if error else "",
                "error_message_redacted": _redact(str(error)) if error else "",
                "notes": _probe_notes(records, error),
            }
        )
        shape_rows.append(_shape_row(include_set, endpoint, [], pages, records, error))

    report = pd.DataFrame(rows, columns=PROBE_COLUMNS)
    shape_report = pd.DataFrame(shape_rows, columns=SHAPE_COLUMNS)
    summary = {
        "calls_made": calls,
        "max_calls": args.max_calls,
        "sample_fixture_ids": fixture_ids,
        "include_sets_with_data": _include_sets_with_data(report),
        "token_env": token_env,
        "raw_written": raw_dir is not None,
    }
    return report, shape_report, summary


def _safe_get(
    client: SportmonksClient,
    endpoint: str,
    params: dict[str, Any],
    includes: list[str],
    include_set: str,
    calls: int,
    max_calls: int,
) -> tuple[list[dict[str, Any]], int]:
    pages, calls, _ = _safe_get_with_error(client, endpoint, params, includes, include_set, calls, max_calls)
    return pages, calls


def _safe_get_with_error(
    client: SportmonksClient,
    endpoint: str,
    params: dict[str, Any],
    includes: list[str],
    include_set: str,
    calls: int,
    max_calls: int,
) -> tuple[list[dict[str, Any]], int, Exception | None]:
    if calls >= max_calls:
        return [], calls, RuntimeError("max calls reached")
    try:
        pages = client.get(endpoint, params=params, includes=includes, entity=f"probe_{include_set}", paginate=False)
        return pages, calls + 1, None
    except Exception as exc:
        return [], calls + 1, exc


def _fixture_sample(records: list[dict[str, Any]], explicit_ids: list[str], sample_size: int) -> list[str]:
    if explicit_ids:
        return explicit_ids[:sample_size]
    finished = []
    others = []
    for record in records:
        fixture_id = record.get("id")
        if fixture_id is None:
            continue
        state = str(record.get("state_name") or record.get("state_id") or record.get("state") or "").lower()
        target = finished if any(word in state for word in ("finished", "ft", "ended", "5")) else others
        target.append(str(fixture_id))
    return (finished + others)[:sample_size]


def _shape_row(
    probe_name: str,
    endpoint: str,
    includes: list[str],
    pages: list[dict[str, Any]],
    records: list[dict[str, Any]],
    error: Exception | None,
) -> dict[str, Any]:
    shape = summarize_payload_shape(pages)
    transform_supported = False
    notes = _probe_notes(records, error)
    if records:
        try:
            outputs = transform_all(records)
            transform_supported = any(len(outputs[key]) for key in ("fixture_statistics", "lineups", "xg_team", "xg_player", "pressure"))
        except Exception as exc:
            notes = f"transform error: {_redact(str(exc))}"
    return {
        "probe_name": probe_name,
        "endpoint": endpoint,
        "include": ";".join(includes),
        "status": "ok" if error is None else "error",
        "records": len(records),
        "first_data_keys": ";".join(shape["first_data_keys"]),
        "include_keys_seen": ";".join(nested_keys_seen(records)),
        "statistics_shape": _include_shape(records, "statistics"),
        "lineups_shape": _include_shape(records, "lineups"),
        "xg_shape": _include_shape(records, "xGFixture;xgFixture;xg_fixture;xg"),
        "pressure_shape": _include_shape(records, "pressure;pressureIndex"),
        "transform_supported": bool(transform_supported),
        "notes": notes,
    }


def _include_shape(records: list[dict[str, Any]], keys: str) -> str:
    key_list = [key.strip() for key in keys.split(";") if key.strip()]
    for record in records:
        for key in key_list:
            value = _case_value(record, key)
            if value is not None:
                if isinstance(value, dict):
                    data = value.get("data")
                    if isinstance(data, list):
                        return f"{key}:dict.data.list[{len(data)}]"
                    if isinstance(data, dict):
                        return f"{key}:dict.data.dict"
                    return f"{key}:dict"
                if isinstance(value, list):
                    return f"{key}:list[{len(value)}]"
                return f"{key}:{type(value).__name__}"
    return ""


def _case_value(mapping: dict[str, Any], key: str) -> Any:
    lowered = key.lower()
    for existing, value in mapping.items():
        if str(existing).lower() == lowered:
            return value
    return None


def _probe_notes(records: list[dict[str, Any]], error: Exception | None) -> str:
    if error is not None:
        message = str(error).lower()
        if "403" in message:
            return "subscription/add-on unavailable or token lacks access"
        if "404" in message:
            return "endpoint or fixture not available"
        return "probe request failed; see redacted error"
    if not records:
        return "API returned empty"
    presence = include_presence_summary(records)
    if any(presence.values()):
        return "include data present"
    return "base fixture data only or includes not returned"


def _include_sets_with_data(report: pd.DataFrame) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if report.empty:
        return out
    for column in ("has_participants", "has_scores", "has_statistics", "has_lineups", "has_events", "has_xg", "has_pressure"):
        names = report.loc[report[column].fillna(False).astype(bool), "include_set"].drop_duplicates().tolist()
        out[column] = names
    return out


def _redact(text: str) -> str:
    if not text:
        return ""
    redacted = text.replace("api_token", "[REDACTED_FIELD]")
    for key, value in os.environ.items():
        lowered = key.lower()
        if value and any(marker in lowered for marker in ("token", "secret", "key")):
            redacted = redacted.replace(value, "[REDACTED]")
    return redacted[:500]


def main(argv: list[str] | None = None) -> None:
    """Run the Sportmonks API probe."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        report, shape_report, summary = run_probe(args)
        write_csv_artifact(report, args.output, artifact_type="sportmonks_api_probe_report", source_paths=[], config_path=args.config, params={"max_calls": args.max_calls, "sample_size": args.sample_size}, overwrite=True)
        write_csv_artifact(shape_report, args.shape_output, artifact_type="sportmonks_response_shape_report", source_paths=[], config_path=args.config, params={"max_calls": args.max_calls, "sample_size": args.sample_size}, overwrite=True)
        ensure_parent_dir(args.json_summary)
        with Path(args.json_summary).open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, sort_keys=True)
            f.write("\n")
        print(f"wrote Sportmonks API probe report to {Path(args.output).resolve()}")
        print(f"probe rows: {len(report)}")
        print(f"wrote Sportmonks response shape report to {Path(args.shape_output).resolve()}")
        print(f"calls made: {summary['calls_made']} / {summary['max_calls']}")
        print(f"sample fixture ids: {', '.join(summary['sample_fixture_ids']) if summary['sample_fixture_ids'] else '<none>'}")

    run_script("wc26.probe_sportmonks_api", _run)


if __name__ == "__main__":
    main()
