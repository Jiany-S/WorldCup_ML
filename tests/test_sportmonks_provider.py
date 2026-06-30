from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest

from scripts import ingest_sportmonks, validate_sportmonks_data
from wc26.ingestion.providers.sportmonks_client import SportmonksClient, SportmonksResponse
from wc26.ingestion.providers.sportmonks_transform import (
    FIXTURE_COLUMNS,
    STATISTICS_COLUMNS,
    ensure_no_forbidden_fields,
    fixtures_frame,
    fixture_statistics_frame,
    lineups_frame,
    pressure_frame,
    provider_coverage_frame,
    transform_all,
    xg_team_frame,
)


def _fixture(*, with_xg: bool = True, with_pressure: bool = True) -> dict[str, object]:
    fixture: dict[str, object] = {
        "id": 100,
        "starting_at": "2025-01-01 15:00:00",
        "league_id": 8,
        "season_id": 2025,
        "stage_id": 1,
        "round_id": 2,
        "group_id": None,
        "state_id": 5,
        "venue_id": 9,
        "state": {"id": 5, "name": "Finished"},
        "participants": [
            {"id": 1, "name": "Home FC", "meta": {"location": "home"}},
            {"id": 2, "name": "Away FC", "meta": {"location": "away"}},
        ],
        "statistics": [
            {"participant_id": 1, "type_id": 55, "type": {"name": "Shots"}, "value": 10, "period": "ALL"}
        ],
        "lineups": [
            {
                "team_id": 1,
                "player_id": 11,
                "player": {"display_name": "Home Player"},
                "position_id": 4,
                "position": {"name": "Forward"},
                "jersey_number": 9,
                "formation_position": 9,
                "starter": True,
                "minutes_played": 80,
            }
        ],
    }
    if with_xg:
        fixture["xGFixture"] = [
            {"participant_id": 1, "xg": 1.5, "xg_first_half": 0.7, "xg_second_half": 0.8}
        ]
    if with_pressure:
        fixture["pressure"] = [{"minute": 12, "participant_id": 1, "value": 44}]
    return fixture


def test_sportmonks_token_comes_from_env_and_is_never_printed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "secret-token")

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        assert parse_qs(urlparse(url).query)["api_token"] == ["secret-token"]
        return SportmonksResponse(status=200, payload={"data": []}, headers={})

    client = SportmonksClient(transport=transport, usage_log_path=Path("NUL"))
    client.get("fixtures", paginate=False)

    captured = capsys.readouterr()
    assert "secret-token" not in captured.out
    assert "secret-token" not in captured.err


def test_sportmonks_client_paginates_and_writes_raw_when_enabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    seen_pages: list[str] = []

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        page = parse_qs(urlparse(url).query).get("page", ["1"])[0]
        seen_pages.append(page)
        return SportmonksResponse(
            status=200,
            payload={
                "data": [{"id": int(page)}],
                "pagination": {"current_page": int(page), "total_pages": 2},
                "rate_limit": {"remaining": 99, "reset_seconds": 60},
            },
            headers={},
        )

    client = SportmonksClient(
        transport=transport,
        raw_output_dir=tmp_path / "raw",
        usage_log_path=tmp_path / "usage.csv",
        backoff_seconds=0,
    )
    pages = client.get("fixtures", params={"foo": "bar"}, includes=["participants"], paginate=True)

    assert seen_pages == ["1", "2"]
    assert [page["data"][0]["id"] for page in pages] == [1, 2]
    assert len(list((tmp_path / "raw").glob("fixtures_page_*.json"))) == 2
    usage = pd.read_csv(tmp_path / "usage.csv")
    assert list(usage.columns) == ["timestamp_utc", "endpoint", "entity", "remaining", "reset_seconds", "status"]
    assert usage["remaining"].tolist() == [99, 99]


def test_sportmonks_client_does_not_write_raw_without_raw_output_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        return SportmonksResponse(status=200, payload={"data": []}, headers={})

    client = SportmonksClient(transport=transport, usage_log_path=tmp_path / "usage.csv")
    client.get("fixtures", paginate=False)

    assert not (tmp_path / "raw").exists()


