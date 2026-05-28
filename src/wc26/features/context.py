"""Optional team and fixture context feature hooks."""

from __future__ import annotations

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns


def add_team_context(
    matches: pd.DataFrame,
    team_context: pd.DataFrame | None,
    *,
    team_a_col: str = "team_a",
    team_b_col: str = "team_b",
) -> pd.DataFrame:
    """Attach optional team context such as confederation to match rows."""
    if team_context is None or team_context.empty:
        return matches.copy()
    out = normalize_team_columns(matches.copy(), columns=(team_a_col, team_b_col))
    if "team" not in team_context.columns:
        raise ValueError("Team context must include a team column")

    context = normalize_team_columns(team_context.copy(), columns=("team",))
    context_cols = [col for col in context.columns if col != "team"]
    a_context = context.rename(columns={"team": team_a_col, **{col: f"{col}_a" for col in context_cols}})
    b_context = context.rename(columns={"team": team_b_col, **{col: f"{col}_b" for col in context_cols}})
    out = out.merge(a_context, on=team_a_col, how="left")
    return out.merge(b_context, on=team_b_col, how="left")


def add_host_context(matches: pd.DataFrame, host_context: pd.DataFrame | None) -> pd.DataFrame:
    """Attach optional venue/host context to match rows."""
    out = matches.copy()
    if host_context is None or host_context.empty:
        return out
    if "venue" not in out.columns or "venue" not in host_context.columns:
        raise ValueError("Host context joins require a venue column on both frames")
    context_cols = [col for col in host_context.columns if col != "venue"]
    renamed = host_context.rename(columns={col: f"host_{col}" for col in context_cols})
    return out.merge(renamed, on="venue", how="left")
