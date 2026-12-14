"""Rating/ranking feature joins."""

from __future__ import annotations

import pandas as pd


def historical_rating_keys(ratings: pd.DataFrame) -> pd.DataFrame:
    """Use next-day availability for post-result Elo and publication time otherwise."""
    right = ratings.copy()
    right["date"] = pd.to_datetime(right["date"]).dt.as_unit("ns")
    post = pd.Series(False, index=right.index)
    if "rating_type" in right:
        post |= right["rating_type"].astype("string").str.strip().str.lower().eq("elo_internal").fillna(False)
    if "last_match_id" in right:
        post |= right["last_match_id"].notna()

    # If yesterday's Elo and today's publication become available together,
    # prefer the newer publication, independent of input order.
    right["_snapshot_date"] = right["date"]
    right.loc[post, "date"] = right.loc[post, "date"].dt.normalize() + pd.DateOffset(days=1)
    if right.duplicated(["team", "date", "_snapshot_date"]).any():
        raise ValueError("Duplicate rating snapshots for team/date")
    return (
        right.sort_values(["date", "_snapshot_date"])
        .drop_duplicates(["team", "date"], keep="last")
        .drop(columns="_snapshot_date")
    )


def _asof_team_rating(frame: pd.DataFrame, ratings: pd.DataFrame, team_col: str, suffix: str) -> pd.DataFrame:
    left = frame.reset_index(drop=True).reset_index(names="_row_id")
    left["date"] = pd.to_datetime(left["date"]).dt.as_unit("ns")
    left[team_col] = left[team_col].astype(str)

    right = ratings.copy()
    right["team"] = right["team"].astype(str)
    right = right.rename(columns={"team": team_col})

    merged_parts = []
    rating_cols = [col for col in ["rating", "rating_rank"] if col in right.columns]
    for team, team_frame in left.groupby(team_col, sort=False):
        team_ratings = right[right[team_col] == team].sort_values("date")
        if team_ratings.empty:
            missing = team_frame[["_row_id"]].copy()
            for col in rating_cols:
                missing[f"{col}_{suffix}"] = pd.NA
            merged_parts.append(missing)
            continue
        merged = pd.merge_asof(
            team_frame.sort_values("date"),
            team_ratings[["date", team_col, *rating_cols]].sort_values("date"),
            on="date",
            by=team_col,
            direction="backward",
        )
        merged = merged[["_row_id", *rating_cols]].rename(columns={col: f"{col}_{suffix}" for col in rating_cols})
        merged_parts.append(merged)

    if not merged_parts:
        return frame

    rating_features = pd.concat(merged_parts, ignore_index=True)
    return left.merge(rating_features, on="_row_id", how="left").drop(columns=["_row_id"])


def add_asof_ratings(
    matches: pd.DataFrame,
    ratings: pd.DataFrame,
    *,
    team_a_col: str = "team_a",
    team_b_col: str = "team_b",
) -> pd.DataFrame:
    """Join by availability. Post-result Elo is usable from the following day."""
    required_matches = {"date", team_a_col, team_b_col}
    missing_matches = required_matches - set(matches.columns)
    if missing_matches:
        raise ValueError(f"Missing match columns for rating join: {sorted(missing_matches)}")

    required_ratings = {"date", "team"}
    missing_ratings = required_ratings - set(ratings.columns)
    if missing_ratings:
        raise ValueError(f"Missing rating columns for rating join: {sorted(missing_ratings)}")
    if not {"rating", "rating_rank"}.intersection(ratings.columns):
        raise ValueError("Ratings must include at least one of rating or rating_rank")

    ratings = historical_rating_keys(ratings)
    out = _asof_team_rating(matches, ratings, team_a_col, "a")
    out = _asof_team_rating(out, ratings, team_b_col, "b")
    if {"rating_a", "rating_b"}.issubset(out.columns):
        out["rating_diff"] = out["rating_a"] - out["rating_b"]
    if {"rating_rank_a", "rating_rank_b"}.issubset(out.columns):
        out["rating_rank_diff"] = out["rating_rank_a"] - out["rating_rank_b"]
    return out
