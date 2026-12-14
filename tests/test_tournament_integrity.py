"""Regression checks for the frozen-score tournament study."""

import hashlib
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from wc26.evaluation.tournament_replay_metrics import actual_stage_summary, tournament_replay_metrics
from wc26.features.team_snapshots import context_for_team_pair, latest_team_snapshots
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.simulation import monte_carlo as mc, rules_2026 as rules
from wc26.simulation.frozen import freeze, rank_groups, simulate


def test_generated_pair_preserves_internal_rank_and_rating():
    fixtures = pd.DataFrame([dict(team_a="Mexico", team_b="South Africa", rating_a=1986, rating_b=1665,
                                  rating_rank_a=13, rating_rank_b=81)])
    snapshots = latest_team_snapshots(fixtures)
    ctx = context_for_team_pair("Mexico", "South Africa", snapshots)
    assert ctx["rating_diff"] == 321
    assert ctx["rating_rank_diff"] == -68
    assert context_for_team_pair("South Africa", "Mexico", snapshots)["rating_rank_diff"] == 68
    assert "rating_rank_diff" not in context_for_team_pair("Mexico", "unknown", snapshots)


def test_fifa_annex_c_and_round_of_16():
    mapping = rules._load_third_place_combination_map()
    assert set(mapping) == {"".join(c) for c in combinations("ABCDEFGHIJKL", 8)}
    # Digest computed independently from the May 2026 FIFA regulations, Annex C.
    rows = [k + ":" + "".join(mapping[k][x + "1"] for x in "ABDEGIKL") for k in sorted(mapping)]
    assert hashlib.sha256("\n".join(rows).encode()).hexdigest() == (
        "7108fcbd326e278720b5c390f06223333ce789d37ecadf9b61c9266c4531ebe4"
    )
    assert [rules.KNOCKOUT_PROGRESSIONS[i][1:] for i in range(89, 97)] == [
        (74, 77), (73, 75), (76, 78), (79, 80), (83, 84), (81, 82), (86, 88), (85, 87),
    ]
    assert rules.KNOCKOUT_MATCH_INFO[92]["venue"] == "Mexico City Stadium"
    assert rules.KNOCKOUT_MATCH_INFO[92]["date"] == "2026-07-05"


def test_second_head_to_head_comparison_precedes_overall_goal_difference():
    stats = mc._empty_group_stats(list("ABCD"))
    games = []
    for a, b, x, y in [("A", "B", 2, 1), ("B", "C", 2, 1), ("C", "A", 1, 0),
                       ("A", "D", 5, 0), ("B", "D", 1, 0), ("C", "D", 1, 0)]:
        games.append(dict(team_a=a, team_b=b, goals_a=x, goals_b=y))
        mc._apply_direct_match_result(stats, **games[-1])
    fast = mc._rank_group_stats_rows(stats, games)
    assert [r["team"] for r in fast] == list("BCAD")
    table = pd.DataFrame([dict(team=t, **data) for t, data in stats.items()])
    assert rules.rank_group_table(table, pd.DataFrame(games)).team.tolist() == list("BCAD")


def test_a_tied_knockout_needs_a_winner():
    result = pd.DataFrame([dict(team_a="A", team_b="B", goals_a=1, goals_b=1, stage="final")])
    with pytest.raises(ValueError, match="winner"):
        actual_stage_summary(result)
    with pytest.raises(ValueError, match="contradicts"):
        actual_stage_summary(result.assign(goals_b=2, knockout_winner="A"))


def test_reaching_a_final_and_losing_it_are_different_events():
    actual = pd.DataFrame([dict(team_a="A", team_b="B", goals_a=2, goals_b=1, stage="final")])
    rates = pd.DataFrame(dict(team=["A", "B"], qualify_rate=[1., 1.],
                              reach_quarter_final_rate=[1., 1.], reach_semi_final_rate=[1., 1.],
                              reach_final_rate=[1., 1.], champion_rate=[.65, .35]))
    scores = tournament_replay_metrics(rates, rates[["team", "champion_rate"]], actual)
    assert scores["average_probability_assigned_to_actual_stage"] == pytest.approx(.65)
    assert scores["champion_brier"] == pytest.approx(.35**2)
    assert scores["reach_final_brier"] == 0
    with pytest.raises(ValueError, match="nested"):
        tournament_replay_metrics(rates.assign(reach_final_rate=.3), rates, actual)


def test_cached_knockout_respects_the_host_and_venue():
    class Model:
        def predict_score_rates(self, a, b, neutral_site, context):
            if neutral_site:
                return 1., 1.
            return (1., 1.25) if context["host_team_b"] else (1.25, 1.)

    cache = {}
    def rates(venue):
        return mc._predict_cached_rates(Model(), "Japan", "Canada", {"venue": venue}, cache)
    assert rates("Boston Stadium") == (1., 1.)
    assert rates("BC Place Vancouver") == (1., 1.25)


