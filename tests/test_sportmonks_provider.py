from __future__ import annotations

import json
import os
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest

from scripts import (
    audit_sportmonks_data,
    build_sportmonks_rolling_features,
    build_sportmonks_team_match_features,
    check_sportmonks_feature_readiness,
    discover_sportmonks_national_teams,
    ingest_sportmonks,
    ingest_sportmonks_national_team_history,
    merge_sportmonks_features,
    probe_sportmonks_api,
    report_sportmonks_wc_team_coverage,
    resolve_sportmonks_team_mapping,
    validate_sportmonks_data,
)
from wc26.ingestion.sources.sportmonks import SportmonksAdapter
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.sportmonks_enrichment import (
    SportmonksEnrichedBaselineModel,
    SportmonksEnrichmentConfig,
    compute_sportmonks_adjustment,
)
from wc26.ingestion.providers.sportmonks_client import SportmonksClient, SportmonksResponse
from wc26.ingestion.providers.sportmonks_transform import (
    FIXTURE_COLUMNS,
    STATISTICS_COLUMNS,
    ensure_no_forbidden_fields,
    fixtures_frame,
    fixture_statistics_frame,
    include_presence_summary,
    lineups_frame,
    nested_keys_seen,
    pressure_frame,
    provider_coverage_frame,
    summarize_payload_shape,
    transform_all,
    xg_team_frame,
)


