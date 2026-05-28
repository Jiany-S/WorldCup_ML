"""Canonical match schema."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, field_validator, model_validator

from wc26.utils.ids import canonical_match_id


class MatchRecord(BaseModel):
    """Canonical match record shared across ingestion/feature/model layers."""

    match_id: str | None = None
    date: date
    competition: str
    team_a: str
    team_b: str
    goals_a: int | None = None
    goals_b: int | None = None
    xg_a: float | None = None
    xg_b: float | None = None
    neutral_site: bool = True
    venue: str | None = None
    stage: str | None = None
    source: str | None = None
    source_match_id: str | None = None

    @field_validator("competition", "team_a", "team_b")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Text fields cannot be empty")
        return normalized

    @field_validator("match_id", "venue", "stage", "source", "source_match_id", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> str | None:
        if value is None or value != value:
            return None
        normalized = str(value).strip()
        return normalized or None

    @field_validator("goals_a", "goals_b")
    @classmethod
    def validate_goals(cls, value: int | None) -> int | None:
        if value is None:
            return value
        if value < 0:
            raise ValueError("Goals cannot be negative")
        return value

    @field_validator("xg_a", "xg_b")
    @classmethod
    def validate_xg(cls, value: float | None) -> float | None:
        if value is None:
            return value
        if value < 0:
            raise ValueError("xG cannot be negative")
        return value

    @model_validator(mode="after")
    def validate_teams(self) -> "MatchRecord":
        if self.team_a == self.team_b:
            raise ValueError("team_a and team_b must differ")
        if (self.goals_a is None) != (self.goals_b is None):
            raise ValueError("goals_a and goals_b must both be set or both be missing")
        if (self.xg_a is None) != (self.xg_b is None):
            raise ValueError("xg_a and xg_b must both be set or both be missing")
        if self.match_id is None:
            self.match_id = canonical_match_id(
                match_date=self.date,
                competition=self.competition,
                team_a=self.team_a,
                team_b=self.team_b,
                source=self.source,
                source_match_id=self.source_match_id,
            )
        return self