@pytest.mark.parametrize("factory", [BaselinePoissonModel, FeatureAwareBaselineModel])
def test_knockout_home_boost_follows_canada_in_both_paths(factory, monkeypatch):
    training = pd.DataFrame([dict(team_a="Canada", team_b="Japan", goals_a=2, goals_b=1)])
    model = factory().fit(training)
    row = dict(match_no=85, stage="round_of_32", date="2026-07-02", venue="BC Place Vancouver",
               team_a="Japan", team_b="Canada", team_a_slot="B1", team_b_slot="A3")
    original = row.copy()
    neutral = model.predict_score_rates("Japan", "Canada", neutral_site=True)
    expected = (neutral[0], 1.05 * neutral[1])
    cache = {}
    assert mc._predict_cached_rates(model, "Japan", "Canada", row, cache) == pytest.approx(expected)
    assert mc._predict_cached_rates(model, "Canada", "Japan", {"venue": row["venue"]}, cache) == pytest.approx(expected[::-1])
    calls = []

    def sample(a, b, rng):
        calls.append((a, b))
        return 0, 1

    monkeypatch.setattr(mc, "_sample_goals_from_rates", sample)
    result = mc._simulate_knockout_match(pd.Series(row), model, np.random.default_rng(10))
    assert calls[0] == pytest.approx(expected)
    assert result["winner"] == "Canada" and result["team_b"] == "Canada"
    assert row == original


def test_vector_standings_match_independent_group_tables():
    rng = np.random.default_rng(71)
    goals = rng.integers(0, 3, size=(160, 4, 4))
    goals[:, np.arange(4), np.arange(4)] = 0
    goals[0] = 0
    order, _, lots = rank_groups(goals, np.random.default_rng(15).random((len(goals), 4)), True)
    assert lots[0]
    draw = np.random.default_rng(15)
    for matrix, rank in zip(goals, order):
        stats, games = mc._empty_group_stats(list("ABCD")), []
        for a, b in combinations(range(4), 2):
            games.append(dict(team_a="ABCD"[a], team_b="ABCD"[b], goals_a=matrix[a, b], goals_b=matrix[b, a]))
            mc._apply_direct_match_result(stats, **games[-1])
        expected = mc._rank_group_stats_rows(stats, games, draw)
        assert ["ABCD"[i] for i in rank] == [row["team"] for row in expected]


@pytest.fixture
def inputs():
    teams = ["Japan", "Canada", "Mexico", "United States"] + [f"T{n}" for n in range(44)]
    groups = {c: teams[4*i:4*i+4] for i, c in enumerate("ABCDEFGHIJKL")}
    f = rules.create_round_robin_group_fixtures(groups).assign(
        fixture_id=range(72), stage="group", venue="BC Place Vancouver", date="2026-06-11")
    state = pd.DataFrame(dict(team=teams, date="2026-06-10", rating=np.arange(48)+1500,
                              rating_rank=np.arange(48, 0, -1)))
    train = f.assign(date=pd.Timestamp("2025-01-01"), goals_a=1, goals_b=2, venue_sign=-1,
                     rating_diff=-5, rating_rank_diff=1)
    return train, f, state


def test_freeze_rejects_duplicate_pair_and_wrong_rating_cutoff(inputs):
    train, f, state = inputs
    with pytest.raises(ValueError, match="pairing"):
        freeze(2026, train, f.iloc[1:], state)
    with pytest.raises(ValueError, match="day before"):
        freeze(2026, train, f, state.assign(date="2026-06-11"))
    with pytest.raises(ValueError, match="Missing frozen"):
        freeze(2026, train, f, state.iloc[1:])
    with pytest.raises(ValueError, match="nonhistorical"):
        freeze(2026, train.assign(date=pd.Timestamp("2026-06-11")), f, state)


def test_generated_games_use_listed_rates_and_ignore_future_scores(inputs):
    train, f, state = inputs
    cup = freeze(2026, train, f, state)
    updated = freeze(2026, train, f.assign(goals_a=99, knockout_winner="Japan"), state)
    pd.testing.assert_frame_equal(cup.pairs, updated.pairs)
    game = cup.listed(f.head(1).assign(rating_diff=999, lambda_b=666)).iloc[0]
    assert game.venue_sign == -1 and game.rating_diff == -1 and game.rating_rank_diff == 1
    i, j = cup.teams.index("Japan"), cup.teams.index("Canada")
    np.testing.assert_allclose([game.lambda_a, game.lambda_b], cup.rates[0, i, j])
    assert game.lambda_b > cup.listed(f.head(1), neutral=True).lambda_b.iloc[0]
    with pytest.raises(ValueError, match="venue"):
        cup.listed(f.head(1).assign(venue="unmapped"))
    primary, _, path = simulate(cup, 80, 19)
    repeat, _, replay = simulate(updated, 80, 19)
    pd.testing.assert_frame_equal(primary, repeat)
    pd.testing.assert_frame_equal(path, replay)
    variant, _, _ = simulate(cup, 80, 19, extra=.25, penalty_alpha=.15)
    np.testing.assert_array_equal(primary.qualify_rate, variant.qualify_rate)
    assert len(path) == 32 and primary.champion_rate.sum() == pytest.approx(1)
    for r in path.itertuples():
        a, b = cup.teams.index(r.team_a), cup.teams.index(r.team_b)
        np.testing.assert_allclose([r.lambda_a, r.lambda_b], cup.rates[r.venue_sign+1, a, b])
