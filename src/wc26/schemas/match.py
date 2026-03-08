"""Canonical match schema."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, field_validator, model_validator


class MatchRecord(BaseModel):
    """Canonical match record shared across ingestion/feature/model layers."""

    date: date
    competition: str
    team_a: str
    team_b: str
    goals_a: int | None = None
    goals_b: int | None = None
    neutral_site: bool = True
    source: str | None = None

    @field_validator("competition", "team_a", "team_b")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Text fields cannot be empty")
        return normalized

    @field_validator("goals_a", "goals_b")
    @classmethod
    def validate_goals(cls, value: int | None) -> int | None:
        if value is None:
            return value
        if value < 0:
            raise ValueError("Goals cannot be negative")
        return value

    @model_validator(mode="after")
    def validate_teams(self) -> "MatchRecord":
        if self.team_a == self.team_b:
            raise ValueError("team_a and team_b must differ")
        return self