def test_ingest_sportmonks_dry_run_does_not_require_token(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = tmp_path / "sportmonks.yaml"
    config.write_text(
        """
base_url: "https://api.sportmonks.com/v3/football"
api_token_env: SPORTMONKS_API_TOKEN
interim_output_dir: data/interim
processed_output_dir: data/processed
mode: trial
leagues: []
seasons: []
date_range:
  start: null
  end: null
include:
  fixtures:
    - participants
features: {}
""",
        encoding="utf-8",
    )

    ingest_sportmonks.main(["--config", str(config), "--season-id", "2025", "--dry-run"])

    out = capsys.readouterr().out
    assert "planned requests: 1" in out
    assert "fixtures/seasons/2025" in out
    assert "dry-run only; no API calls made" in out
    assert "api_token" not in out


def test_ingest_sportmonks_refuses_unscoped_real_ingest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    config = tmp_path / "sportmonks.yaml"
    config.write_text(
        """
base_url: "https://api.sportmonks.com/v3/football"
api_token_env: SPORTMONKS_API_TOKEN
interim_output_dir: data/interim
processed_output_dir: data/processed
mode: trial
leagues: []
seasons: []
date_range:
  start: null
  end: null
include:
  fixtures: []
features: {}
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Refusing broad Sportmonks ingest"):
        ingest_sportmonks.main(["--config", str(config)])


def test_sportmonks_fixture_and_statistics_transforms() -> None:
    records = [_fixture()]
    fixtures = fixtures_frame(records)
    stats = fixture_statistics_frame(records)

    assert list(fixtures.columns) == FIXTURE_COLUMNS
    assert fixtures.loc[0, "provider"] == "sportmonks"
    assert fixtures.loc[0, "home_team_name"] == "Home FC"
    assert bool(fixtures.loc[0, "has_statistics"]) is True
    assert bool(fixtures.loc[0, "has_xg"]) is True
    assert list(stats.columns) == STATISTICS_COLUMNS
    assert stats.loc[0, "statistic_name"] == "Shots"
    assert stats.loc[0, "value"] == 10


def test_sportmonks_lineups_xg_and_pressure_missing_gracefully() -> None:
    records = [_fixture(with_xg=False, with_pressure=False)]
    outputs = transform_all(records)

    assert len(lineups_frame(records)) == 1
    assert xg_team_frame(records).empty
    assert pressure_frame(records).empty
    assert outputs["xg_team"].empty
    assert outputs["pressure"].empty
    xg_coverage = outputs["coverage"][outputs["coverage"]["entity"].eq("xg_team")].iloc[0]
    pressure_coverage = outputs["coverage"][outputs["coverage"]["entity"].eq("pressure")].iloc[0]
    assert xg_coverage["coverage_score"] == 0.0
    assert pressure_coverage["coverage_score"] == 0.0


def test_sportmonks_forbids_odds_fields() -> None:
    with pytest.raises(ValueError, match="forbidden odds/betting"):
        ensure_no_forbidden_fields({"data": [{"id": 1, "odds": []}]})


def test_sportmonks_provider_coverage_calculation() -> None:
    outputs = transform_all([_fixture()])
    coverage = provider_coverage_frame(outputs)

    assert set(coverage["entity"]) == {"fixtures", "fixture_statistics", "lineups", "xg_team", "xg_player", "pressure"}
    fixtures = coverage[coverage["entity"].eq("fixtures")].iloc[0]
    assert fixtures["fixtures_total"] == 1
    assert fixtures["fixtures_with_lineups"] == 1
    assert fixtures["fixtures_with_statistics"] == 1
    assert fixtures["fixtures_with_xg"] == 1
    assert fixtures["fixtures_with_pressure"] == 1


def test_validate_sportmonks_data_writes_zero_coverage_for_missing_optional_tables(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    coverage_output = tmp_path / "coverage.csv"
    fixtures_frame([_fixture(with_xg=False, with_pressure=False)]).to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    pd.DataFrame(columns=STATISTICS_COLUMNS).to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)

    validate_sportmonks_data.main(
        ["--input-dir", str(input_dir), "--coverage-output", str(coverage_output)]
    )

    coverage = pd.read_csv(coverage_output)
    assert coverage.loc[coverage["entity"].eq("xg_team"), "coverage_score"].iloc[0] == 0.0
    assert coverage.loc[coverage["entity"].eq("pressure"), "coverage_score"].iloc[0] == 0.0


def test_validate_sportmonks_data_rejects_duplicate_statistics(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    fixtures_frame([_fixture()]).to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    stats = fixture_statistics_frame([_fixture()])
    pd.concat([stats, stats], ignore_index=True).to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)

    with pytest.raises(ValueError, match="Duplicate Sportmonks"):
        validate_sportmonks_data.validate_sportmonks_tables(input_dir)


def test_sportmonks_transform_rejects_nested_betting_fields() -> None:
    payload = [{"id": 1, "nested": {"bookmaker_market": "blocked"}}]

    with pytest.raises(ValueError, match="forbidden odds/betting"):
        transform_all(payload)
