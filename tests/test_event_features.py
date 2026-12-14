from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts import build_xg_features
from scripts.merge_event_features import merge_event_features
from wc26.evaluation.backtesting import run_chronological_backtest
from wc26.features.xg import build_shots_with_xg, build_team_event_features, distance_to_goal, shot_angle
from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.ingestion.events import looks_like_template, validate_events_frame


def _events() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "match_id": "m1",
                "date": "2025-01-01",
                "team": "A",
                "opponent": "B",
                "player": "A1",
                "event_type": "Shot",
                "period": 1,
                "timestamp_seconds": 600,
                "x": 108,
                "y": 40,
                "end_x": 120,
                "end_y": 40,
                "outcome": "Goal",
                "body_part": "Right Foot",
                "is_shot": True,
                "is_goal": True,
                "source": "unit",
                "shot_type": "Open Play",
                "play_pattern": "Regular Play",
            },
            {
                "match_id": "m1",
                "date": "2025-01-01",
                "team": "B",
                "opponent": "A",
                "player": "B1",
                "event_type": "Shot",
                "period": 1,
                "timestamp_seconds": 900,
                "x": 100,
                "y": 30,
                "end_x": 120,
                "end_y": 40,
                "outcome": "Saved",
                "body_part": "Head",
                "is_shot": "true",
                "is_goal": "false",
                "source": "unit",
                "shot_type": "Open Play",
                "play_pattern": "Regular Play",
            },
            {
                "match_id": "m2",
                "date": "2025-02-01",
                "team": "A",
                "opponent": "C",
                "player": "A2",
                "event_type": "Pass",
                "period": 1,
                "timestamp_seconds": 300,
                "x": 40,
                "y": 40,
                "end_x": 70,
                "end_y": 42,
                "outcome": "Complete",
                "body_part": "Right Foot",
                "is_shot": False,
                "is_goal": False,
                "source": "unit",
            },
            {
                "match_id": "m3",
                "date": "2026-06-11",
                "team": "A",
                "opponent": "D",
                "player": "A3",
                "event_type": "Shot",
                "period": 1,
                "timestamp_seconds": 500,
                "x": 119,
                "y": 40,
                "end_x": 120,
                "end_y": 40,
                "outcome": "Goal",
                "body_part": "Right Foot",
                "is_shot": True,
                "is_goal": True,
                "source": "unit",
            },
        ]
    )


def test_event_schema_validation_rejects_bad_coordinates_and_template_rows() -> None:
    report = validate_events_frame(_events(), strict=True)
    assert not report["blocking_for_report"].astype(bool).any()

    bad = _events().copy()
    bad.loc[0, "x"] = 121
    with pytest.raises(ValueError, match="Event data validation failed"):
        validate_events_frame(bad, strict=True)

    template = _events().copy()
    template.loc[0, "team"] = "Example Team"
    with pytest.raises(ValueError, match="template/example"):
        validate_events_frame(template, strict=True)


def test_event_schema_validation_rejects_missing_or_self_opponents() -> None:
    missing = _events().copy()
    missing.loc[0, "opponent"] = pd.NA
    with pytest.raises(ValueError, match="Event data validation failed"):
        validate_events_frame(missing, strict=True)

    same = _events().copy()
    same.loc[0, "opponent"] = "A"
    with pytest.raises(ValueError, match="Event data validation failed"):
        validate_events_frame(same, strict=True)