def _write_sportmonks_normalized_tables(input_dir: Path, *, include_xg: bool = False, include_lineups: bool = True, include_pressure: bool = False) -> None:
    input_dir.mkdir()
    fixtures = pd.DataFrame(
        [
            {
                "provider": "sportmonks",
                "provider_fixture_id": "100",
                "date": "2025-01-01",
                "starting_at": "2025-01-01 15:00:00",
                "league_id": 8,
                "season_id": 2025,
                "stage_id": 1,
                "round_id": 1,
                "group_id": None,
                "home_team_id": "1",
                "away_team_id": "2",
                "home_team_name": "Home FC",
                "away_team_name": "Away FC",
                "state_id": 5,
                "state_name": "Finished",
                "venue_id": 9,
                "has_lineups": include_lineups,
                "has_statistics": True,
                "has_xg": include_xg,
                "has_pressure": include_pressure,
            },
            {
                "provider": "sportmonks",
                "provider_fixture_id": "101",
                "date": "2025-01-08",
                "starting_at": "2025-01-08 15:00:00",
                "league_id": 8,
                "season_id": 2025,
                "stage_id": 1,
                "round_id": 2,
                "group_id": None,
                "home_team_id": "1",
                "away_team_id": "2",
                "home_team_name": "Home FC",
                "away_team_name": "Away FC",
                "state_id": 5,
                "state_name": "Finished",
                "venue_id": 9,
                "has_lineups": False,
                "has_statistics": True,
                "has_xg": include_xg,
                "has_pressure": include_pressure,
            },
        ],
        columns=FIXTURE_COLUMNS,
    )
    stats_rows = []
    values = {
        ("100", "1"): {"Goals": 2, "Shots": 10, "Shots on Target": 4, "Ball Possession": "55%", "Corners": 6, "Yellow Cards": 1, "Red Cards": 0},
        ("100", "2"): {"Goals": 1, "Shots": 8, "Shots on Target": 3, "Ball Possession": "45%", "Corners": 4, "Yellow Cards": 2, "Red Cards": 0},
        ("101", "1"): {"Goals": 3, "Shots": 12, "Shots on Target": 5, "Ball Possession": "60%", "Corners": 7, "Yellow Cards": 0, "Red Cards": 0},
        ("101", "2"): {"Goals": 2, "Shots": 9, "Shots on Target": 4, "Ball Possession": "40%", "Corners": 2, "Yellow Cards": 1, "Red Cards": 1},
    }
    for (fixture_id, team_id), stats in values.items():
        for index, (name, value) in enumerate(stats.items(), start=1):
            stats_rows.append(
                {
                    "provider": "sportmonks",
                    "provider_fixture_id": fixture_id,
                    "team_id": team_id,
                    "team_name": "Home FC" if team_id == "1" else "Away FC",
                    "statistic_type_id": index,
                    "statistic_name": name,
                    "value": value,
                    "period": "ALL",
                    "source": "sportmonks",
                }
            )
    statistics = pd.DataFrame(stats_rows, columns=STATISTICS_COLUMNS)
    lineups = pd.DataFrame(columns=[
        "provider",
        "provider_fixture_id",
        "team_id",
        "team_name",
        "player_id",
        "player_name",
        "position_id",
        "position_name",
        "jersey_number",
        "formation_position",
        "starter",
        "minutes_played",
    ])
    if include_lineups:
        lineups = pd.DataFrame(
            [
                {
                    "provider": "sportmonks",
                    "provider_fixture_id": "100",
                    "team_id": "1",
                    "team_name": "Home FC",
                    "player_id": player_id,
                    "player_name": f"Player {player_id}",
                    "position_id": 1,
                    "position_name": "Midfielder",
                    "jersey_number": player_id,
                    "formation_position": player_id,
                    "starter": player_id <= 11,
                    "minutes_played": 90,
                }
                for player_id in range(1, 12)
            ]
        )
    xg = pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "xg", "xg_first_half", "xg_second_half", "source", "coverage_score"])
    if include_xg:
        xg = pd.DataFrame(
            [
                {"provider": "sportmonks", "provider_fixture_id": "100", "team_id": "1", "team_name": "Home FC", "xg": 1.4, "xg_first_half": 0.7, "xg_second_half": 0.7, "source": "sportmonks", "coverage_score": 1.0},
                {"provider": "sportmonks", "provider_fixture_id": "100", "team_id": "2", "team_name": "Away FC", "xg": 0.8, "xg_first_half": 0.4, "xg_second_half": 0.4, "source": "sportmonks", "coverage_score": 1.0},
            ]
        )
    pressure = pd.DataFrame(columns=["provider", "provider_fixture_id", "minute", "team_id", "team_name", "pressure_value", "source"])
    if include_pressure:
        pressure = pd.DataFrame(
            [
                {"provider": "sportmonks", "provider_fixture_id": "100", "minute": 10, "team_id": "1", "team_name": "Home FC", "pressure_value": 44, "source": "sportmonks"},
                {"provider": "sportmonks", "provider_fixture_id": "100", "minute": 10, "team_id": "2", "team_name": "Away FC", "pressure_value": 22, "source": "sportmonks"},
            ]
        )
    fixtures.to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    statistics.to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)
    lineups.to_csv(input_dir / "sportmonks_lineups.csv", index=False)
    xg.to_csv(input_dir / "sportmonks_xg_team.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "player_id", "player_name", "xg", "source", "coverage_score"]).to_csv(input_dir / "sportmonks_xg_player.csv", index=False)
    pressure.to_csv(input_dir / "sportmonks_pressure.csv", index=False)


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


def test_sportmonks_fixture_scores_from_scores_payload_variants() -> None:
    record = _fixture()
    record["scores"] = [
        {"participant_id": 1, "description": "CURRENT", "score": {"goals": 2, "participant": "home"}},
        {"participant_id": 2, "description": "CURRENT", "score": {"goals": 1, "participant": "away"}},
    ]
    fixtures = fixtures_frame([record])
    assert fixtures.loc[0, "home_score"] == 2
    assert fixtures.loc[0, "away_score"] == 1
    assert fixtures.loc[0, "score_status"] == "CURRENT"


def test_sportmonks_fixture_scores_from_direct_payload_fields() -> None:
    record = _fixture()
    record["home_score"] = 3
    record["away_score"] = 2
    fixtures = fixtures_frame([record])
    assert fixtures.loc[0, "home_score"] == 3
    assert fixtures.loc[0, "away_score"] == 2
    assert fixtures.loc[0, "score_source"].startswith("direct")


def test_sportmonks_fixture_scores_missing_when_unavailable() -> None:
    fixtures = fixtures_frame([_fixture()])
    assert pd.isna(fixtures.loc[0, "home_score"])
    assert fixtures.loc[0, "score_status"] == "missing"


class _FakeSportmonksClient:
    def __init__(self, responses: dict[str, list[dict[str, object]]]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    def get(self, endpoint: str, **_: object) -> list[dict[str, object]]:
        self.calls.append(endpoint)
        return [{"data": self.responses.get(endpoint, [])}]


def test_discover_sportmonks_national_teams_exact_and_ambiguous_candidates() -> None:
    client = _FakeSportmonksClient(
        {
            "teams/search/Argentina": [
                {"id": 10, "name": "Argentina", "country": {"id": 1, "name": "Argentina"}, "type": "national"},
            ],
            "teams/search/Spain": [
                {"id": 20, "name": "Spain", "country": {"id": 2, "name": "Spain"}},
                {"id": 21, "name": "Spain U21", "country": {"id": 2, "name": "Spain"}, "type": "national"},
            ],
        }
    )

    candidates, coverage = discover_sportmonks_national_teams.discover_candidates_for_teams(
        ["Argentina", "Spain"],
        client,  # type: ignore[arg-type]
        max_calls=10,
    )

    argentina = candidates[candidates["canonical_team"].eq("Argentina")].iloc[0]
    assert argentina["sportmonks_team_id"] == 10
    assert argentina["confidence_score"] == 1.0
    assert bool(argentina["needs_manual_review"]) is False
    spain = coverage[coverage["canonical_team"].eq("Spain")].iloc[0]
    assert bool(spain["needs_manual_review"]) is True


def test_resolve_sportmonks_team_mapping_manual_override_and_unmapped(tmp_path: Path) -> None:
    candidates = pd.DataFrame(
        [
            {
                "canonical_team": "Argentina",
                "sportmonks_team_id": 10,
                "sportmonks_team_name": "Argentina",
                "is_national_team": True,
                "confidence_score": 1.0,
                "needs_manual_review": False,
            },
            {
                "canonical_team": "Brazil",
                "sportmonks_team_id": pd.NA,
                "sportmonks_team_name": pd.NA,
                "is_national_team": False,
                "confidence_score": 0.0,
                "needs_manual_review": True,
            },
            {
                "canonical_team": "Spain",
                "sportmonks_team_id": 20,
                "sportmonks_team_name": "Spain U21",
                "is_national_team": True,
                "confidence_score": 0.65,
                "needs_manual_review": True,
            },
        ]
    )
    manual = pd.DataFrame(
        [
            {
                "canonical_team": "Spain",
                "sportmonks_team_id": 22,
                "sportmonks_team_name": "Spain",
                "country_name": "Spain",
                "mapping_status": "accepted",
                "notes": "manual override",
            }
        ]
    )
    candidates_path = tmp_path / "candidates.csv"
    manual_path = tmp_path / "manual.csv"
    candidates.to_csv(candidates_path, index=False)
    manual.to_csv(manual_path, index=False)

    resolved, unmapped = resolve_sportmonks_team_mapping.resolve_team_mapping(candidates_path, manual_path)

    assert resolved.loc[resolved["canonical_team"].eq("Argentina"), "mapping_source"].iloc[0] == "auto"
    assert resolved.loc[resolved["canonical_team"].eq("Spain"), "mapping_source"].iloc[0] == "manual"
    assert "Brazil" in set(unmapped["canonical_team"])


def test_ingest_sportmonks_national_team_history_deduplicates_fixtures() -> None:
    fixture = _fixture()
    client = _FakeSportmonksClient(
        {
            "fixtures/between/2025-01-01/2025-01-07/1": [fixture],
            "fixtures/between/2025-01-01/2025-01-07/2": [fixture],
        }
    )

    outputs = ingest_sportmonks_national_team_history.ingest_national_team_history(
        ["1", "2"],
        client,  # type: ignore[arg-type]
        date_from="2025-01-01",
        date_to="2025-01-07",
        includes=[],
    )

    assert len(outputs["fixtures"]) == 1
    assert outputs["fixtures"]["provider_fixture_id"].iloc[0] == 100


def test_sportmonks_national_prefix_support_for_feature_builder(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir)
    for path in list(input_dir.glob("sportmonks_*.csv")):
        target = input_dir / path.name.replace("sportmonks_", "sportmonks_national_")
        target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")

    coverage = validate_sportmonks_data.validate_sportmonks_tables(input_dir, prefix="sportmonks_national")
    inventory = audit_sportmonks_data.build_inventory(input_dir, prefix="sportmonks_national")
    features, feature_coverage = build_sportmonks_team_match_features.build_team_match_features(
        input_dir,
        prefix="sportmonks_national",
    )

    assert len(coverage) == 6
    assert inventory.loc[inventory["table_name"].eq("fixtures"), "rows"].iloc[0] == 2
    assert len(features) == 4
    assert len(feature_coverage) == 4


def test_team_match_goals_use_fixture_scores_first(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    fixtures = pd.DataFrame(
        [
            {
                "provider": "sportmonks",
                "provider_fixture_id": "1",
                "date": "2025-01-01",
                "starting_at": "2025-01-01",
                "league_id": 1,
                "season_id": 1,
                "stage_id": 1,
                "round_id": 1,
                "group_id": pd.NA,
                "home_team_id": "10",
                "away_team_id": "20",
                "home_team_name": "A",
                "away_team_name": "B",
                "home_score": 2,
                "away_score": 1,
                "score_source": "scores",
                "score_status": "CURRENT",
                "state_id": 5,
                "state_name": "Full Time",
                "venue_id": pd.NA,
                "has_lineups": False,
                "has_statistics": True,
                "has_xg": False,
                "has_pressure": False,
            }
        ],
        columns=FIXTURE_COLUMNS,
    )
    stats = pd.DataFrame(
        [
            {"provider": "sportmonks", "provider_fixture_id": "1", "team_id": "10", "team_name": "A", "statistic_type_id": 1, "statistic_name": "Goals", "value": 9, "period": "ALL", "source": "sportmonks"},
            {"provider": "sportmonks", "provider_fixture_id": "1", "team_id": "20", "team_name": "B", "statistic_type_id": 1, "statistic_name": "Goals", "value": 9, "period": "ALL", "source": "sportmonks"},
        ],
        columns=STATISTICS_COLUMNS,
    )
    fixtures.to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    stats.to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "player_id", "player_name", "position_id", "position_name", "jersey_number", "formation_position", "starter", "minutes_played"]).to_csv(input_dir / "sportmonks_lineups.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "xg", "xg_first_half", "xg_second_half", "source", "coverage_score"]).to_csv(input_dir / "sportmonks_xg_team.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "minute", "team_id", "team_name", "pressure_value", "source"]).to_csv(input_dir / "sportmonks_pressure.csv", index=False)
    features, _ = build_sportmonks_team_match_features.build_team_match_features(input_dir)
    home = features[features["home_away"].eq("home")].iloc[0]
    away = features[features["home_away"].eq("away")].iloc[0]
    assert home["goals_for"] == 2
    assert home["goals_against"] == 1
    assert away["goals_for"] == 1
    assert away["goals_against"] == 2
    assert home["goals_source"] == "scores"


