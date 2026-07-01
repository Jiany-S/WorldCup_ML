"""Ingest optional Sportmonks Football API data into normalized provider tables."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.providers.sportmonks_client import DEFAULT_BASE_URL, SportmonksClient
from wc26.ingestion.providers.sportmonks_transform import extract_records, transform_all
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import run_script

INCLUDE_SETS = {
    "base": [],
    "participants_scores_state": ["participants", "scores", "state"],
    "statistics": ["statistics"],
    "lineups": ["lineups"],
    "events": ["events"],
    "formations": ["formations"],
    "xg": ["xGFixture.type"],
    "pressure": ["pressure"],
    "all_non_betting": [
        "participants",
        "scores",
        "state",
        "lineups",
        "statistics",
        "events",
        "formations",
        "xGFixture.type",
        "pressure",
    ],
}
FORBIDDEN_INCLUDE_MARKERS = ("odds", "betting", "bookmaker", "market")


def _load_config(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_env_key_from_dotenv(env_key: str, dotenv_path: str | Path = ROOT / ".env") -> bool:
    """Load one environment key from a local .env file if it is not already set."""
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


def _csv_arg(values: list[str] | None) -> list[str]:
    if not values:
        return []
    out: list[str] = []
    for value in values:
        out.extend(part.strip() for part in str(value).split(",") if part.strip())
    return out


def _includes(config: dict[str, Any]) -> list[str]:
    include = config.get("include", {})
    fixtures = include.get("fixtures", []) if isinstance(include, dict) else []
    return [str(item) for item in fixtures]


def _parse_include_string(value: str | None) -> list[str] | None:
    if value is None:
        return None
    return [part.strip() for part in value.replace(",", ";").split(";") if part.strip()]


def _validate_includes(includes: list[str]) -> list[str]:
    forbidden = [item for item in includes if any(marker in item.lower() for marker in FORBIDDEN_INCLUDE_MARKERS)]
    if forbidden:
        raise ValueError(f"Forbidden Sportmonks betting/odds includes requested: {forbidden}")
    return includes


def resolve_includes(args: argparse.Namespace, config: dict[str, Any]) -> list[str]:
    """Resolve CLI include options into a safe non-betting include list."""
    custom = _parse_include_string(getattr(args, "include", None))
    if custom is not None:
        return _validate_includes(custom)
    if getattr(args, "no_includes", False):
        return []
    include_set = getattr(args, "include_set", None)
    if include_set:
        return _validate_includes(list(INCLUDE_SETS[include_set]))
    return _validate_includes(_includes(config))


def _planned_requests(args: argparse.Namespace, config: dict[str, Any]) -> list[tuple[str, dict[str, Any], str]]:
    requests: list[tuple[str, dict[str, Any], str]] = []
    fixture_ids = _csv_arg(args.fixture_ids)
    team_ids = _csv_arg(args.team_ids)
    league_ids = _csv_arg(args.league_id) or [str(item) for item in config.get("leagues", [])]
    season_ids = _csv_arg(args.season_id) or [str(item) for item in config.get("seasons", [])]
    date_from = args.date_from or (config.get("date_range", {}) or {}).get("start")
    date_to = args.date_to or (config.get("date_range", {}) or {}).get("end")

    for fixture_id in fixture_ids:
        requests.append((f"fixtures/{fixture_id}", {}, "fixtures"))
    if not fixture_ids:
        for season_id in season_ids:
            params: dict[str, Any] = {}
            if league_ids:
                params["filters"] = f"fixtureLeagues:{','.join(league_ids)}"
            requests.append((f"fixtures/seasons/{season_id}", params, "fixtures"))
        if date_from and date_to:
            params = {}
            if league_ids:
                params["filters"] = f"fixtureLeagues:{','.join(league_ids)}"
            requests.append((f"fixtures/between/{date_from}/{date_to}", params, "fixtures"))
        if not requests:
            requests.append(("fixtures", {}, "fixtures"))
    for team_id in team_ids:
        requests.append((f"teams/{team_id}", {}, "teams"))
    return requests


def _is_unscoped_broad_request(planned: list[tuple[str, dict[str, Any], str]]) -> bool:
    return len(planned) == 1 and planned[0][0] == "fixtures"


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
    """Build the CLI parser for Sportmonks ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("providers", "sportmonks.yaml")))
    parser.add_argument("--mode", choices=["trial", "historical", "worldcup"], default=None)
    parser.add_argument("--api-token-env", default=None)
    parser.add_argument("--league-id", action="append", default=None)
    parser.add_argument("--season-id", action="append", default=None)
    parser.add_argument("--date-from", default=None)
    parser.add_argument("--date-to", default=None)
    parser.add_argument("--fixture-ids", action="append", default=None)
    parser.add_argument("--team-ids", action="append", default=None)
    parser.add_argument("--no-includes", action="store_true", help="Request base endpoints without configured includes.")
    parser.add_argument("--include-set", choices=sorted(INCLUDE_SETS), default=None)
    parser.add_argument("--include", default=None, help="Custom semicolon- or comma-separated non-betting include string.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--raw-output-dir", default=None)
    parser.add_argument("--no-raw", action="store_true")
    parser.add_argument("--output-prefix", default="sportmonks")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run optional Sportmonks provider ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = _load_config(args.config)
        base_url = str(config.get("base_url") or DEFAULT_BASE_URL)
        token_env = args.api_token_env or str(config.get("api_token_env") or "SPORTMONKS_API_TOKEN")
        _load_env_key_from_dotenv(token_env)
        mode = args.mode or str(config.get("mode") or "trial")
        includes = resolve_includes(args, config)
        planned = _planned_requests(args, config)
        raw_dir = None if args.no_raw else args.raw_output_dir
        client = SportmonksClient(
            api_token_env=token_env,
            base_url=base_url,
            raw_output_dir=raw_dir,
            usage_log_path=Path(config.get("processed_output_dir", data_dir("processed"))) / "sportmonks_api_usage_log.csv",
        )

        print(f"Sportmonks mode: {mode}")
        print(f"planned requests: {len(planned)}")
        print(f"resolved include: {';'.join(includes) if includes else '<none>'}")
        endpoint_label = "dry-run endpoint" if args.dry_run else "planned endpoint"
        for endpoint, params, entity in planned:
            print(f"{endpoint_label}: entity={entity} url={client.planned_url(endpoint, params, includes)}")
        if args.dry_run:
            print("dry-run only; no API calls made")
            return
        if _is_unscoped_broad_request(planned):
            raise ValueError(
                "Refusing broad Sportmonks ingest without a scope. Provide --fixture-ids, --season-id, "
                "--date-from/--date-to, --league-id with a season/date range, or use --dry-run."
            )
        client.token()

        pages = []
        for endpoint, params, entity in planned:
            pages.extend(client.get(endpoint, params=params, includes=includes, entity=entity, paginate=True))
        records = extract_records(pages)
        outputs = transform_all(records)
        paths = _output_paths(
            config.get("interim_output_dir", data_dir("interim")),
            config.get("processed_output_dir", data_dir("processed")),
            args.output_prefix,
        )
        for key, frame in outputs.items():
            write_csv_artifact(
                frame,
                paths[key],
                artifact_type=f"sportmonks_{key}",
                source_paths=[],
                config_path=args.config,
                params={"mode": mode, "api_token_env": token_env, "raw_written": raw_dir is not None},
                overwrite=True,
            )
            print(f"wrote {key}: {len(frame)} rows -> {paths[key].resolve()}")

    run_script("wc26.ingest_sportmonks", _run)


if __name__ == "__main__":
    main()