def test_looks_like_template_large_frame_uses_bounded_scan_without_stack(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_stack(self: pd.DataFrame, *args: object, **kwargs: object) -> pd.Series:
        raise AssertionError("looks_like_template must not stack a large dataframe")

    monkeypatch.setattr(pd.DataFrame, "stack", fail_stack)
    large = pd.DataFrame({f"col_{idx}": ["regular event"] * 3000 for idx in range(10)})

    assert looks_like_template(large) is False

    with_marker = large.copy()
    with_marker.loc[10, "col_3"] = "template row"

    assert looks_like_template(with_marker) is True


def test_xg_distance_angle_and_probability_range() -> None:
    assert distance_to_goal(120, 40) == pytest.approx(0.0)
    assert shot_angle(110, 40) > shot_angle(80, 40)

    shots = build_shots_with_xg(_events())
    assert len(shots) == 3
    assert shots["xg"].between(0, 1).all()
    assert shots.loc[shots["outcome"].eq("Goal"), "xg"].max() > 0


def test_team_event_features_are_prior_rolling_and_cutoff_safe() -> None:
    events = _events()
    features = build_team_event_features(events, window_matches=2, end_date="2026-06-10")

    assert "2026-06-11" not in set(features["date"].astype(str))
    a_first = features[(features["team"].eq("A")) & (features["date"].astype(str).eq("2025-01-01"))].iloc[0]
    a_second = features[(features["team"].eq("A")) & (features["date"].astype(str).eq("2025-02-01"))].iloc[0]
    assert a_first["event_matches"] == 0
    assert a_first["xg_for_per90"] == 0
    assert a_second["event_matches"] == 1
    assert a_second["xg_for_per90"] > 0


def test_same_day_event_snapshots_exclude_all_of_that_days_games() -> None:
    events = _events()
    events.loc[events.match_id.eq("m2"), "date"] = "2025-01-01"
    features = build_team_event_features(events, window_matches=2)
    first_day = features.loc[features.team.eq("A") & features.date.astype(str).eq("2025-01-01")]
    assert first_day.event_matches.tolist() == [0]
    assert features.loc[features.team.eq("A"), "event_matches"].tolist() == [0, 2]


def test_generic_backtest_preserves_prior_event_and_opponent_features() -> None:
    snapshots = build_team_event_features(_events(), window_matches=2)
    games = pd.DataFrame(dict(date=["2025-01-01", "2025-02-01"], team_a="A", team_b="B",
                              goals_a=[1, 2], goals_b=0, opp_adjusted_attack_a=.6,
                              opp_adjusted_attack_b=.2, opp_adjusted_defense_a=.3,
                              opp_adjusted_defense_b=.7, neutral_site=True))
    merged = merge_event_features(games, snapshots)
    model = DynamicBayesianTeamModel()
    expected = model._raw_covariates(merged)
    assert expected.shape == (2, 6) and expected.xg_diff_a_minus_b.iloc[1] != 0

    class Probe:
        def fit(self, train):
            pd.testing.assert_frame_equal(model._raw_covariates(train), expected.iloc[:1])
            return self

        def predict_match_outcome_probs(self, a, b, *, neutral_site, context):
            assert "goals_a" not in context and "xg_a" not in context
            observed = model._raw_covariates(pd.DataFrame([context.to_dict()]))
            pd.testing.assert_frame_equal(observed, expected.iloc[1:].reset_index(drop=True))
            return dict(team_a_win=.5, draw=.25, team_b_win=.25)

        def predict_score_rates(self, a, b, *, neutral_site, context):
            return 1., .5

    run_chronological_backtest(merged, Probe, ["2025-02-01"])
    # A current-match xG difference must never override the prior per-team snapshots.
    run_chronological_backtest(merged.assign(xg_a=99, xg_diff_a_minus_b=99), Probe, ["2025-02-01"])


def test_event_feature_merge_creates_expected_match_and_fixture_columns() -> None:
    team_features = build_team_event_features(_events(), window_matches=2, end_date="2026-06-10")
    rows = pd.DataFrame(
        [
            {"date": "2025-02-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"date": "2026-06-12", "team_a": "A", "team_b": "B", "fixture_id": "fixture_1"},
        ]
    )

    historical = merge_event_features(rows.iloc[[0]].copy(), team_features)
    fixture = merge_event_features(rows.iloc[[1]].copy(), team_features, as_of_date="2026-06-10")

    expected = {
        "team_a_xg_for_per90",
        "team_b_xg_for_per90",
        "team_a_xg_against_per90",
        "team_b_xg_against_per90",
        "xg_diff_a_minus_b",
        "shot_volume_diff_a_minus_b",
        "tempo_diff_a_minus_b",
        "event_coverage_diff_a_minus_b",
    }
    assert expected.issubset(historical.columns)
    assert expected.issubset(fixture.columns)


def test_build_xg_features_cli_streams_drops_invalid_rows_and_writes_outputs(tmp_path: Path) -> None:
    events = _events()
    missing_date = events.iloc[[0]].copy()
    missing_date["match_id"] = "missing_date"
    missing_date["date"] = pd.NA
    bad_coord = events.iloc[[0]].copy()
    bad_coord["match_id"] = "bad_coord"
    bad_coord["x"] = 130
    input_path = tmp_path / "events.csv"
    shots_output = tmp_path / "shots.csv"
    team_output = tmp_path / "team_events.csv"
    pd.concat([events, missing_date, bad_coord], ignore_index=True).to_csv(input_path, index=False)

    build_xg_features.main(
        [
            "--events",
            str(input_path),
            "--shots-output",
            str(shots_output),
            "--team-output",
            str(team_output),
            "--chunksize",
            "2",
            "--end-date",
            "2026-06-10",
        ]
    )

    shots = pd.read_csv(shots_output)
    team_features = pd.read_csv(team_output)
    progress = pd.read_json(build_xg_features._progress_path_for(team_output), typ="series")

    assert list(shots.columns) == build_xg_features.SHOT_OUTPUT_COLUMNS
    assert list(team_features.columns) == build_xg_features.TEAM_EVENT_FEATURE_COLUMNS
    assert set(shots["match_id"].astype(str)) == {"m1"}
    assert "missing_date" not in set(team_features["match_id"]) if "match_id" in team_features.columns else True
    assert int(progress["dropped_missing_date_rows"]) == 1
    assert int(progress["dropped_invalid_coordinate_rows"]) == 1


def test_build_xg_features_cli_can_resume_from_chunk_state(tmp_path: Path) -> None:
    events = _events().iloc[:3].copy()
    events["provider_event_id"] = ["e1", "e2", "e3"]
    input_path = tmp_path / "events.csv"
    shots_output = tmp_path / "shots.csv"
    team_output = tmp_path / "team_events.csv"
    events.to_csv(input_path, index=False)

    first_chunk, dropped = build_xg_features._prepare_chunk(events.iloc[:2].copy(), "2026-06-10")
    shots = build_xg_features._shot_xg_vectorized(first_chunk.loc[first_chunk["is_shot"]].copy())
    shots.to_csv(shots_output, index=False)
    state = build_xg_features._chunk_match_team_state(first_chunk, shots)
    state.to_csv(build_xg_features._state_path_for(team_output), index=False)
    build_xg_features._write_progress(
        team_output,
        {
            "completed_chunks": 1,
            "event_rows_read": 2,
            "event_rows_used": len(first_chunk),
            "dropped_missing_date_rows": dropped["dropped_missing_date_rows"],
            "dropped_invalid_coordinate_rows": dropped["dropped_invalid_coordinate_rows"],
            "shot_rows": len(shots),
        },
    )

    build_xg_features.main(
        [
            "--events",
            str(input_path),
            "--shots-output",
            str(shots_output),
            "--team-output",
            str(team_output),
            "--chunksize",
            "2",
            "--end-date",
            "2026-06-10",
            "--resume",
        ]
    )

    resumed_shots = pd.read_csv(shots_output)
    team_features = pd.read_csv(team_output)

    assert len(resumed_shots) == 2
    assert resumed_shots["provider_event_id"].tolist().count("e1") == 1
    assert not team_features.empty