def test_team_match_goals_statistics_fallback_when_fixture_scores_missing(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir)
    features, _ = build_sportmonks_team_match_features.build_team_match_features(input_dir)
    home = features[(features["provider_fixture_id"].astype(str).eq("100")) & features["home_away"].eq("home")].iloc[0]
    assert home["goals_for"] == 2
    assert home["goals_against"] == 1
    assert home["goals_source"] == "statistics"


def test_merge_sportmonks_features_uses_mapping_id_and_disables_exact_fallback(tmp_path: Path) -> None:
    fixtures = pd.DataFrame([{"fixture_id": "f1", "team_a": "Argentina", "team_b": "Brazil", "stage": "group"}])
    rolling = pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_id": "10",
                "team_name": "Argentina",
                "prior_matches": 2,
                "goals_for_per_match": 2.0,
                "sportmonks_coverage_score": 0.6,
                "source": "sportmonks",
            },
            {
                "date": "2025-01-01",
                "team_id": "20",
                "team_name": "Brazil",
                "prior_matches": 2,
                "goals_for_per_match": 1.0,
                "sportmonks_coverage_score": 0.6,
                "source": "sportmonks",
            },
        ]
    )
    mapping = pd.DataFrame(
        [
            {"canonical_team": "Argentina", "sportmonks_team_id": "10", "sportmonks_team_name": "Argentina", "mapping_status": "accepted"},
            {"canonical_team": "Brazil", "sportmonks_team_id": "20", "sportmonks_team_name": "Brazil", "mapping_status": "accepted"},
        ]
    )
    fixtures_path = tmp_path / "fixtures.csv"
    rolling_path = tmp_path / "rolling.csv"
    mapping_path = tmp_path / "mapping.csv"
    fixtures.to_csv(fixtures_path, index=False)
    rolling.to_csv(rolling_path, index=False)
    mapping.to_csv(mapping_path, index=False)

    without_mapping = merge_sportmonks_features.merge_sportmonks_features(rolling_path, fixtures_path)
    with_mapping = merge_sportmonks_features.merge_sportmonks_features(
        rolling_path,
        fixtures_path,
        team_mapping=mapping_path,
    )

    assert without_mapping["sportmonks_team_a_coverage_score"].iloc[0] == 0.0
    assert with_mapping["sportmonks_team_a_id"].iloc[0] == "10"
    assert with_mapping["sportmonks_team_a_coverage_score"].iloc[0] == 0.6
    assert with_mapping["sportmonks_team_b_mapping_status"].iloc[0] == "accepted"


def test_merge_sportmonks_features_output_does_not_overwrite_base_fixture_input(tmp_path: Path) -> None:
    fixtures_path = tmp_path / "fixture_prediction_input.csv"
    rolling_path = tmp_path / "rolling.csv"
    output_path = tmp_path / "fixture_prediction_input_sportmonks_national_enriched.csv"
    original = "fixture_id,team_a,team_b,stage\nf1,Argentina,Brazil,group\n"
    fixtures_path.write_text(original, encoding="utf-8")
    pd.DataFrame(columns=["date", "team_id", "team_name", "sportmonks_coverage_score", "source"]).to_csv(rolling_path, index=False)

    merge_sportmonks_features.main(
        [
            "--rolling-features",
            str(rolling_path),
            "--fixture-input",
            str(fixtures_path),
            "--output",
            str(output_path),
        ]
    )

    assert fixtures_path.read_text(encoding="utf-8") == original
    assert output_path.exists()


