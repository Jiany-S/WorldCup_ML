from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.ingestion.openfootball_worldcup import load_openfootball_worldcup_snapshot, normalize_world_cup_matches


def test_worldcup_fallback_csv_normalizes_rows(tmp_path: Path) -> None:
    raw_dir = tmp_path / "openfootball_worldcup"
    raw_dir.mkdir()
    pd.DataFrame(
        [
            {
                "tournament_year": 2022,
                "date": "2022-12-18",
                "stage": "final",
                "group": "",
                "team_a": "Argentina",
                "team_b": "France",
                "goals_a": "3",
                "goals_b": "3",
                "neutral_site": "true",
            },
            {
                "tournament_year": 1982,
                "date": "1982-07-11",
                "stage": "final",
                "team_a": "Italy",
                "team_b": "Germany",
                "goals_a": 3,
                "goals_b": 1,
            },
        ]
    ).to_csv(raw_dir / "world_cup_matches_raw.csv", index=False)

    out = load_openfootball_worldcup_snapshot(raw_dir, tournaments=[2022])

    assert len(out) == 1
    assert out.loc[0, "tournament_year"] == 2022
    assert out.loc[0, "stage"] == "final"
    assert out.loc[0, "team_a"] == "Argentina"
    assert out.loc[0, "goals_b"] == 3
    assert bool(out.loc[0, "neutral_site"]) is True
    assert str(out.loc[0, "source_match_id"]).startswith("openfootball_worldcup_")


def test_worldcup_missing_raw_fails_unless_allowed(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Missing OpenFootball World Cup snapshot"):
        load_openfootball_worldcup_snapshot(tmp_path)

    out = load_openfootball_worldcup_snapshot(tmp_path, allow_missing=True)

    assert out.empty
    assert "tournament_year" in out.columns


def test_worldcup_normalizer_rejects_missing_required_columns() -> None:
    raw = pd.DataFrame([{"tournament_year": 2022, "date": "2022-12-18"}])

    with pytest.raises(ValueError, match="Missing required World Cup raw columns"):
        normalize_world_cup_matches(raw)
