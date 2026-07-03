"""Normalize Sportmonks Football API payloads into stable provider CSV schemas."""

from __future__ import annotations

from typing import Any

import pandas as pd

PROVIDER = "sportmonks"
FORBIDDEN_FIELD_MARKERS = ("odds", "betting", "bookmaker", "market")
ALLOWED_FORBIDDEN_AVAILABILITY_PREFIXES = ("has_",)

FIXTURE_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "date",
    "starting_at",
    "league_id",
    "season_id",
    "stage_id",
    "round_id",
    "group_id",
    "home_team_id",
    "away_team_id",
    "home_team_name",
    "away_team_name",
    "home_score",
    "away_score",
    "score_source",
    "score_status",
    "state_id",
    "state_name",
    "venue_id",
    "has_lineups",
    "has_statistics",
    "has_xg",
    "has_pressure",
]
STATISTICS_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "team_id",
    "team_name",
    "statistic_type_id",
    "statistic_name",
    "value",
    "period",
    "source",
]
LINEUP_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "team_id",
    "team_name",
    "player_id",
    "player_name",
    "position_id",
    "position_name",
    "jersey_number",
    "formation_position",
    "starter",
    "minutes_played",
]
XG_TEAM_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "team_id",
    "team_name",
    "xg",
    "xg_first_half",
    "xg_second_half",
    "source",
    "coverage_score",
]
XG_PLAYER_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "team_id",
    "team_name",
    "player_id",
    "player_name",
    "xg",
    "source",
    "coverage_score",
]
PRESSURE_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "minute",
    "team_id",
    "team_name",
    "pressure_value",
    "source",
]
COVERAGE_COLUMNS = [
    "entity",
    "rows",
    "fixtures_total",
    "fixtures_with_lineups",
    "fixtures_with_statistics",
    "fixtures_with_xg",
    "fixtures_with_pressure",
    "coverage_score",
    "notes",
]


