"""Historical regulation scores, advancement and pre-match information boundaries."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from scripts.replay_historical_world_cups import load_world_cup_inputs
from wc26.evaluation.backtesting import run_chronological_backtest
from wc26.evaluation.metrics import validate_probability_columns
from wc26.evaluation.regulation import build_targets, scoring_window
from wc26.evaluation.tournament_replay_metrics import actual_stage_summary, match_replay_metrics
from wc26.evaluation.uefa_groups import apply_group_rules
from wc26.ingestion.harmonize import normalize_team_name
from wc26.ingestion.openfootball_worldcup import _period_goals
from wc26.ingestion.replay_results import regulation_results
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel


PACKS = Path(__file__).resolve().parents[1] / "data/historical/world_cups"


def _actual(year: int) -> pd.DataFrame:
    loaded, status = load_world_cup_inputs(PACKS, year)
    assert loaded is not None, status
    return loaded["actual"]


def test_croatia_advances_but_match_forecast_scores_a_draw() -> None:
    actual = _actual(2018).query("fixture_id == '2018_062'")
    pred = pd.DataFrame([dict(fixture_id="2018_062", p_team_a_win=.6, p_draw=.3,
                              p_team_b_win=.1, lambda_a=1., lambda_b=1.)])
    result = match_replay_metrics(pred, actual)
    assert result["match_log_loss"] == pytest.approx(-np.log(.3))
    assert result["goal_mae"] == 0
    row = actual.iloc[0]
    assert (row.goals_a, row.goals_b, row.extra_time_goals_a, row.extra_time_goals_b) == (1, 1, 1, 0)
    assert (row.decided_by, row.knockout_winner) == ("extra_time", "Croatia")


def test_shootout_does_not_count_toward_match_or_extra_time_goals() -> None:
    actual = _actual(2022)
    row = actual.set_index("fixture_id").loc["2022_064"]
    assert (row.goals_a, row.goals_b) == (2, 2)
    assert (row.extra_time_goals_a, row.extra_time_goals_b) == (1, 1)
    assert (row.shootout_goals_a, row.shootout_goals_b) == (4, 2)
    assert actual_stage_summary(actual)["champion"] == "Argentina"


def test_no_post_match_data_reaches_a_predictor() -> None:
    matches = pd.DataFrame([
        dict(match_id=f"m{i}", date=f"2023-01-0{i}", team_a="A", team_b="B", goals_a=i,
             goals_b=0, goal_diff_a_minus_b=i, xg_diff_a_minus_b=i, future_secret=i,
             rating_diff=50, neutral_site=True, knockout_winner="A") for i in (1, 2)
    ])

    class Spy:
        def fit(self, train):
            assert set(train) == {"date", "team_a", "team_b", "goals_a", "goals_b",
                                  "neutral_site", "rating_diff"}
            return self

        def predict_match_outcome_probs(self, a, b, *, neutral_site, context):
            assert set(context.keys()) == {"date", "team_a", "team_b", "rating_diff", "neutral_site"}
            return dict(team_a_win=.5, draw=.25, team_b_win=.25)

        def predict_score_rates(self, a, b, *, neutral_site, context):
            assert "goals_a" not in context
            return 1., .5

    before = run_chronological_backtest(matches, Spy, ["2023-01-02"])["predictions"]
    matches.loc[1, ["goals_a", "goals_b"]] = [0, 5]
    after = run_chronological_backtest(matches, Spy, ["2023-01-02"])["predictions"]
    assert before.match_id.tolist() == ["m2"]
    assert before.actual_outcome.tolist() != after.actual_outcome.tolist()
    pd.testing.assert_frame_equal(before.drop(columns="actual_outcome"), after.drop(columns="actual_outcome"))


def test_nonfinite_probabilities_are_rejected_by_both_scorers() -> None:
    pred = pd.DataFrame([dict(fixture_id="m1", lambda_a=1., lambda_b=1.,
                              p_team_a_win=.5, p_draw=np.nan, p_team_b_win=.5)])
    actual = pd.DataFrame([dict(fixture_id="m1", goals_a=1, goals_b=1)])
    with pytest.raises(ValueError):
        validate_probability_columns(pred)
    with pytest.raises(ValueError):
        match_replay_metrics(pred, actual)


def test_neutral_poisson_forecast_swaps_sides_and_preserves_draw() -> None:
    train = pd.DataFrame([
        dict(date="2020-01-01", team_a=a, team_b=b, goals_a=x, goals_b=y,
             rating_diff=d, rating_rank_diff=r, neutral_site=True)
        for a, b, x, y, d, r in [("A", "B", 2, 0, 150, -5), ("B", "C", 1, 2, -80, 3),
                                  ("C", "A", 1, 1, -70, 2)]
    ])
    model = RegularizedPoissonStrengthModel(covariate_allowlist=["rating_diff", "rating_rank_diff"]).fit(train)
    ab = model.predict_match_outcome_probs("A", "B", True, {"rating_diff": 150, "rating_rank_diff": -5})
    ba = model.predict_match_outcome_probs("B", "A", True, {"rating_diff": -150, "rating_rank_diff": 5})
    assert ab["team_a_win"] != pytest.approx(ab["team_b_win"])
    assert ab["team_a_win"] == pytest.approx(ba["team_b_win"], abs=1e-12)
    assert ab["draw"] == pytest.approx(ba["draw"], abs=1e-12)
    assert ab["team_b_win"] == pytest.approx(ba["team_a_win"], abs=1e-12)


def test_every_extra_time_game_is_a_regulation_draw_and_winners_are_unchanged() -> None:
    for year, extra, changed, wins, champion in [
        (2010, 4, 2, 2, "Spain"), (2014, 8, 4, 4, "Germany"),
        (2018, 5, 2, 1, "France"), (2022, 5, 2, 0, "Argentina"),
    ]:
        actual = _actual(year)
        stored = pd.read_csv(PACKS / str(year) / "actual_results.csv")
        assert len(actual) == len(stored) == 64
        np.testing.assert_array_equal(actual.fixture_id, stored.fixture_id)
        pd.testing.assert_series_equal(actual.knockout_winner, stored.knockout_winner)
        assert actual_stage_summary(actual)["champion"] == champion
        aet = actual[actual.decided_by != "regular_time"]
        assert len(aet) == extra and aet.goals_a.eq(aet.goals_b).all()
        assert ((aet.extra_time_goals_a + aet.extra_time_goals_b) > 0).sum() == changed
        assert aet.final_goals_a.ne(aet.final_goals_b).sum() == wins
        for side in ("a", "b"):
            np.testing.assert_array_equal(actual[f"goals_{side}"] + actual[f"extra_time_goals_{side}"],
                                          stored[f"goals_{side}"])


@pytest.mark.parametrize("suffix,final", [
    (" a.e.t. (2-1)", (2, 1)), (" a.e.t.", (1, 0)), (" a.e.t. (1-1)", (1, 1)),
    (" a.e.t. (0-0), 4-4 pen.", (1, 1)), (" (0-0)", (1, 1)),
])
def test_invalid_knockout_scores_do_not_fall_back_to_final_totals(suffix, final) -> None:
    with pytest.raises(ValueError):
        _period_goals(suffix, final, "final")


def test_wrong_winner_or_missing_source_stops_replay(tmp_path) -> None:
    source = PACKS.parent.parent / "raw/openfootball_worldcup"
    pack = PACKS / "2022"
    fixtures = pd.read_csv(pack / "fixtures.csv", parse_dates=["date"])
    actual = pd.read_csv(pack / "actual_results.csv")
    actual.loc[actual.fixture_id == "2022_064", "knockout_winner"] = "France"
    with pytest.raises(ValueError, match="winner disagrees"):
        regulation_results(fixtures, actual, source, 2022)
    with pytest.raises(ValueError, match="Missing OpenFootball"):
        regulation_results(fixtures, actual, tmp_path, 2022)


def test_replay_rejects_silent_population_or_team_changes() -> None:
    pred = pd.DataFrame([dict(fixture_id="f", team_a="A", team_b="B", lambda_a=1., lambda_b=1.,
                              p_team_a_win=.3, p_draw=.4, p_team_b_win=.3)])
    actual = pd.DataFrame([dict(fixture_id="f", team_a="A", team_b="B", goals_a=2, goals_b=0)])
    for changed in (actual.iloc[:0], pd.concat([actual, actual]), actual.assign(fixture_id="other"),
                    actual.assign(goals_b=0.5), actual.drop(columns="goals_b"),
                    actual.assign(team_a="B", team_b="A"), actual.assign(goals_a=np.nan)):
        with pytest.raises(ValueError):
            match_replay_metrics(pred, changed)


def test_reversed_hosts_and_missing_periods_do_not_corrupt_the_ledger() -> None:
    matches = pd.DataFrame([
        ("one", "2018-07-11", "England", "Croatia", "FIFA World Cup", 1, 2),
        ("two", "2019-01-01", "X", "Y", "Friendly", 0, 0),
        ("three", "2019-01-02", "A", "B", "UEFA Euro", 1, 0),
        ("four", "2019-01-02", "A", "B", "UEFA Euro", 1, 0),
        ("five", "2019-01-03", "A", "B", "UEFA Euro", 1, 0),
    ], columns=["match_id", "date", "team_a", "team_b", "competition", "goals_a", "goals_b"])
    events = pd.DataFrame([
        ("2018-07-11", "England", "Croatia", "England", 5),
        ("2018-07-11", "England", "Croatia", "Croatia", 68),
        ("2018-07-11", "England", "Croatia", "Croatia", 109),
        ("2019-01-02", "A", "B", "A", 90), ("2019-01-03", "A", "B", "A", None),
    ], columns=["date", "home_team", "away_team", "team", "minute"])
    source = _actual(2018)
    out = build_targets(matches, source, events, {})
    assert out.match_id.tolist() == matches.match_id.tolist()
    assert out.verified.tolist() == [True, False, False, False, False]
    assert out.loc[0, ["goals_a", "goals_b", "candidate_a", "candidate_b"]].tolist() == [1, 1, 1, 1]
    assert out.event_status.tolist() == ["minutes_reconciled", "no_feed", "ambiguous_key",
                                         "ambiguous_key", "events_missing_or_inconsistent"]
    assert out.loc[1:, ["goals_a", "goals_b", "candidate_a", "candidate_b"]].isna().all().all()
    events.loc[2, "minute"] = 90
    with pytest.raises(ValueError, match="contradicts"):
        build_targets(matches, source, events, {})


def test_annual_folds_are_left_closed_and_stop_at_the_data_cutoff() -> None:
    dates = ["2023-05-31", "2023-06-01", "2024-05-31", "2024-06-01", "2025-06-01", "2026-06-10"]
    assert scoring_window(pd.Series(dates)).tolist() == [
        "history", "2023-06-01", "2023-06-01", "2024-06-01", "2025-06-01", "2025-06-01",
    ]
    with pytest.raises(ValueError):
        scoring_window(pd.Series(["2026-06-11"]))


def test_research_population_checks_full_groups_and_preserves_exceptions() -> None:
    path = PACKS.parent.parent / "raw/international_results"
    aliases = yaml.safe_load((path.parents[2] / "configs/data_sources.yaml").read_text(encoding="utf-8"))["team_aliases"]
    games = pd.read_csv(path / "results.csv").rename(columns={
        "tournament": "competition", "home_team": "team_a", "away_team": "team_b",
        "home_score": "goals_a", "away_score": "goals_b",
    })
    games = games[games.date.between("2016-01-01", "2026-06-10")].dropna(subset=["goals_a", "goals_b"]).copy()
    for field in ["team_a", "team_b"]:
        games[field] = games[field].map({s: normalize_team_name(s, aliases) for s in games[field].unique()})
    games["match_id"] = games.index
    source = pd.concat([_actual(2018), _actual(2022)])
    raw = build_targets(games, source, pd.read_csv(path / "goalscorers.csv"), aliases)
    out = apply_group_rules(raw)
    assert len(out) == 9952
    assert out[out.eligible].groupby("window").size().to_dict() == {
        "history": 1398, "2023-06-01": 183, "2024-06-01": 179, "2025-06-01": 168,
    }
    assert out.verified.sum() == 128
    assert out.loc[out.verified, "candidate_available"].all()
    assert out.loc[~out.eligible, ["goals_a", "goals_b"]].isna().all().all()
    assert set(out.loc[out.phase.notna() & ~out.eligible, "team_a"]) == {"Switzerland", "Belgium", "Romania"}
    assert not out.loc[out.phase.notna() & ~out.eligible, "candidate_available"].any()
    assert not out.loc[out.date.eq("2024-03-26") & out.competition.eq("UEFA Euro qualification"), "eligible"].any()
    with pytest.raises(ValueError, match="round robin"):
        apply_group_rules(raw[~raw.date.eq("2025-11-16")])