def test_report_sportmonks_wc_team_coverage_marks_zero_coverage(tmp_path: Path) -> None:
    fixtures = pd.DataFrame([{"fixture_id": "f1", "team_a": "Argentina", "team_b": "Brazil", "stage": "group"}])
    mapping = pd.DataFrame(
        [{"canonical_team": "Argentina", "sportmonks_team_id": "10", "sportmonks_team_name": "Argentina", "mapping_status": "accepted"}]
    )
    rolling = pd.DataFrame(
        [{"date": "2025-01-01", "team_id": "10", "team_name": "Argentina", "prior_matches": 0, "sportmonks_coverage_score": 0.0}]
    )
    fixtures_path = tmp_path / "fixtures.csv"
    mapping_path = tmp_path / "mapping.csv"
    rolling_path = tmp_path / "rolling.csv"
    fixtures.to_csv(fixtures_path, index=False)
    mapping.to_csv(mapping_path, index=False)
    rolling.to_csv(rolling_path, index=False)

    markdown, coverage = report_sportmonks_wc_team_coverage.build_wc_team_coverage_report(
        fixtures_path,
        mapping_path,
        rolling_path,
    )

    assert "- teams with zero coverage: `2`" in markdown
    assert coverage["manual_review_needed"].sum() == 1


def test_sportmonks_national_workflow_outputs_do_not_contain_api_token(tmp_path: Path) -> None:
    token = "secret-token-should-not-appear"
    client = _FakeSportmonksClient(
        {
            "teams/search/Argentina": [
                {"id": 10, "name": "Argentina", "country": {"id": 1, "name": "Argentina"}, "type": "national"},
            ]
        }
    )
    candidates, coverage = discover_sportmonks_national_teams.discover_candidates_for_teams(
        ["Argentina"],
        client,  # type: ignore[arg-type]
    )
    candidate_path = tmp_path / "candidates.csv"
    coverage_path = tmp_path / "coverage.csv"
    candidates.to_csv(candidate_path, index=False)
    coverage.to_csv(coverage_path, index=False)

    assert token not in candidate_path.read_text(encoding="utf-8")
    assert token not in coverage_path.read_text(encoding="utf-8")


def test_sportmonks_token_comes_from_env_and_is_never_printed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "secret-token")

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        assert parse_qs(urlparse(url).query)["api_token"] == ["secret-token"]
        return SportmonksResponse(status=200, payload={"data": []}, headers={})

    client = SportmonksClient(transport=transport, usage_log_path=tmp_path / "usage.csv")
    client.get("fixtures", paginate=False)

    captured = capsys.readouterr()
    assert "secret-token" not in captured.out
    assert "secret-token" not in captured.err
    assert "secret-token" not in (tmp_path / "usage.csv").read_text(encoding="utf-8")


def test_sportmonks_client_sends_api_headers_without_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "secret-token")
    seen_headers: dict[str, str] = {}

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        seen_headers.update(headers)
        return SportmonksResponse(status=200, payload={"data": []}, headers={})

    client = SportmonksClient(transport=transport, usage_log_path=tmp_path / "usage.csv")
    client.get("fixtures", paginate=False)

    assert seen_headers["Accept"] == "application/json"
    assert "WorldCup_ML" in seen_headers["User-Agent"]
    assert "secret-token" not in str(seen_headers)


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


def test_sportmonks_client_paginates_when_next_page_is_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    seen_pages: list[str] = []

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        page = parse_qs(urlparse(url).query).get("page", ["1"])[0]
        seen_pages.append(page)
        next_page = "https://api.sportmonks.com/v3/football/fixtures?page=2" if page == "1" else None
        return SportmonksResponse(
            status=200,
            payload={"data": [{"id": int(page)}], "pagination": {"next_page": next_page}},
            headers={},
        )

    client = SportmonksClient(transport=transport, usage_log_path=tmp_path / "usage.csv")
    pages = client.get("fixtures", paginate=True)

    assert seen_pages == ["1", "2"]
    assert [page["data"][0]["id"] for page in pages] == [1, 2]


def test_sportmonks_client_retries_429_and_scrubs_raw_token_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    statuses = [429, 200]

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        status = statuses.pop(0)
        return SportmonksResponse(
            status=status,
            payload={"data": [], "api_token": "echoed-token", "nested": {"secret_key": "value"}},
            headers={},
        )

    client = SportmonksClient(
        transport=transport,
        raw_output_dir=tmp_path / "raw",
        usage_log_path=tmp_path / "usage.csv",
        backoff_seconds=0,
    )
    client.get("fixtures", paginate=False)

    raw_payload = json.loads((tmp_path / "raw" / "fixtures_page_1.json").read_text(encoding="utf-8"))
    assert raw_payload["api_token"] == "[REDACTED]"
    assert raw_payload["nested"]["secret_key"] == "[REDACTED]"
    usage = pd.read_csv(tmp_path / "usage.csv")
    assert usage["status"].tolist() == [429, 200]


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
api_token_env: MISSING_SPORTMONKS_TEST_TOKEN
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


def test_ingest_sportmonks_loads_token_from_dotenv_without_overriding_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("SPORTMONKS_API_TOKEN=from-dotenv\nOTHER=value\n", encoding="utf-8")
    monkeypatch.delenv("MISSING_SPORTMONKS_TEST_TOKEN", raising=False)

    assert ingest_sportmonks._load_env_key_from_dotenv("SPORTMONKS_API_TOKEN", dotenv) is True
    assert os.environ["SPORTMONKS_API_TOKEN"] == "from-dotenv"

    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "from-shell")
    assert ingest_sportmonks._load_env_key_from_dotenv("SPORTMONKS_API_TOKEN", dotenv) is False
    assert os.environ["SPORTMONKS_API_TOKEN"] == "from-shell"


