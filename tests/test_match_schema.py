from __future__ import annotations

import pytest
from pydantic import ValidationError

from wc26.schemas.match import MatchRecord


def test_match_schema_accepts_optional_xg_pair() -> None:
    record = MatchRecord(
        date="2025-01-01",
        competition="Friendly",
        team_a="A",
        team_b="B",
        goals_a=1,
        goals_b=0,
        xg_a=1.2,
        xg_b=0.4,
    )

    assert record.xg_a == 1.2
    assert record.xg_b == 0.4


def test_match_schema_rejects_negative_xg() -> None:
    with pytest.raises(ValidationError, match="xG cannot be negative"):
        MatchRecord(
            date="2025-01-01",
            competition="Friendly",
            team_a="A",
            team_b="B",
            xg_a=-0.1,
            xg_b=0.4,
        )


def test_match_schema_rejects_partial_xg_pair() -> None:
    with pytest.raises(ValidationError, match="xg_a and xg_b"):
        MatchRecord(
            date="2025-01-01",
            competition="Friendly",
            team_a="A",
            team_b="B",
            xg_a=0.4,
        )