def extract_records(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract fixture records from one or more Sportmonks page payloads."""
    records: list[dict[str, Any]] = []
    for page in pages:
        data = page.get("data", [])
        if isinstance(data, list):
            records.extend(item for item in data if isinstance(item, dict))
        elif isinstance(data, dict):
            records.append(data)
    return records


def ensure_no_forbidden_fields(payload: Any) -> None:
    """Reject payloads containing odds or betting fields."""
    found: set[str] = set()

    def walk(value: Any, path: str = "") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                lowered = str(key).lower()
                if _is_ignored_availability_flag(lowered):
                    continue
                if any(marker in lowered for marker in FORBIDDEN_FIELD_MARKERS):
                    found.add(path + str(key))
                walk(child, f"{path}{key}.")
        elif isinstance(value, list):
            for item in value:
                walk(item, path)

    walk(payload)
    if found:
        raise ValueError(f"Sportmonks payload contains forbidden odds/betting fields: {sorted(found)}")


def _is_ignored_availability_flag(key: str) -> bool:
    """Allow provider metadata flags such as has_odds without ingesting odds data."""
    return key.startswith(ALLOWED_FORBIDDEN_AVAILABILITY_PREFIXES) and any(
        marker in key for marker in FORBIDDEN_FIELD_MARKERS
    )


def transform_all(records: list[dict[str, Any]]) -> dict[str, pd.DataFrame]:
    """Transform fixture records into every supported Sportmonks provider table."""
    ensure_no_forbidden_fields(records)
    outputs = {
        "fixtures": fixtures_frame(records),
        "fixture_statistics": fixture_statistics_frame(records),
        "lineups": lineups_frame(records),
        "xg_team": xg_team_frame(records),
        "xg_player": xg_player_frame(records),
        "pressure": pressure_frame(records),
    }
    outputs["coverage"] = provider_coverage_frame(outputs)
    return outputs


def fixtures_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        participants = _list_value(fixture, "participants")
        home = _participant(participants, "home")
        away = _participant(participants, "away")
        score = _fixture_score(fixture, home.get("id"), away.get("id"))
        rows.append(
            {
                "provider": PROVIDER,
                "provider_fixture_id": fixture.get("id"),
                "date": _date_part(fixture.get("starting_at") or fixture.get("date")),
                "starting_at": fixture.get("starting_at"),
                "league_id": fixture.get("league_id"),
                "season_id": fixture.get("season_id"),
                "stage_id": fixture.get("stage_id"),
                "round_id": fixture.get("round_id"),
                "group_id": fixture.get("group_id"),
                "home_team_id": home.get("id"),
                "away_team_id": away.get("id"),
                "home_team_name": home.get("name"),
                "away_team_name": away.get("name"),
                "home_score": score["home_score"],
                "away_score": score["away_score"],
                "score_source": score["score_source"],
                "score_status": score["score_status"],
                "state_id": fixture.get("state_id") or _dict_value(fixture.get("state")).get("id"),
                "state_name": _dict_value(fixture.get("state")).get("name"),
                "venue_id": fixture.get("venue_id") or _dict_value(fixture.get("venue")).get("id"),
                "has_lineups": bool(_list_value(fixture, "lineups")),
                "has_statistics": bool(_list_value(fixture, "statistics")),
                "has_xg": bool(_xg_records(fixture) or _xg_player_records(fixture)),
                "has_pressure": bool(_pressure_records(fixture)),
            }
        )
    return pd.DataFrame(rows, columns=FIXTURE_COLUMNS)


def fixture_statistics_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        for stat in _list_value(fixture, "statistics"):
            team_id = _team_id(stat)
            stat_type = _first_dict(stat, "type", "statistic_type")
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "statistic_type_id": stat.get("type_id") or stat_type.get("id"),
                    "statistic_name": stat.get("name") or stat_type.get("name"),
                    "value": _value_field(stat),
                    "period": stat.get("period"),
                    "source": PROVIDER,
                }
            )
    return pd.DataFrame(rows, columns=STATISTICS_COLUMNS)


def lineups_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        for lineup in _list_value(fixture, "lineups"):
            player = _first_dict(lineup, "player")
            position = _first_dict(lineup, "position")
            details = _first_dict(lineup, "details")
            team_id = _team_id(lineup)
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "player_id": lineup.get("player_id") or player.get("id"),
                    "player_name": lineup.get("player_name") or player.get("display_name") or player.get("name"),
                    "position_id": lineup.get("position_id") or position.get("id"),
                    "position_name": lineup.get("position_name") or position.get("name"),
                    "jersey_number": lineup.get("jersey_number"),
                    "formation_position": lineup.get("formation_position"),
                    "starter": _starter_value(lineup),
                    "minutes_played": lineup.get("minutes_played") or details.get("minutes_played"),
                }
            )
    return pd.DataFrame(rows, columns=LINEUP_COLUMNS)


def xg_team_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        xg_rows = _xg_records(fixture)
        for item in xg_rows:
            if not _is_team_xg_record(item):
                continue
            team_id = _team_id(item)
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "xg": item.get("xg") or _value_field(item),
                    "xg_first_half": item.get("xg_first_half") or item.get("first_half"),
                    "xg_second_half": item.get("xg_second_half") or item.get("second_half"),
                    "source": "sportmonks",
                    "coverage_score": 1.0,
                }
            )
    return pd.DataFrame(rows, columns=XG_TEAM_COLUMNS)


def xg_player_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        for item in _xg_player_records(fixture):
            team_id = _team_id(item)
            player = _first_dict(item, "player")
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "player_id": item.get("player_id") or player.get("id"),
                    "player_name": item.get("player_name") or player.get("display_name") or player.get("name"),
                    "xg": item.get("xg") or _value_field(item),
                    "source": "sportmonks",
                    "coverage_score": 1.0,
                }
            )
    return pd.DataFrame(rows, columns=XG_PLAYER_COLUMNS)


def pressure_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        for item in _pressure_records(fixture):
            team_id = _team_id(item)
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "minute": item.get("minute"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "pressure_value": _pressure_value(item),
                    "source": "sportmonks",
                }
            )
    return pd.DataFrame(rows, columns=PRESSURE_COLUMNS)


def provider_coverage_frame(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    fixtures = outputs.get("fixtures", pd.DataFrame(columns=FIXTURE_COLUMNS))
    total = int(len(fixtures))
    with_lineups = int(fixtures["has_lineups"].sum()) if total and "has_lineups" in fixtures else 0
    with_statistics = int(fixtures["has_statistics"].sum()) if total and "has_statistics" in fixtures else 0
    with_xg = int(fixtures["has_xg"].sum()) if total and "has_xg" in fixtures else 0
    with_pressure = int(fixtures["has_pressure"].sum()) if total and "has_pressure" in fixtures else 0
    rows = []
    entity_map = {
        "fixtures": total,
        "fixture_statistics": len(outputs.get("fixture_statistics", [])),
        "lineups": len(outputs.get("lineups", [])),
        "xg_team": len(outputs.get("xg_team", [])),
        "xg_player": len(outputs.get("xg_player", [])),
        "pressure": len(outputs.get("pressure", [])),
    }
    for entity, rows_count in entity_map.items():
        if entity == "fixtures":
            score = 1.0 if total else 0.0
            notes = "fixtures returned" if total else "no fixtures returned"
        elif entity == "fixture_statistics":
            score = with_statistics / total if total else 0.0
            notes = "statistics available" if rows_count else "statistics unavailable or not included"
        elif entity == "lineups":
            score = with_lineups / total if total else 0.0
            notes = "lineups available" if rows_count else "lineups unavailable or not included"
        elif entity in {"xg_team", "xg_player"}:
            score = with_xg / total if total else 0.0
            notes = "xG available" if rows_count else "xG unavailable or subscription/add-on not enabled"
        else:
            score = with_pressure / total if total else 0.0
            notes = "pressure available" if rows_count else "pressure unavailable or subscription/add-on not enabled"
        rows.append(
            {
                "entity": entity,
                "rows": int(rows_count),
                "fixtures_total": total,
                "fixtures_with_lineups": with_lineups,
                "fixtures_with_statistics": with_statistics,
                "fixtures_with_xg": with_xg,
                "fixtures_with_pressure": with_pressure,
                "coverage_score": round(float(score), 4),
                "notes": notes,
            }
        )
    return pd.DataFrame(rows, columns=COVERAGE_COLUMNS)


def _dict_value(value: Any) -> dict[str, Any]:
    if isinstance(value, dict) and isinstance(value.get("data"), dict):
        return value["data"]
    return value if isinstance(value, dict) else {}


def _list_value(mapping: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = _case_insensitive_value(mapping, key)
    if isinstance(value, dict) and "data" in value:
        value = value.get("data")
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [value]
    return []


def _case_insensitive_value(mapping: dict[str, Any], key: str) -> Any:
    if key in mapping:
        return mapping[key]
    key_lower = key.lower()
    for existing_key, value in mapping.items():
        if str(existing_key).lower() == key_lower:
            return value
    return None


def _participant(participants: list[dict[str, Any]], location: str) -> dict[str, Any]:
    for participant in participants:
        meta = _dict_value(participant.get("meta"))
        if participant.get("location") == location or meta.get("location") == location:
            return participant
    return {}


def _team_lookup(fixture: dict[str, Any]) -> dict[Any, str]:
    return {participant.get("id"): participant.get("name") for participant in _list_value(fixture, "participants")}


def _fixture_score(fixture: dict[str, Any], home_id: Any, away_id: Any) -> dict[str, Any]:
    """Extract final/current regular-time home and away scores when Sportmonks provides them."""
    direct = _direct_score(fixture)
    if direct is not None:
        return direct

    scores = _list_value(fixture, "scores")
    candidates: list[dict[str, Any]] = []
    for item in scores:
        candidate = _score_candidate(item, home_id, away_id)
        if candidate is None:
            continue
        candidates.append(candidate)
    best = _fixture_score_from_candidates(candidates)
    if best is None:
        return {"home_score": pd.NA, "away_score": pd.NA, "score_source": "missing", "score_status": "missing"}
    return {
        "home_score": best["home_score"],
        "away_score": best["away_score"],
        "score_source": best["score_source"],
        "score_status": best["score_status"],
    }


def _direct_score(fixture: dict[str, Any]) -> dict[str, Any] | None:
    pairs = [
        ("home_score", "away_score"),
        ("localteam_score", "visitorteam_score"),
    ]
    for home_key, away_key in pairs:
        home = fixture.get(home_key)
        away = fixture.get(away_key)
        if _score_number(home) is not None and _score_number(away) is not None:
            return {
                "home_score": _score_number(home),
                "away_score": _score_number(away),
                "score_source": f"direct:{home_key}/{away_key}",
                "score_status": "direct",
            }
    scores = _dict_value(fixture.get("scores"))
    for home_key, away_key in pairs:
        home = scores.get(home_key)
        away = scores.get(away_key)
        if _score_number(home) is not None and _score_number(away) is not None:
            return {
                "home_score": _score_number(home),
                "away_score": _score_number(away),
                "score_source": f"scores:{home_key}/{away_key}",
                "score_status": "direct",
            }
    return None


def _score_candidate(item: dict[str, Any], home_id: Any, away_id: Any) -> dict[str, Any] | None:
    status = _score_status(item)
    priority = _score_priority(status)
    if priority <= 0:
        return None
    nested = _dict_value(item.get("score"))
    participant = str(nested.get("participant") or item.get("participant") or "").lower()
    participant_id = item.get("participant_id") or item.get("team_id") or _team_id(item)
    goals = _score_number(nested.get("goals") if nested else None)
    if goals is None:
        goals = _score_number(item.get("goals") or item.get("score") or item.get("value"))
    if goals is None:
        return None
    home_score = away_score = pd.NA
    if participant == "home" or _same_id(participant_id, home_id):
        home_score = goals
    elif participant == "away" or _same_id(participant_id, away_id):
        away_score = goals
    else:
        return None
    return {
        "home_score": home_score,
        "away_score": away_score,
        "score_source": "scores",
        "score_status": status,
        "_priority": priority,
    }


def _fixture_score_from_candidates(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    by_status: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        status = candidate["score_status"]
        current = by_status.setdefault(
            status,
            {
                "home_score": pd.NA,
                "away_score": pd.NA,
                "score_source": candidate["score_source"],
                "score_status": status,
                "_priority": candidate["_priority"],
            },
        )
        if not pd.isna(candidate["home_score"]):
            current["home_score"] = candidate["home_score"]
        if not pd.isna(candidate["away_score"]):
            current["away_score"] = candidate["away_score"]
    complete = [
        value for value in by_status.values()
        if not pd.isna(value["home_score"]) and not pd.isna(value["away_score"])
    ]
    if not complete:
        return None
    return sorted(complete, key=lambda value: value["_priority"], reverse=True)[0]


def _score_status(item: dict[str, Any]) -> str:
    type_info = _first_dict(item, "type", "score_type")
    raw = (
        item.get("description")
        or type_info.get("developer_name")
        or type_info.get("name")
        or type_info.get("code")
        or item.get("name")
        or ""
    )
    return str(raw).upper().replace(" ", "_")


def _score_priority(status: str) -> int:
    text = status.upper()
    if any(marker in text for marker in ("PEN", "SHOOTOUT")):
        return 1
    if any(marker in text for marker in ("CURRENT", "FT", "FULLTIME", "FULL_TIME", "REGULAR_TIME")):
        return 5
    if any(marker in text for marker in ("2ND_HALF", "SECOND_HALF", "2ND")):
        return 4
    if any(marker in text for marker in ("1ST_HALF", "FIRST_HALF")):
        return 2
    return 0


def _score_number(value: Any) -> float | None:
    parsed = pd.to_numeric(value, errors="coerce")
    return None if pd.isna(parsed) else float(parsed)


def _same_id(left: Any, right: Any) -> bool:
    if left is None or right is None or pd.isna(left) or pd.isna(right):
        return False
    return str(left).split(".")[0] == str(right).split(".")[0]


def _date_part(value: Any) -> Any:
    if value is None:
        return None
    return str(value)[:10]


def _starter_value(lineup: dict[str, Any]) -> bool:
    if "starter" in lineup:
        return bool(lineup.get("starter"))
    if "type_id" in lineup:
        return str(lineup.get("type_id")) == "11"
    return bool(lineup.get("formation_position"))


def _xg_records(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_values_for_keys(fixture, ("xGFixture", "xgFixture", "xg_fixture", "xG", "xg"))


def _xg_player_records(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_values_for_keys(fixture, ("xGPlayer", "xgPlayer", "xg_player"))


def _pressure_records(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_values_for_keys(fixture, ("pressure", "Pressure", "pressureIndex", "pressure_index"))


def _list_values_for_keys(mapping: dict[str, Any], keys: tuple[str, ...]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen_actual_keys: set[str] = set()
    actual_key_by_lower = {str(existing).lower(): str(existing) for existing in mapping}
    for key in keys:
        actual_key = actual_key_by_lower.get(key.lower())
        if actual_key is None or actual_key.lower() in seen_actual_keys:
            continue
        seen_actual_keys.add(actual_key.lower())
        records.extend(_list_value(mapping, actual_key))
    return records


def _pressure_value(item: dict[str, Any]) -> Any:
    for key in ("pressure_value", "value", "pressure", "score", "rating", "percentage", "percent"):
        value = item.get(key)
        if value is not None:
            return value
    data = item.get("data")
    if isinstance(data, dict):
        return _pressure_value(data)
    return None


def _first_dict(mapping: dict[str, Any], *keys: str) -> dict[str, Any]:
    for key in keys:
        value = _case_insensitive_value(mapping, key)
        if isinstance(value, dict):
            if isinstance(value.get("data"), dict):
                return value["data"]
            return value
    return {}


def _team_id(item: dict[str, Any]) -> Any:
    for key in ("team_id", "participant_id"):
        value = item.get(key)
        if value is not None:
            return value
    for key in ("team", "participant"):
        nested = _first_dict(item, key)
        if nested.get("id") is not None:
            return nested.get("id")
    return None


def _value_field(item: dict[str, Any]) -> Any:
    if item.get("value") is not None:
        return item.get("value")
    data = item.get("data")
    if isinstance(data, dict):
        return data.get("value")
    if data is not None and not isinstance(data, (dict, list)):
        return data
    return None


def _is_team_xg_record(item: dict[str, Any]) -> bool:
    stat_type = _first_dict(item, "type", "statistic_type")
    developer_name = str(stat_type.get("developer_name") or "").upper()
    code = str(stat_type.get("code") or "").lower()
    name = str(stat_type.get("name") or "").lower()
    if developer_name or code or name:
        return (
            developer_name == "EXPECTED_GOALS"
            or code == "expected-goals"
            or name == "expected goals (xg)"
        )
    type_id = item.get("type_id")
    if type_id is not None:
        return str(type_id) == "5304"
    return item.get("xg") is not None or item.get("value") is not None


def nested_keys_seen(records: list[dict[str, Any]]) -> list[str]:
    """Return sorted first-level nested keys seen in fixture records for diagnostics."""
    keys: set[str] = set()
    for record in records:
        for key, value in record.items():
            if isinstance(value, (dict, list)):
                keys.add(str(key))
    return sorted(keys)


def include_presence_summary(records: list[dict[str, Any]]) -> dict[str, bool]:
    """Summarize whether diagnostic include families are present in records."""
    return {
        "has_participants": any(bool(_list_value(record, "participants")) for record in records),
        "has_scores": any(bool(_list_value(record, "scores")) for record in records),
        "has_statistics": any(bool(_list_value(record, "statistics")) for record in records),
        "has_lineups": any(bool(_list_value(record, "lineups")) for record in records),
        "has_events": any(bool(_list_value(record, "events")) for record in records),
        "has_xg": any(bool(_xg_records(record) or _xg_player_records(record)) for record in records),
        "has_pressure": any(bool(_pressure_records(record)) for record in records),
    }


def summarize_payload_shape(payload_or_records: Any) -> dict[str, Any]:
    """Summarize Sportmonks response shape for diagnostics without exposing payload contents."""
    pages = payload_or_records if isinstance(payload_or_records, list) else [payload_or_records]
    records: list[dict[str, Any]] = []
    top_level_keys: set[str] = set()
    for page in pages:
        if isinstance(page, dict):
            top_level_keys.update(str(key) for key in page.keys())
            records.extend(extract_records([page]))
        elif isinstance(page, list):
            records.extend(item for item in page if isinstance(item, dict))
    first_keys = sorted(str(key) for key in records[0].keys()) if records else []
    presence = include_presence_summary(records)
    return {
        "records": len(records),
        "top_level_keys": sorted(top_level_keys),
        "first_data_keys": first_keys,
        "nested_include_keys_seen": nested_keys_seen(records),
        **presence,
    }
