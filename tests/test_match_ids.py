from __future__ import annotations

from wc26.schemas.match import MatchRecord
from wc26.utils.ids import canonical_match_id


def test_canonical_match_id_is_stable_for_same_input() -> None:
    first = canonical_match_id(
        match_date="2025-03-21",
        competition="Friendly",
        team_a="United States",
        team_b="Canada",
        source="openfootball_csv",
        source_match_id="abc-1",
    )
    second = canonical_match_id(
        match_date="2025-03-21",
        competition="Friendly",
        team_a="United States",
        team_b="Canada",
        source="openfootball_csv",
        source_match_id="abc-1",
    )

    assert first == second
    assert first.startswith("match_")


def test_canonical_match_id_changes_when_identity_changes() -> None:
    first = canonical_match_id(
        match_date="2025-03-21",
        competition="Friendly",
        team_a="United States",
        team_b="Canada",
    )
    second = canonical_match_id(
        match_date="2025-03-22",
        competition="Friendly",
        team_a="United States",
        team_b="Canada",
    )

    assert first != second


def test_match_record_generates_match_id_when_source_id_missing() -> None:
    record = MatchRecord(
        date="2025-03-21",
        competition="Friendly",
        team_a="United States",
        team_b="Canada",
        goals_a=2,
        goals_b=1,
    )

    assert record.match_id is not None
    assert record.match_id.startswith("match_")
