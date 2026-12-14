"""Keep regulation scores and knockout decisions separate in the supplied replays."""

from pathlib import Path

import numpy as np
import pandas as pd

from wc26.ingestion.openfootball_worldcup import load_openfootball_text_snapshot


def regulation_results(
    fixtures: pd.DataFrame, actual: pd.DataFrame, raw: Path, year: int,
) -> pd.DataFrame:
    """Check every source row against the replay before exposing 90-minute targets."""
    source = load_openfootball_text_snapshot(raw, tournaments=[year], include_periods=True)
    if source.empty:
        raise ValueError(f"Missing OpenFootball period source for {year}")
    source["date"] = pd.to_datetime(source["date"])
    keys = ["date", "stage", "team_a", "team_b"]
    pack = fixtures[["fixture_id", *keys]].merge(
        actual, on=["fixture_id", "team_a", "team_b"], validate="1:1",
    )
    out = pack.merge(
        source, on=keys, validate="1:1", suffixes=("_stored", ""),
    )
    if not (len(out) == len(fixtures) == len(actual) == len(source) == 64):
        raise ValueError(f"Unmatched fixture, team order, stage or date in {year}")
    for side in ("a", "b"):
        final = out[f"goals_{side}"]
        if not final.eq(out[f"goals_{side}_stored"]).all():
            raise ValueError(f"Stored goals disagree with OpenFootball in {year}")
        out[f"final_goals_{side}"] = final
        out[f"goals_{side}"] = out[f"regulation_{side}"]
        out[f"extra_time_goals_{side}"] = final - out[f"goals_{side}"]
        out[f"shootout_goals_{side}"] = out[f"shootout_goals_{side}"].astype("Int64")
    shootout = out.decided_by.eq("penalties")
    a_won = out.final_goals_a.gt(out.final_goals_b).where(
        ~shootout, out.shootout_goals_a.gt(out.shootout_goals_b),
    )
    winner = np.where(a_won, out.team_a, out.team_b)
    knockout = out.stage.ne("group")
    if not out.knockout_winner[knockout].eq(winner[knockout]).fillna(False).all():
        raise ValueError(f"Knockout winner disagrees with OpenFootball in {year}")
    return out[[
        "fixture_id", *keys, "goals_a", "goals_b", "final_goals_a", "final_goals_b",
        "extra_time_goals_a", "extra_time_goals_b", "shootout_goals_a", "shootout_goals_b",
        "knockout_winner", "decided_by", "source_match_id",
    ]]
