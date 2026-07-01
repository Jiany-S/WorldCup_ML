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
                "state_id": fixture.get("state_id") or _dict_value(fixture.get("state")).get("id"),
                "state_name": _dict_value(fixture.get("state")).get("name"),
                "venue_id": fixture.get("venue_id") or _dict_value(fixture.get("venue")).get("id"),
                "has_lineups": bool(_list_value(fixture, "lineups")),
                "has_statistics": bool(_list_value(fixture, "statistics")),
                "has_xg": bool(_list_value(fixture, "xGFixture") or _list_value(fixture, "xg_fixture") or _list_value(fixture, "xg")),
                "has_pressure": bool(_list_value(fixture, "pressure")),
            }
        )
    return pd.DataFrame(rows, columns=FIXTURE_COLUMNS)


def fixture_statistics_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for fixture in records:
        teams = _team_lookup(fixture)
        for stat in _list_value(fixture, "statistics"):
            team_id = stat.get("participant_id") or stat.get("team_id")
            stat_type = _dict_value(stat.get("type"))
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "statistic_type_id": stat.get("type_id") or stat_type.get("id"),
                    "statistic_name": stat.get("name") or stat_type.get("name"),
                    "value": stat.get("value") or stat.get("data", {}).get("value") if isinstance(stat.get("data"), dict) else stat.get("value"),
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
            player = _dict_value(lineup.get("player"))
            position = _dict_value(lineup.get("position"))
            details = _dict_value(lineup.get("details"))
            team_id = lineup.get("team_id") or lineup.get("participant_id")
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
            team_id = item.get("team_id") or item.get("participant_id")
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "xg": item.get("xg") or item.get("value"),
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
        for item in _list_value(fixture, "xGPlayer") + _list_value(fixture, "xg_player"):
            team_id = item.get("team_id") or item.get("participant_id")
            player = _dict_value(item.get("player"))
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "player_id": item.get("player_id") or player.get("id"),
                    "player_name": item.get("player_name") or player.get("display_name") or player.get("name"),
                    "xg": item.get("xg") or item.get("value"),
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
            team_id = item.get("team_id") or item.get("participant_id")
            rows.append(
                {
                    "provider": PROVIDER,
                    "provider_fixture_id": fixture.get("id"),
                    "minute": item.get("minute"),
                    "team_id": team_id,
                    "team_name": teams.get(team_id),
                    "pressure_value": item.get("pressure_value") or item.get("value"),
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
    return value if isinstance(value, dict) else {}


def _list_value(mapping: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = _case_insensitive_value(mapping, key)
    if isinstance(value, dict) and isinstance(value.get("data"), list):
        value = value.get("data")
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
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
    records: list[dict[str, Any]] = []
    for key in ("xGFixture", "xgFixture", "xg_fixture", "xG", "xg"):
        records.extend(_list_value(fixture, key))
    return records


def _pressure_records(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for key in ("pressure", "Pressure"):
        records.extend(_list_value(fixture, key))
    return records
