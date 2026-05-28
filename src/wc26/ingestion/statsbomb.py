"""StatsBomb match-metadata ingestion."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns
from wc26.schemas.match import MatchRecord
from wc26.utils.parsing import parse_bool


def _read_json_file(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _iter_json_payloads(path: Path) -> Iterable[Any]:
    if path.is_file():
        yield _read_json_file(path)
        return

    if not path.exists():
        raise FileNotFoundError(f"StatsBomb input path not found: {path}")
    if not path.is_dir():
        raise ValueError(f"StatsBomb input path must be a JSON file or directory: {path}")

    json_files = sorted(path.rglob("*.json"))
    if not json_files:
        raise ValueError(f"StatsBomb input directory contains no JSON files: {path}")
    for json_file in json_files:
        yield _read_json_file(json_file)


def _iter_match_dicts(payload: Any) -> Iterable[Mapping[str, Any]]:
    if isinstance(payload, list):
        for item in payload:
            if not isinstance(item, Mapping):
                raise ValueError("StatsBomb match lists must contain JSON objects")
            yield item
        return

    if isinstance(payload, Mapping):
        if isinstance(payload.get("matches"), list):
            yield from _iter_match_dicts(payload["matches"])
            return
        yield payload
        return

    raise ValueError("StatsBomb JSON payload must be a match object, match list, or object with a matches list")


def _nested_text(match: Mapping[str, Any], key: str, nested_key: str) -> str | None:
    value = match.get(key)
    if isinstance(value, Mapping):
        nested_value = value.get(nested_key)
        return None if nested_value is None else str(nested_value)
    if value is None:
        return None
    return str(value)


def _extract_required(match: Mapping[str, Any], candidates: tuple[str, ...], label: str) -> Any:
    for candidate in candidates:
        if candidate in match and match[candidate] is not None:
            return match[candidate]
    raise ValueError(f"Missing StatsBomb match field: {label}")


def _canonical_row(
    match: Mapping[str, Any],
    *,
    source: str,
    neutral_site_default: bool,
) -> dict[str, Any]:
    match_date = _extract_required(match, ("match_date", "date", "match_datetime"), "match_date")
    competition = _nested_text(match, "competition", "competition_name") or match.get("competition_name")
    home_team = _nested_text(match, "home_team", "home_team_name") or match.get("home_team_name")
    away_team = _nested_text(match, "away_team", "away_team_name") or match.get("away_team_name")

    missing = [
        label
        for label, value in (
            ("competition.competition_name", competition),
            ("home_team.home_team_name", home_team),
            ("away_team.away_team_name", away_team),
        )
        if value is None
    ]
    if missing:
        raise ValueError(f"Missing StatsBomb match fields: {missing}")

    neutral_site = match.get("neutral_site", match.get("neutral_ground", neutral_site_default))
    stadium = _nested_text(match, "stadium", "name") or match.get("stadium_name")
    stage = _nested_text(match, "competition_stage", "name") or match.get("stage")
    match_id = match.get("match_id", match.get("id"))
    home_xg = match.get("home_xg")
    away_xg = match.get("away_xg")

    row = {
        "date": str(match_date)[:10],
        "competition": competition,
        "team_a": home_team,
        "team_b": away_team,
        "goals_a": _extract_required(match, ("home_score", "home_goals"), "home_score"),
        "goals_b": _extract_required(match, ("away_score", "away_goals"), "away_score"),
        "neutral_site": parse_bool(neutral_site),
        "venue": stadium,
        "stage": stage,
        "source": source,
        "source_match_id": None if match_id is None else str(match_id),
    }
    if home_xg is not None or away_xg is not None:
        row["xg_a"] = home_xg
        row["xg_b"] = away_xg
    return row


def load_statsbomb_open_data(
    path: str | Path,
    alias_map: Mapping[str, str] | None = None,
    source: str = "statsbomb_open_data",
    neutral_site_default: bool = True,
) -> pd.DataFrame:
    """Load StatsBomb match metadata JSON into canonical match columns.

    Supported Sprint 1 input is StatsBomb-style match metadata: a JSON object,
    a list of match objects, an object with a ``matches`` list, or a directory
    containing those JSON files. Raw event JSON is intentionally out of scope.
    """
    rows: list[dict[str, Any]] = []
    for payload in _iter_json_payloads(Path(path)):
        for match in _iter_match_dicts(payload):
            rows.append(_canonical_row(match, source=source, neutral_site_default=neutral_site_default))

    if not rows:
        raise ValueError("StatsBomb input did not contain any match records")

    normalized = normalize_team_columns(pd.DataFrame(rows), columns=("team_a", "team_b"), alias_map=alias_map)
    out = pd.DataFrame([MatchRecord(**row).model_dump() for row in normalized.to_dict(orient="records")])
    return out.sort_values("date").reset_index(drop=True)
