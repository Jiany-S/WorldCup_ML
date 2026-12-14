"""Exercise the snapshot builder and both historical rating joins together."""

import pandas as pd
import pytest

from scripts.merge_team_ratings import RATING_OUTPUT_COLUMNS, merge_team_ratings
from wc26.features.elo import build_elo_snapshots
from wc26.features.ratings import add_asof_ratings
from wc26.ingestion.ratings import load_team_ratings_csv


def schedule(reverse=False, flip=False):
    """A prior win, a target match, a second game that day and a later rematch."""
    a, b = ("B", "A") if reverse else ("A", "B")
    ga, gb = (0, 3) if flip else (3, 0)
    if reverse:
        ga, gb = gb, ga
    rows = [
        ("debut", "2025-01-01", "A", "B", 1, 0),
        ("target", "2025-01-02", a, b, ga, gb),
        ("second", "2025-01-02", "A", "C", 0, 0),
        ("later", "2025-01-03", "A", "B", 1, 1),
    ]
    return pd.DataFrame(
        rows, columns=["match_id", "date", "team_a", "team_b", "goals_a", "goals_b"]
    ).assign(competition="Friendly", neutral_site=True)


@pytest.mark.parametrize("join", [merge_team_ratings, add_asof_ratings])
@pytest.mark.parametrize("reverse", [False, True])
def test_result_cannot_change_own_features(join, reverse, tmp_path):
    outputs = []
    for flip in (False, True):
        matches = schedule(reverse, flip)
        raw = build_elo_snapshots(matches)
        path = tmp_path / "ratings.csv"
        raw.to_csv(path, index=False)
        canonical = load_team_ratings_csv(path)
        # Match the date-only CSV inputs used by the merge script.
        raw["date"] = raw.date.astype(str)
        canonical["date"] = canonical.date.astype(str)
        out = join(matches, canonical)
        assert out.match_id.tolist() == matches.match_id.tolist()
        cols = [c for c in RATING_OUTPUT_COLUMNS if c in out]
        pd.testing.assert_frame_equal(out[cols], join(matches, raw)[cols], check_dtype=False)
        outputs.append(out.set_index("match_id")[cols])

    win, loss = outputs
    pd.testing.assert_frame_equal(win.loc[["target", "second"]], loss.loc[["target", "second"]])
    assert win.loc["target", "rating_diff"] == (-20 if reverse else 20)
    assert win.loc["target", "rating_rank_diff"] == (1 if reverse else -1)
    assert win.loc["debut"].isna().all()
    assert win.loc["second", "rating_a"] == 1510
    assert pd.isna(win.loc["second", "rating_b"])
    assert win.loc["later", "rating_diff"] != loss.loc["later", "rating_diff"]


@pytest.mark.parametrize("join", [merge_team_ratings, add_asof_ratings])
def test_same_day_evening_and_pre_match_publication(join):
    matches = schedule()
    ratings = build_elo_snapshots(matches)
    ratings["date"] = ratings.date.astype(str)
    target = matches.iloc[[1]].assign(date="2025-01-02 20:00")
    assert join(target, ratings).iloc[0].rating_diff == 20

    # An independent pre-event publication can still be used on its release date.
    published = pd.DataFrame([dict(date="2025-01-02", team="A", rating=1600,
                                   rating_rank=1, source="manual", rating_type="pre_match")])
    prior = ratings[pd.to_datetime(ratings.date) < pd.Timestamp("2025-01-02")]
    mixed = pd.concat([published, prior], ignore_index=True)
    assert join(target, mixed).iloc[0].rating_diff == 110


def test_static_cutoff_is_inclusive_for_future_fixture():
    matches = schedule()
    ratings = build_elo_snapshots(matches)
    out = merge_team_ratings(matches.iloc[[-1]], ratings, as_of_date="2025-01-01")
    assert out.iloc[0].rating_diff == 20


def test_ingestion_keeps_result_provenance_with_custom_type(tmp_path):
    matches = schedule()
    path = tmp_path / "custom.csv"
    build_elo_snapshots(matches, rating_type="custom").to_csv(path, index=False)
    canonical = load_team_ratings_csv(path)
    assert "last_match_id" in canonical
    assert add_asof_ratings(matches, canonical).iloc[1].rating_diff == 20


@pytest.mark.parametrize("join", [merge_team_ratings, add_asof_ratings])
def test_conflicting_snapshots_are_ambiguous(join):
    matches = schedule()
    ratings = build_elo_snapshots(matches)
    ratings["date"] = ratings.date.astype(str)
    conflicting = pd.concat([ratings, ratings.iloc[:1].assign(rating=1800)])
    with pytest.raises(ValueError, match="Duplicate rating snapshots"):
        join(matches, conflicting)


@pytest.mark.parametrize("join", [merge_team_ratings, add_asof_ratings])
def test_repeated_frame_index_does_not_duplicate_matches(join):
    matches = schedule().iloc[[3, 1]]
    ratings = build_elo_snapshots(schedule())
    ratings["date"] = ratings.date.astype(str)
    matches.index = [0, 0]
    assert join(matches, ratings).match_id.tolist() == ["later", "target"]


@pytest.mark.parametrize("yearly", [False, True])
def test_snapshot_in_gap_cannot_include_next_match(yearly):
    matches = schedule().iloc[:2].copy()
    matches["date"] = ["2024-12-30", "2025-01-02"]
    dates = pd.DataFrame({"snapshot_date": ["2024-12-31"]})
    if yearly:
        ratings = build_elo_snapshots(matches, snapshot_frequency="yearly")
    else:
        ratings = build_elo_snapshots(matches, snapshot_dates=dates)
    previous = ratings[ratings.date.astype(str) == "2024-12-31"]
    assert set(previous.last_match_id) == {"debut"}
