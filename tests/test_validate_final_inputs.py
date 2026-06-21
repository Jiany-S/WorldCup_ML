from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts import validate_final_inputs


def test_validate_final_inputs_passes_on_tiny_valid_files(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixture_prediction_input.csv"
    config = tmp_path / "config.yaml"
    _write_matches(matches)
    _write_fixtures(fixtures)
    _write_config(config, matches, fixtures)

    summary = validate_final_inputs.validate_final_inputs(config)

    assert summary["match_rows"] == 2
    assert summary["fixture_rows"] == 2
    assert summary["fixture_ids_ready"] is True


def test_validate_final_inputs_fails_when_fixtures_missing(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "missing.csv"
    config = tmp_path / "config.yaml"
    _write_matches(matches)
    _write_config(config, matches, fixtures)

    with pytest.raises(FileNotFoundError, match="Credible final predictions require a real fixture_prediction_input.csv"):
        validate_final_inputs.validate_final_inputs(config)


def test_validate_final_inputs_fails_when_required_fixture_columns_missing(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixture_prediction_input.csv"
    config = tmp_path / "config.yaml"
    _write_matches(matches)
    pd.DataFrame([{"fixture_id": "f1", "team_a": "A"}]).to_csv(fixtures, index=False)
    _write_config(config, matches, fixtures)

    with pytest.raises(ValueError, match="Missing fixture prediction input columns"):
        validate_final_inputs.validate_final_inputs(config)


def test_validate_final_inputs_rejects_template_placeholder_rows(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixture_prediction_input.csv"
    config = tmp_path / "config.yaml"
    _write_matches(matches)
    pd.DataFrame(
        [
            {
                "fixture_id": "example_group_a_match_1",
                "stage": "group",
                "group": "A",
                "team_a": "A1",
                "team_b": "A2",
                "neutral_site": True,
            }
        ]
    ).to_csv(fixtures, index=False)
    _write_config(config, matches, fixtures)

    with pytest.raises(ValueError, match="template or placeholder"):
        validate_final_inputs.validate_final_inputs(config)


def test_validate_final_inputs_parser_accepts_overrides() -> None:
    args = validate_final_inputs.build_parser().parse_args(
        ["--config", "cfg.yaml", "--matches", "matches.csv", "--fixtures", "fixtures.csv"]
    )

    assert args.config == "cfg.yaml"
    assert args.matches == "matches.csv"
    assert args.fixtures == "fixtures.csv"


def _write_matches(path: Path) -> None:
    pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0, "neutral_site": True},
            {"date": "2025-01-02", "team_a": "C", "team_b": "D", "goals_a": 2, "goals_b": 2, "neutral_site": True},
        ]
    ).to_csv(path, index=False)


def _write_fixtures(path: Path) -> None:
    pd.DataFrame(
        [
            {"fixture_id": "fixture_1", "stage": "group", "group": "A", "team_a": "A", "team_b": "B", "neutral_site": True},
            {"fixture_id": "fixture_2", "stage": "group", "group": "A", "team_a": "C", "team_b": "D", "neutral_site": True},
        ]
    ).to_csv(path, index=False)


def _write_config(path: Path, matches: Path, fixtures: Path) -> None:
    path.write_text(
        f"""
inputs:
  match_features: {matches.as_posix()}
  fixture_prediction_input: {fixtures.as_posix()}
  allow_placeholder_fixtures: false
""",
        encoding="utf-8",
    )
