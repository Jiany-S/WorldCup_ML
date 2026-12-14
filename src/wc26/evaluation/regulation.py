"""Audit historical targets without feeding match events to forecast models."""

from collections.abc import Mapping

import numpy as np
import pandas as pd

from wc26.ingestion.harmonize import normalize_team_name


KEY = ["date", "team_a", "team_b"]
WINDOWS = ("2023-06-01", "2024-06-01", "2025-06-01")
# Competitions with a goalscorer feed in this snapshot. Membership alone never
# verifies a score. The event reconstruction is a separate sensitivity analysis.
EVENT_COMPETITIONS = {
    "AFC Asian Cup", "African Cup of Nations", "Baltic Cup", "CONMEBOL–UEFA Cup of Champions",
    "Confederations Cup", "Copa América", "Copa América qualification", "FIFA World Cup",
    "FIFA World Cup qualification", "Gold Cup", "Oceania Nations Cup", "UEFA Euro",
    "UEFA Euro qualification", "UEFA Nations League",
}


def scoring_window(date: pd.Series) -> pd.Series:
    """Label disjoint scoring windows and the earlier training block."""
    dates = pd.to_datetime(date, errors="raise")
    if dates.isna().any() or not dates.between("2016-01-01", "2026-06-10").all():
        raise ValueError("Date outside the frozen research period")
    return pd.cut(
        dates, pd.to_datetime(["2016-01-01", *WINDOWS, "2026-06-11"]),
        right=False, labels=["history", *WINDOWS],
    ).astype(str)


def _events(events: pd.DataFrame, aliases: Mapping[str, str]) -> pd.DataFrame:
    data = events.rename(columns={"home_team": "team_a", "away_team": "team_b"}).copy()
    data["date"] = pd.to_datetime(data.date)
    data = data[data.date.between("2016-01-01", "2026-06-10")].copy()
    for field in ("team_a", "team_b", "team"):
        names = {team: normalize_team_name(team, aliases) for team in data[field].dropna().unique()}
        data[field] = data[field].map(names)
    minute = pd.to_numeric(data.minute, errors="coerce")
    valid = minute.between(1, 120) & minute.mod(1).eq(0)
    data["bad_event"] = ~valid | ~(data.team.eq(data.team_a) | data.team.eq(data.team_b))
    for side in ("a", "b"):
        scored = data.team.eq(data[f"team_{side}"])
        data[f"total_{side}"] = scored
        data[f"candidate_{side}"] = scored & minute.le(90)
    # Multiple stoppage-time goals can share the same player and recorded minute.
    return data.groupby(KEY).agg(
        event_count=("team", "size"), bad_event=("bad_event", "any"),
        total_a=("total_a", "sum"), total_b=("total_b", "sum"),
        candidate_a=("candidate_a", "sum"), candidate_b=("candidate_b", "sum"),
    ).reset_index()


def _oriented_cups(cups: pd.DataFrame) -> pd.DataFrame:
    # Hosts may be listed first in international results but second in the replay.
    direct = cups[[*KEY, "fixture_id", "source_match_id", "goals_a", "goals_b",
                   "final_goals_a", "final_goals_b"]].copy()
    direct["date"] = pd.to_datetime(direct.date)
    if direct.fixture_id.duplicated().any() or direct.fixture_id.isna().any():
        raise ValueError("Non-unique World Cup fixture IDs")
    reverse = direct.rename(columns={
        f"{field}_{side}": f"{field}_{other}"
        for field in ("team", "goals", "final_goals") for side, other in (("a", "b"), ("b", "a"))
    })
    return pd.concat([direct, reverse], ignore_index=True).rename(columns={"source_match_id": "period_source_id"})


def build_targets(
    matches: pd.DataFrame, cups: pd.DataFrame, events: pd.DataFrame, aliases: Mapping[str, str],
) -> pd.DataFrame:
    """Preserve every ID. Direct period evidence and event estimates stay distinct."""
    if matches.match_id.isna().any() or not matches.match_id.is_unique:
        raise ValueError("Expected a unique match_id for every research row")
    data = matches[["match_id", *KEY, "competition", "goals_a", "goals_b"]].rename(
        columns={"goals_a": "stored_a", "goals_b": "stored_b"},
    )
    data["date"] = pd.to_datetime(data.date)
    data["window"] = scoring_window(data.date)
    ambiguous = data.duplicated(KEY, keep=False)
    data["ambiguous"] = ambiguous
    data = data.merge(_events(events, aliases), on=KEY, how="left", validate="m:1")
    data = data.merge(_oriented_cups(cups), on=KEY, how="left", validate="m:1")
    supported = data.competition.isin(EVENT_COMPETITIONS)
    data["event_count"] = data.event_count.fillna(0).astype(int)
    consistent = (
        data.total_a.fillna(0).eq(data.stored_a) & data.total_b.fillna(0).eq(data.stored_b)
        & ~data.bad_event.eq(True) & ~data.ambiguous
    )
    # These are diagnostics. Neither a scoreless result nor goal minutes alone
    # establish that a fixture ran for 90 minutes.
    candidate = supported & consistent
    data["event_status"] = np.select(
        [data.ambiguous, ~supported, ~consistent, data.event_count.eq(0)],
        ["ambiguous_key", "no_feed", "events_missing_or_inconsistent", "scoreless_no_events"],
        default="minutes_reconciled",
    )
    direct = data.fixture_id.notna()
    if not direct.eq(data.competition.eq("FIFA World Cup")).all() or data.loc[direct, "fixture_id"].duplicated().any():
        raise ValueError("World Cup mapping is incomplete, ambiguous or in the wrong competition")
    for side in ("a", "b"):
        if not data.loc[direct, f"final_goals_{side}"].eq(data.loc[direct, f"stored_{side}"]).all():
            raise ValueError("World Cup final score mismatch")
        estimated = data[f"candidate_{side}"].fillna(0).where(candidate).astype("Int64")
        data[f"candidate_{side}"] = estimated
        data[f"goals_{side}"] = data[f"goals_{side}"].astype("Int64")
        disagree = estimated.ne(data[f"goals_{side}"]).fillna(False)
        if disagree.any():
            raise ValueError("Event reconstruction contradicts the period source")
    data["verified"] = direct
    data["label_status"] = np.where(direct, "openfootball_period", "unavailable")
    data["candidate_available"] = candidate
    if not data.match_id.equals(matches.match_id.reset_index(drop=True)):
        raise ValueError("Match order or population changed during target construction")
    return data[[
        "match_id", *KEY, "competition", "window", "stored_a", "stored_b", "verified",
        "label_status", "fixture_id", "period_source_id", "goals_a", "goals_b",
        "event_count", "event_status", "candidate_available", "candidate_a", "candidate_b",
    ]]