def test_ingest_sportmonks_no_includes_dry_run_omits_include_param(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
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

    ingest_sportmonks.main(["--config", str(config), "--season-id", "2025", "--dry-run", "--no-includes"])

    out = capsys.readouterr().out
    assert "fixtures/seasons/2025" in out
    assert "include=" not in out


def test_ingest_sportmonks_include_set_and_custom_include_resolution(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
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

    ingest_sportmonks.main(["--config", str(config), "--season-id", "2025", "--include-set", "statistics", "--dry-run"])
    out = capsys.readouterr().out
    assert "resolved include: statistics" in out
    assert "include=statistics" in out

    ingest_sportmonks.main(["--config", str(config), "--season-id", "2025", "--include", "participants;scores", "--dry-run"])
    out = capsys.readouterr().out
    assert "resolved include: participants;scores" in out

    with pytest.raises(ValueError, match="Forbidden Sportmonks"):
        ingest_sportmonks.main(["--config", str(config), "--season-id", "2025", "--include", "odds", "--dry-run"])


def test_sportmonks_default_config_keeps_raw_output_off() -> None:
    config = ingest_sportmonks._load_config("configs/providers/sportmonks.yaml")

    assert config["raw_output_dir"] is None


def test_ingest_sportmonks_real_planned_output_is_redacted_and_requires_token(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MISSING_SPORTMONKS_TEST_TOKEN", raising=False)
    config = tmp_path / "sportmonks.yaml"
    config.write_text(
        """
base_url: "https://api.sportmonks.com/v3/football"
api_token_env: MISSING_SPORTMONKS_TEST_TOKEN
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

    with pytest.raises(RuntimeError, match="MISSING_SPORTMONKS_TEST_TOKEN"):
        ingest_sportmonks.main(["--config", str(config), "--season-id", "2025"])

    out = capsys.readouterr().out
    assert "planned endpoint" in out
    assert "dry-run endpoint" not in out
    assert "api_token" not in out


def test_sportmonks_client_reports_http_status_without_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from urllib.error import HTTPError

    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "secret-token")

    def transport(url: str, headers: dict[str, str]) -> SportmonksResponse:
        fp = BytesIO(b'{"message":"Forbidden trial access","api_token":"secret-token"}')
        raise HTTPError(url, 403, "Forbidden", hdrs=None, fp=fp)

    client = SportmonksClient(transport=transport, usage_log_path=tmp_path / "usage.csv")

    with pytest.raises(RuntimeError) as excinfo:
        client.get("fixtures/seasons/bad", paginate=False)

    message = str(excinfo.value)
    assert "HTTP 403" in message
    assert "Forbidden trial access" in message
    assert "secret-token" not in message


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


def test_sportmonks_transform_handles_nested_data_dicts_and_type_data_names() -> None:
    record = _fixture(with_xg=False, with_pressure=False)
    record["participants"] = {"data": {"id": 1, "name": "Home FC", "meta": {"location": "home"}}}
    record["statistics"] = {
        "data": {
            "participant": {"data": {"id": 1}},
            "type": {"data": {"id": 55, "name": "Shots"}},
            "data": {"value": "12"},
        }
    }
    record["xg"] = {"data": {"participant_id": 1, "value": 0.7}}
    record["pressureIndex"] = {"data": {"minute": 8, "participant_id": 1, "pressure": 14}}

    fixtures = fixtures_frame([record])
    stats = fixture_statistics_frame([record])
    xg = xg_team_frame([record])
    pressure = pressure_frame([record])

    assert fixtures.loc[0, "home_team_id"] == 1
    assert stats.loc[0, "statistic_name"] == "Shots"
    assert stats.loc[0, "value"] == "12"
    assert xg.loc[0, "xg"] == 0.7
    assert pressure.loc[0, "pressure_value"] == 14


def test_sportmonks_transform_accepts_include_data_wrappers_and_casing_variants() -> None:
    record = _fixture(with_xg=False, with_pressure=False)
    record["participants"] = {"data": record["participants"]}
    record["xgFixture"] = {"data": [{"participant_id": 1, "xg": 0.9}]}
    record["Pressure"] = {"data": [{"minute": 3, "participant_id": 1, "value": 12}]}

    fixtures = fixtures_frame([record])
    xg = xg_team_frame([record])
    pressure = pressure_frame([record])

    assert fixtures.loc[0, "home_team_name"] == "Home FC"
    assert bool(fixtures.loc[0, "has_xg"]) is True
    assert bool(fixtures.loc[0, "has_pressure"]) is True
    assert xg.loc[0, "xg"] == 0.9
    assert pressure.loc[0, "pressure_value"] == 12


def test_sportmonks_xg_fixture_filters_to_expected_goals_only() -> None:
    record = _fixture(with_xg=False, with_pressure=False)
    record["xGFixture"] = [
        {
            "participant_id": 1,
            "type_id": 34,
            "data": {"value": 11},
            "type": {"developer_name": "CORNERS", "name": "Corners", "code": "corners"},
        },
        {
            "participant_id": 1,
            "type_id": 5304,
            "data": {"value": 0.66},
            "type": {"developer_name": "EXPECTED_GOALS", "name": "Expected Goals (xG)", "code": "expected-goals"},
        },
        {
            "participant_id": 1,
            "type_id": 7939,
            "data": {"value": 1.31},
            "type": {"developer_name": "EXPECTED_POINTS", "name": "Expected Points (xPTS)", "code": "expected-points"},
        },
    ]

    xg = xg_team_frame([record])

    assert len(xg) == 1
    assert xg.loc[0, "xg"] == 0.66


def test_sportmonks_pressure_transform_accepts_alternate_numeric_value_keys() -> None:
    record = _fixture(with_xg=False, with_pressure=False)
    record["pressure"] = [{"minute": 3, "participant_id": 1, "pressure": 18}]

    pressure = pressure_frame([record])

    assert pressure.loc[0, "pressure_value"] == 18


def test_sportmonks_payload_shape_helpers_summarize_includes() -> None:
    payload = {"data": [_fixture()]}

    shape = summarize_payload_shape(payload)

    assert shape["records"] == 1
    assert "data" in shape["top_level_keys"]
    assert "participants" in nested_keys_seen([_fixture()])
    presence = include_presence_summary([_fixture()])
    assert presence["has_statistics"] is True
    assert presence["has_lineups"] is True
    assert presence["has_xg"] is True
    assert presence["has_pressure"] is True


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


def test_sportmonks_allows_odds_availability_flags_without_ingesting_them() -> None:
    record = _fixture()
    record["has_odds"] = True
    record["has_premium_odds"] = False

    outputs = transform_all([record])

    assert "has_odds" not in outputs["fixtures"].columns
    assert "has_premium_odds" not in outputs["fixtures"].columns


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


def test_validate_sportmonks_data_rejects_duplicate_fixtures_and_bad_pressure(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    fixtures = fixtures_frame([_fixture()])
    pd.concat([fixtures, fixtures], ignore_index=True).to_csv(input_dir / "sportmonks_fixtures.csv", index=False)

    with pytest.raises(ValueError, match="Duplicate Sportmonks fixture rows"):
        validate_sportmonks_data.validate_sportmonks_tables(input_dir)

    fixtures.to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    pressure = pressure_frame([_fixture()])
    pressure["pressure_value"] = pressure["pressure_value"].astype(object)
    pressure.loc[0, "pressure_value"] = "bad"
    pressure.to_csv(input_dir / "sportmonks_pressure.csv", index=False)

    with pytest.raises(ValueError, match="pressure_value"):
        validate_sportmonks_data.validate_sportmonks_tables(input_dir)


def test_validate_sportmonks_data_allows_pressure_rows_with_missing_values(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    fixtures = fixtures_frame([_fixture()])
    fixtures.to_csv(input_dir / "sportmonks_fixtures.csv", index=False)
    pd.DataFrame(columns=STATISTICS_COLUMNS).to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)
    pd.DataFrame(columns=[
        "provider",
        "provider_fixture_id",
        "team_id",
        "team_name",
        "player_id",
        "player_name",
        "position_id",
        "position_name",
        "jersey_number",
        "formation_position",
        "starter",
        "minutes_played",
    ]).to_csv(input_dir / "sportmonks_lineups.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "xg", "xg_first_half", "xg_second_half", "source", "coverage_score"]).to_csv(input_dir / "sportmonks_xg_team.csv", index=False)
    pd.DataFrame(columns=["provider", "provider_fixture_id", "team_id", "team_name", "player_id", "player_name", "xg", "source", "coverage_score"]).to_csv(input_dir / "sportmonks_xg_player.csv", index=False)
    pressure = pressure_frame([_fixture()])
    pressure["pressure_value"] = pd.NA
    pressure.to_csv(input_dir / "sportmonks_pressure.csv", index=False)

    coverage = validate_sportmonks_data.validate_sportmonks_tables(input_dir)

    pressure_row = coverage[coverage["entity"].eq("pressure")].iloc[0]
    assert pressure_row["coverage_score"] == 0.0
    assert "without numeric pressure values" in pressure_row["notes"]


def test_sportmonks_transform_rejects_nested_betting_fields() -> None:
    payload = [{"id": 1, "nested": {"bookmaker_market": "blocked"}}]

    with pytest.raises(ValueError, match="forbidden odds/betting"):
        transform_all(payload)


def test_sportmonks_probe_refuses_unscoped_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    args = probe_sportmonks_api.build_parser().parse_args(["--max-calls", "1", "--no-raw"])

    with pytest.raises(ValueError, match="Refusing broad Sportmonks probe"):
        probe_sportmonks_api.run_probe(args)


def test_sportmonks_probe_report_generation_from_mocked_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "secret-token")
    config = tmp_path / "sportmonks.yaml"
    config.write_text(
        """
base_url: "https://api.sportmonks.com/v3/football"
api_token_env: SPORTMONKS_API_TOKEN
processed_output_dir: processed
include:
  fixtures: []
""",
        encoding="utf-8",
    )

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

        def token(self) -> str:
            return "secret-token"

        def get(self, endpoint: str, *, params=None, includes=None, entity=None, paginate=True):
            if "forbidden" in endpoint:
                raise RuntimeError("HTTP 403 api_token secret-token")
            fixture = _fixture()
            fixture["id"] = 100
            if includes == ["statistics"]:
                fixture = {"id": 100, "statistics": {"data": [{"participant_id": 1, "type": {"data": {"name": "Shots"}}, "data": {"value": 9}}]}}
            elif includes == ["lineups"]:
                fixture = {"id": 100, "lineups": {"data": [{"team_id": 1, "player_id": 1}]}}
            return [{"data": [fixture]}]

    monkeypatch.setattr(probe_sportmonks_api, "SportmonksClient", FakeClient)
    args = probe_sportmonks_api.build_parser().parse_args(
        [
            "--config",
            str(config),
            "--fixture-ids",
            "100",
            "--sample-size",
            "1",
            "--max-calls",
            "5",
            "--no-raw",
            "--output",
            str(tmp_path / "probe.csv"),
            "--json-summary",
            str(tmp_path / "summary.json"),
            "--shape-output",
            str(tmp_path / "shape.csv"),
        ]
    )

    report, shape_report, summary = probe_sportmonks_api.run_probe(args)

    captured = capsys.readouterr()
    assert "secret-token" not in captured.out
    assert len(report) == 4
    assert len(shape_report) == 4
    assert summary["calls_made"] == 5
    assert report["has_statistics"].any()
    assert "secret-token" not in report.to_string()


def test_sportmonks_probe_optional_errors_become_diagnostics(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    config = tmp_path / "sportmonks.yaml"
    config.write_text("base_url: x\napi_token_env: SPORTMONKS_API_TOKEN\nprocessed_output_dir: processed\n", encoding="utf-8")

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            pass

        def token(self) -> str:
            return "token"

        def get(self, endpoint: str, *, params=None, includes=None, entity=None, paginate=True):
            if includes:
                raise RuntimeError("HTTP 403 Forbidden")
            return [{"data": [{"id": 100}]}]

    monkeypatch.setattr(probe_sportmonks_api, "SportmonksClient", FakeClient)
    args = probe_sportmonks_api.build_parser().parse_args(
        ["--config", str(config), "--fixture-ids", "100", "--sample-size", "1", "--max-calls", "3", "--no-raw"]
    )

    report, _, _ = probe_sportmonks_api.run_probe(args)

    errors = report[report["status"].eq("error")]
    assert not errors.empty
    assert "subscription/add-on" in errors["notes"].iloc[0]


def test_sportmonks_inventory_and_feature_readiness_from_normalized_tables(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir, include_xg=True, include_pressure=True)

    inventory = audit_sportmonks_data.build_inventory(input_dir)
    readiness = audit_sportmonks_data.build_feature_readiness(input_dir)

    fixtures = inventory[inventory["table_name"].eq("fixtures")].iloc[0]
    assert fixtures["rows"] == 2
    assert fixtures["unique_fixtures"] == 2
    assert fixtures["date_min"] == "2025-01-01"
    assert fixtures["date_max"] == "2025-01-08"
    assert bool(fixtures["has_data"]) is True
    families = set(readiness["feature_family"])
    assert {"fixtures_and_scores", "team_match_statistics", "team_xg", "pressure", "provider_coverage"} <= families
    assert bool(readiness.loc[readiness["feature_family"].eq("team_xg"), "usable_for_modeling"].iloc[0]) is True


def test_sportmonks_team_match_features_build_against_columns_and_missing_optional_data(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir, include_xg=False, include_lineups=False, include_pressure=False)

    features, coverage = build_sportmonks_team_match_features.build_team_match_features(input_dir)
    home = features[(features["provider_fixture_id"].astype(str).eq("100")) & (features["team_id"].astype(str).eq("1"))].iloc[0]

    assert list(features.columns) == build_sportmonks_team_match_features.TEAM_MATCH_COLUMNS
    assert len(features) == 4
    assert home["goals_for"] == 2
    assert home["goals_against"] == 1
    assert home["shots_for"] == 10
    assert home["shots_against"] == 8
    assert home["shots_on_target_for"] == 4
    assert home["shots_on_target_against"] == 3
    assert home["possession_pct_for"] == 55
    assert home["possession_pct_against"] == 45
    assert home["xg_source"] == "missing"
    assert bool(home["has_xg"]) is False
    assert bool(home["has_lineups"]) is False
    assert bool(home["has_pressure"]) is False
    assert coverage.loc[coverage["metric"].eq("xg"), "coverage_rate"].iloc[0] == 0.0


def test_sportmonks_team_match_features_do_not_guess_blank_statistic_names(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir)
    stats = pd.read_csv(input_dir / "sportmonks_fixture_statistics.csv")
    stats["statistic_name"] = pd.NA
    stats.to_csv(input_dir / "sportmonks_fixture_statistics.csv", index=False)

    features, coverage = build_sportmonks_team_match_features.build_team_match_features(input_dir)
    home = features[(features["provider_fixture_id"].astype(str).eq("100")) & (features["team_id"].astype(str).eq("1"))].iloc[0]

    assert bool(home["has_statistics"]) is True
    assert pd.isna(home["shots_for"])
    assert coverage.loc[coverage["metric"].eq("statistics"), "coverage_rate"].iloc[0] == 1.0


def test_sportmonks_team_match_features_include_xg_lineups_and_pressure_when_available(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir, include_xg=True, include_lineups=True, include_pressure=True)

    features, _ = build_sportmonks_team_match_features.build_team_match_features(input_dir)
    home = features[(features["provider_fixture_id"].astype(str).eq("100")) & (features["team_id"].astype(str).eq("1"))].iloc[0]

    assert home["xg_for"] == 1.4
    assert home["xg_against"] == 0.8
    assert home["lineup_players"] == 11
    assert home["starters_count"] == 11
    assert home["total_minutes_known"] == 990
    assert home["pressure_for"] == 44
    assert home["pressure_against"] == 22
    assert bool(home["has_xg"]) is True
    assert bool(home["has_lineups"]) is True
    assert bool(home["has_pressure"]) is True


def test_sportmonks_feature_build_rejects_odds_columns(tmp_path: Path) -> None:
    input_dir = tmp_path / "interim"
    _write_sportmonks_normalized_tables(input_dir)
    fixtures = pd.read_csv(input_dir / "sportmonks_fixtures.csv")
    fixtures["odds"] = 1.5
    fixtures.to_csv(input_dir / "sportmonks_fixtures.csv", index=False)

    with pytest.raises(ValueError, match="Forbidden odds/betting"):
        build_sportmonks_team_match_features.build_team_match_features(input_dir)


def test_sportmonks_rolling_features_use_only_prior_matches_and_as_of_cutoff(tmp_path: Path) -> None:
    team_match = tmp_path / "team_match.csv"
    pd.DataFrame(
        [
            {"date": "2025-01-01", "provider_fixture_id": "1", "team_id": "1", "team_name": "Home FC", "goals_for": 2, "goals_against": 1, "xg_for": 1.4, "xg_against": 0.8, "shots_for": 10, "shots_against": 8, "shots_on_target_for": 4, "shots_on_target_against": 3, "possession_pct_for": 55, "corners_for": 6, "corners_against": 4, "yellow_cards_for": 1, "red_cards_for": 0, "yellow_cards_against": 2, "red_cards_against": 0, "has_lineups": True, "has_xg": True, "has_pressure": False, "sportmonks_coverage_score": 0.8},
            {"date": "2025-01-08", "provider_fixture_id": "2", "team_id": "1", "team_name": "Home FC", "goals_for": 3, "goals_against": 2, "xg_for": 1.9, "xg_against": 1.1, "shots_for": 12, "shots_against": 9, "shots_on_target_for": 5, "shots_on_target_against": 4, "possession_pct_for": 60, "corners_for": 7, "corners_against": 2, "yellow_cards_for": 0, "red_cards_for": 0, "yellow_cards_against": 1, "red_cards_against": 1, "has_lineups": False, "has_xg": False, "has_pressure": False, "sportmonks_coverage_score": 0.4},
            {"date": "2026-07-01", "provider_fixture_id": "3", "team_id": "1", "team_name": "Home FC", "goals_for": 99, "goals_against": 99, "sportmonks_coverage_score": 1.0},
        ]
    ).to_csv(team_match, index=False)

    rolling = build_sportmonks_rolling_features.build_rolling_features(team_match, window_matches=5, as_of_date="2026-06-10")
    second = rolling[rolling["date"].eq("2025-01-08")].iloc[0]

    assert list(rolling.columns) == build_sportmonks_rolling_features.ROLLING_COLUMNS
    assert set(rolling["date"]) == {"2025-01-01", "2025-01-08"}
    assert rolling.loc[rolling["date"].eq("2025-01-01"), "prior_matches"].iloc[0] == 0
    assert second["prior_matches"] == 1
    assert second["goals_for_per_match"] == 2
    assert second["goals_against_per_match"] == 1
    assert second["xg_diff_per_match"] == 0.6
    assert bool(second["leakage_safe"]) is True


def test_sportmonks_merge_keeps_base_file_and_missing_team_coverage_zero(tmp_path: Path) -> None:
    fixtures = tmp_path / "fixture_prediction_input.csv"
    rolling = tmp_path / "rolling.csv"
    fixtures_frame = pd.DataFrame(
        [{"fixture_id": "f1", "date": "2026-06-11", "team_a": "Home FC", "team_b": "Missing FC"}]
    )
    fixtures_frame.to_csv(fixtures, index=False)
    original = fixtures.read_text(encoding="utf-8")
    pd.DataFrame(
        [
            {
                "date": "2025-01-08",
                "team_id": "1",
                "team_name": "Home FC",
                "prior_matches": 1,
                "goals_for_per_match": 2.0,
                "sportmonks_coverage_score": 0.8,
                "source": "sportmonks",
            }
        ]
    ).to_csv(rolling, index=False)

    enriched = merge_sportmonks_features.merge_sportmonks_features(
        rolling,
        fixtures,
        allow_exact_name_fallback=True,
        as_of_date="2026-06-10",
    )

    assert fixtures.read_text(encoding="utf-8") == original
    assert enriched.loc[0, "sportmonks_team_a_coverage_score"] == 0.8
    assert enriched.loc[0, "sportmonks_team_b_coverage_score"] == 0.0
    assert enriched.loc[0, "sportmonks_team_b_source"] == "missing"


def test_sportmonks_readiness_gate_with_full_coverage(tmp_path: Path) -> None:
    readiness = tmp_path / "readiness.csv"
    team_cov = tmp_path / "team_cov.csv"
    rolling = tmp_path / "rolling.csv"
    pd.DataFrame(
        [
            {"feature_family": "fixtures_and_scores", "fixture_coverage_rate": 1.0, "team_coverage_rate": 1.0, "usable_for_modeling": True},
            {"feature_family": "team_xg", "fixture_coverage_rate": 1.0, "team_coverage_rate": 1.0, "usable_for_modeling": True},
        ]
    ).to_csv(readiness, index=False)
    pd.DataFrame([{"metric": "xg", "coverage_rate": 1.0}]).to_csv(team_cov, index=False)
    pd.DataFrame([{"team_name": "A", "prior_matches": 2}]).to_csv(rolling, index=False)

    summary, report = check_sportmonks_feature_readiness.evaluate_readiness(readiness, team_cov, rolling)

    assert summary["pass_gate"] is True
    assert summary["status"] == "pass"
    assert "team_xg" in summary["usable_predictive_families"]
    assert "Sportmonks Feature Readiness" in report


def test_sportmonks_readiness_gate_with_fixtures_only(tmp_path: Path) -> None:
    readiness = tmp_path / "readiness.csv"
    team_cov = tmp_path / "team_cov.csv"
    rolling = tmp_path / "rolling.csv"
    pd.DataFrame(
        [
            {"feature_family": "fixtures_and_scores", "fixture_coverage_rate": 1.0, "team_coverage_rate": 0.0, "usable_for_modeling": True},
            {"feature_family": "team_xg", "fixture_coverage_rate": 0.0, "team_coverage_rate": 0.0, "usable_for_modeling": False},
        ]
    ).to_csv(readiness, index=False)
    pd.DataFrame([{"metric": "xg", "coverage_rate": 0.0}]).to_csv(team_cov, index=False)
    pd.DataFrame([{"team_name": "A", "prior_matches": 0}]).to_csv(rolling, index=False)

    summary, report = check_sportmonks_feature_readiness.evaluate_readiness(
        readiness,
        team_cov,
        rolling,
        allow_fixtures_only=True,
    )

    assert summary["status"] == "pass_low_value"
    assert "low-value" in report


def test_sportmonks_readiness_gate_missing_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        check_sportmonks_feature_readiness.evaluate_readiness(
            tmp_path / "missing.csv",
            tmp_path / "team.csv",
            tmp_path / "rolling.csv",
        )


def test_sportmonks_adjustment_zero_partial_and_cap() -> None:
    zero = compute_sportmonks_adjustment({"sportmonks_team_a_coverage_score": 0, "sportmonks_team_b_coverage_score": 1})
    assert zero.log_adjustment == 0
    assert zero.used is False

    partial = compute_sportmonks_adjustment(
        {
            "sportmonks_team_a_coverage_score": 0.5,
            "sportmonks_team_b_coverage_score": 0.5,
            "sportmonks_team_a_goals_for_per_match": 2.0,
            "sportmonks_team_b_goals_for_per_match": 1.0,
        }
    )
    full = compute_sportmonks_adjustment(
        {
            "sportmonks_team_a_coverage_score": 1.0,
            "sportmonks_team_b_coverage_score": 1.0,
            "sportmonks_team_a_goals_for_per_match": 2.0,
            "sportmonks_team_b_goals_for_per_match": 1.0,
        }
    )
    assert 0 < partial.log_adjustment < full.log_adjustment

    capped = compute_sportmonks_adjustment(
        {
            "sportmonks_team_a_coverage_score": 1.0,
            "sportmonks_team_b_coverage_score": 1.0,
            "sportmonks_team_a_goals_for_per_match": 100.0,
            "sportmonks_team_b_goals_for_per_match": 0.0,
        },
        SportmonksEnrichmentConfig(max_log_adjustment=0.02),
    )
    assert capped.log_adjustment == 0.02


def test_sportmonks_enriched_model_falls_back_without_columns() -> None:
    training = pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "neutral_site": True},
            {"date": "2025-01-02", "team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1, "neutral_site": True},
        ]
    )
    baseline = FeatureAwareBaselineModel().fit(training)
    sport = SportmonksEnrichedBaselineModel().fit(training)

    assert sport.predict_score_rates("A", "B", neutral_site=True) == baseline.predict_score_rates("A", "B", neutral_site=True)


def test_sportmonks_enriched_model_uses_columns_when_covered() -> None:
    training = pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "neutral_site": True},
            {"date": "2025-01-02", "team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1, "neutral_site": True},
        ]
    )
    model = SportmonksEnrichedBaselineModel().fit(training)
    context = pd.Series(
        {
            "team_a": "A",
            "team_b": "B",
            "sportmonks_team_a_coverage_score": 1.0,
            "sportmonks_team_b_coverage_score": 1.0,
            "sportmonks_team_a_goals_for_per_match": 2.0,
            "sportmonks_team_b_goals_for_per_match": 0.5,
        }
    )

    rows = model.predict_fixture_rows(pd.DataFrame([context]))

    assert bool(rows.loc[0, "sportmonks_adjustment_used"]) is True
    assert rows.loc[0, "sportmonks_log_adjustment"] > 0


def test_legacy_sportmonks_adapter_is_compatibility_wrapper(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SPORTMONKS_API_TOKEN", "token")
    adapter = SportmonksAdapter()

    assert adapter.check_available() is True
    assert adapter.source_metadata()["optional"] is True
    with pytest.raises(ValueError, match="requires an explicit endpoint"):
        adapter.fetch_raw()
    with pytest.raises(ValueError, match="deprecated"):
        adapter.normalize_raw(Path("raw.json"), Path("out.csv"))
