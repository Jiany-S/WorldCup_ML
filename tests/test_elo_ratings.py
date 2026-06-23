from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts import build_team_elo_ratings
from wc26.features.elo import (
    RATING_OUTPUT_COLUMNS,
    build_elo_snapshots,
    expected_score,
    goal_difference_multiplier,
    k_value_for_competition,
    update_elo_match,
)
from wc26.ingestion.ratings import load_team_ratings_csv


def _canonical_matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "competition": "Friendly",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 1,
                "goals_b": 0,
                "neutral_site": False,
                "source": "test",
                "source_match_id": "m1",
            },
            {
                "date": "2025-01-02",
                "competition": "FIFA World Cup",
                "team_a": "Mexico",
                "team_b": "Canada",
                "goals_a": 0,
                "goals_b": 2,
                "neutral_site": True,
                "source": "test",
                "source_match_id": "m2",
            },
            {
                "date": "2025-01-03",
                "competition": "Friendly",
                "team_a": "United States",
                "team_b": "Mexico",
                "goals_a": pd.NA,
                "goals_b": pd.NA,
                "neutral_site": True,
                "source": "test",
                "source_match_id": "m3",
            },
        ]
    )


def test_elo_math_uses_expected_score_goal_multiplier_and_k_values() -> None:
    assert expected_score(0) == pytest.approx(0.5)
    assert expected_score(400) == pytest.approx(0.9091, abs=0.0001)
    assert goal_difference_multiplier(1) == 1.0
    assert goal_difference_multiplier(2) == 1.5
    assert goal_difference_multiplier(4) == pytest.approx(15 / 8)
    assert k_value_for_competition("Friendly") == 20
    assert k_value_for_competition("World Cup qualification") == 40
    assert k_value_for_competition("FIFA World Cup") == 60


def test_update_elo_match_applies_home_advantage_only_when_not_neutral() -> None:
    neutral_a, _, neutral_delta = update_elo_match(
        1500,
        1500,
        1,
        0,
        competition="Friendly",
        neutral_site=True,
    )
    home_a, _, home_delta = update_elo_match(
        1500,
        1500,
        1,
        0,
        competition="Friendly",
        neutral_site=False,
    )

    assert neutral_delta == 10
    assert neutral_a == 1510
    assert home_delta < neutral_delta
    assert home_a < neutral_a


def test_build_elo_change_snapshots_emit_global_ranks_and_skip_missing_scores() -> None:
    out = build_elo_snapshots(_canonical_matches(), snapshot_frequency="changes")

    assert list(out.columns) == RATING_OUTPUT_COLUMNS
    assert len(out) == 4
    assert set(out["team"]) == {"United States", "Canada", "Mexico"}
    assert not out["last_match_id"].str.contains("m3").any()

    final_rows = out[out["date"].astype(str).eq("2025-01-02")]
    canada = final_rows.loc[final_rows["team"].eq("Canada")].iloc[0]
    mexico = final_rows.loc[final_rows["team"].eq("Mexico")].iloc[0]
    assert canada["rating"] > mexico["rating"]
    assert canada["rating_rank"] < mexico["rating_rank"]


def test_build_elo_change_snapshots_keep_one_team_snapshot_per_date() -> None:
    matches = pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "competition": "Friendly",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 1,
                "goals_b": 0,
                "neutral_site": True,
            },
            {
                "date": "2025-01-01",
                "competition": "Friendly",
                "team_a": "A",
                "team_b": "C",
                "goals_a": 0,
                "goals_b": 1,
                "neutral_site": True,
            },
        ]
    )

    out = build_elo_snapshots(matches, snapshot_frequency="changes")

    assert not out.duplicated(["date", "team"]).any()
    assert len(out[out["team"].eq("A")]) == 1
    assert out.loc[out["team"].eq("A"), "matches_played"].iloc[0] == 2


def test_build_elo_output_start_date_warms_up_history_before_writing() -> None:
    out = build_elo_snapshots(_canonical_matches(), output_start_date="2025-01-02")

    assert set(out["date"].astype(str)) == {"2025-01-02"}
    assert out.loc[out["team"].eq("Canada"), "matches_played"].iloc[0] == 2


def test_build_elo_yearly_and_custom_snapshots() -> None:
    yearly = build_elo_snapshots(_canonical_matches(), snapshot_frequency="yearly")
    assert set(yearly["date"].astype(str)) == {"2025-12-31"}
    assert set(yearly["team"]) == {"United States", "Canada", "Mexico"}

    custom = build_elo_snapshots(
        _canonical_matches(),
        snapshot_dates=pd.DataFrame([{"snapshot_date": "2026-06-10", "label": "pre_tournament_cutoff"}]),
    )
    assert set(custom["date"].astype(str)) == {"2026-06-10"}
    assert set(custom["snapshot_label"]) == {"pre_tournament_cutoff"}
    assert set(custom["team"]) == {"United States", "Canada", "Mexico"}


def test_build_team_elo_ratings_script_writes_ingestable_ratings(tmp_path: Path) -> None:
    matches = tmp_path / "results.csv"
    pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "home_team": "USA",
                "away_team": "Canada",
                "home_score": 1,
                "away_score": 0,
                "tournament": "Friendly",
                "neutral": False,
            },
            {
                "date": "2026-06-11",
                "home_team": "USA",
                "away_team": "Mexico",
                "home_score": 0,
                "away_score": 2,
                "tournament": "Friendly",
                "neutral": True,
            },
        ]
    ).to_csv(matches, index=False)
    config = tmp_path / "data_sources.yaml"
    config.write_text(
        "\n".join(
            [
                "international_results:",
                "  source_name: test_results",
                "team_aliases:",
                "  USA: United States",
                "artifacts:",
                "  overwrite: true",
            ]
        ),
        encoding="utf-8",
    )
    output = tmp_path / "team_ratings.csv"

    build_team_elo_ratings.main(
        [
            "--config",
            str(config),
            "--matches",
            str(matches),
            "--output",
            str(output),
            "--end-date",
            "2026-06-10",
        ]
    )

    raw = pd.read_csv(output)
    assert set(RATING_OUTPUT_COLUMNS).issubset(raw.columns)
    assert set(raw["team"]) == {"United States", "Canada"}
    assert set(raw["source"]) == {"elo"}
    assert set(raw["rating_type"]) == {"elo_internal"}

    canonical = load_team_ratings_csv(output, as_of_date="2026-06-10")
    assert set(canonical["team"]) == {"United States", "Canada"}
    assert "Mexico" not in set(canonical["team"])
