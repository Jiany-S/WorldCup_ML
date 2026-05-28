"""Stable identifier helpers for data artifacts."""

from __future__ import annotations

import hashlib
from datetime import date, datetime


def _normalize_id_part(value: object) -> str:
    if value is None or value != value:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return " ".join(str(value).strip().lower().split())


def canonical_match_id(
    *,
    match_date: object,
    competition: object,
    team_a: object,
    team_b: object,
    source: object = None,
    source_match_id: object = None,
) -> str:
    """Build a stable internal match ID from canonical match identity fields."""
    parts = [
        _normalize_id_part(source),
        _normalize_id_part(source_match_id),
        _normalize_id_part(match_date),
        _normalize_id_part(competition),
        _normalize_id_part(team_a),
        _normalize_id_part(team_b),
    ]
    digest = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"match_{digest}"


def canonical_fixture_id(
    *,
    fixture_date: object = None,
    stage: object = None,
    team_a: object = None,
    team_b: object = None,
    match_no: object = None,
    group: object = None,
) -> str:
    """Build a stable fixture ID from tournament fixture identity fields."""
    parts = [
        _normalize_id_part(match_no),
        _normalize_id_part(fixture_date),
        _normalize_id_part(stage),
        _normalize_id_part(group),
        _normalize_id_part(team_a),
        _normalize_id_part(team_b),
    ]
    digest = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"fixture_{digest}"
