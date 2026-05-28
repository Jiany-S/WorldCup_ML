from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.ingestion.fixtures import load_fixture_config, normalize_fixture_frame


def test_normalize_fixture_frame_adds_fixture_id_and_defaults() -> None:
    fixtures = pd.DataFrame([{"stage": "group", "group": "A", "team_a": "A1", "team_b": "A2"}])

    out = normalize_fixture_frame(fixtures)

    assert out.loc[0, "fixture_id"].startswith("fixture_")
    assert bool(out.loc[0, "neutral_site"]) is True


def test_normalize_fixture_frame_rejects_missing_required_columns() -> None:
    with pytest.raises(ValueError, match="Missing fixture columns"):
        normalize_fixture_frame(pd.DataFrame([{"team_a": "A1"}]))


def test_normalize_fixture_frame_rejects_invalid_dates() -> None:
    fixtures = pd.DataFrame([{"date": "bad-date", "stage": "group", "team_a": "A1", "team_b": "A2"}])

    with pytest.raises(ValueError, match="Invalid fixture date"):
        normalize_fixture_frame(fixtures)


def test_load_fixture_config_reads_top_level_fixture_list(tmp_path: Path) -> None:
    config = tmp_path / "fixtures.yaml"
    config.write_text(
        "fixtures:\n"
        "  - match_no: 1\n"
        "    date: 2026-06-11\n"
        "    stage: group\n"
        "    group: A\n"
        "    team_a: A1\n"
        "    team_b: A2\n"
        "    neutral_site: true\n",
        encoding="utf-8",
    )

    out = load_fixture_config(config)

    assert len(out) == 1
    assert out.loc[0, "match_no"] == 1
