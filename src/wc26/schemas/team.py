"""Team schema and identifier logic."""

from __future__ import annotations

import re

from pydantic import BaseModel, field_validator


def canonical_team_id(name: str) -> str:
    """Build a stable identifier from a team name."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", name.strip().lower()).strip("_")
    return cleaned or "unknown_team"


class Team(BaseModel):
    """Canonical team record."""

    name: str
    fifa_code: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Team name cannot be empty")
        return normalized

    @property
    def team_id(self) -> str:
        """Preferred team identifier for modeling/simulation."""
        if self.fifa_code:
            return self.fifa_code.strip().upper()
        return canonical_team_id(self.name)
