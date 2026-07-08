"""Configurable training-universe filters for final World Cup models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np
import pandas as pd


OBSCURE_NON_FIFA_TEAMS: frozenset[str] = frozenset(
    {
        "Abkhazia",
        "Alderney",
        "Artsakh",
        "Barawa",
        "Cascadia",
        "Chagos Islands",
        "County of Nice",
        "Darfur",
        "Ellan Vannin",
        "Falkland Islands",
        "Frøya",
        "Gotland",
        "Greenland",
        "Guernsey",
        "Hitra",
        "Isle of Man",
        "Jersey",
        "Kárpátalja",
        "Matabeleland",
        "Northern Cyprus",
        "Occitania",
        "Padania",
        "Raetia",
        "Saarland",
        "Saare County",
        "Sápmi",
        "Sark",
        "Shetland",
        "Székely Land",
        "Tibet",
        "United Koreans in Japan",
        "Western Isles",
        "Yorkshire",
    }
)

LOW_RELEVANCE_COMPETITION_TERMS: tuple[str, ...] = (
    "conifa",
    "island games",
    "micronesian games",
    "viva world cup",
    "elf cup",
    "alternative world cup",
)

COMPETITION_WEIGHT_TERMS: tuple[tuple[str, float], ...] = (
    ("fifa world cup qualification", 1.30),
    ("fifa world cup", 1.45),
    ("uefa euro", 1.20),
    ("copa america", 1.20),
    ("african cup of nations", 1.15),
    ("afc asian cup", 1.15),
    ("gold cup", 1.10),
    ("nations league", 1.05),
    ("friendly", 0.65),
)


@dataclass(frozen=True)
class TrainingUniverseConfig:
    """Options controlling which historical rows are used for final fitting."""

    enabled: bool = False
    mode: str = "fifa_senior_men"
    min_match_date: str | None = None
    use_time_decay: bool = True
    half_life_days: float = 730.0
    exclude_non_fifa_teams: bool = True
    exclude_low_relevance_competitions: bool = True
    min_team_matches_for_free_strength: int = 20
    low_sample_strength_shrinkage: bool = True
    as_of_date: str | None = None

    @classmethod
    def from_mapping(cls, raw: dict[str, Any] | None) -> "TrainingUniverseConfig":
        """Create a config from YAML-like data."""
        data = dict(raw or {})
        return cls(
            enabled=bool(data.get("enabled", False)),
            mode=str(data.get("mode", "fifa_senior_men")),
            min_match_date=data.get("min_match_date"),
            use_time_decay=bool(data.get("use_time_decay", True)),
            half_life_days=float(data.get("half_life_days", 730.0)),
            exclude_non_fifa_teams=bool(data.get("exclude_non_fifa_teams", True)),
            exclude_low_relevance_competitions=bool(data.get("exclude_low_relevance_competitions", True)),
            min_team_matches_for_free_strength=int(data.get("min_team_matches_for_free_strength", 20)),
            low_sample_strength_shrinkage=bool(data.get("low_sample_strength_shrinkage", True)),
            as_of_date=data.get("as_of_date"),
        )


def apply_training_universe(matches: pd.DataFrame, config: TrainingUniverseConfig | dict[str, Any] | None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Filter and weight matches, returning filtered rows plus row/team audits."""
    cfg = config if isinstance(config, TrainingUniverseConfig) else TrainingUniverseConfig.from_mapping(config)
    working = matches.copy()
    working["_training_universe_row_id"] = range(len(working))
    if not cfg.enabled:
        working["sample_weight"] = 1.0
        include = pd.Series(True, index=working.index)
        reasons = pd.Series("included", index=working.index)
        return working.drop(columns=["_training_universe_row_id"]), _row_audit(working, reasons.tolist(), include), _team_audit(working, working)

    include = pd.Series(True, index=working.index)
    reasons = pd.Series("", index=working.index, dtype=object)

    if cfg.min_match_date and "date" in working.columns:
        dates = pd.to_datetime(working["date"], errors="coerce")
        too_old = dates < pd.to_datetime(cfg.min_match_date)
        _exclude(include, reasons, too_old, "before_min_match_date")

    if cfg.exclude_non_fifa_teams:
        teams = _team_values(working)
        non_fifa = teams["team_a"].isin(OBSCURE_NON_FIFA_TEAMS) | teams["team_b"].isin(OBSCURE_NON_FIFA_TEAMS)
        _exclude(include, reasons, non_fifa, "non_fifa_or_alternative_federation_team")

    if cfg.exclude_low_relevance_competitions:
        low_comp = _competition_text(working).apply(lambda text: any(term in text for term in LOW_RELEVANCE_COMPETITION_TERMS))
        _exclude(include, reasons, low_comp, "low_relevance_competition")

    fixture_like = working.get("goals_a", pd.Series(index=working.index)).isna() | working.get("goals_b", pd.Series(index=working.index)).isna()
    _exclude(include, reasons, fixture_like, "missing_score_or_future_fixture")

    filtered = working[include].copy()
    filtered["sample_weight"] = _sample_weights(filtered, cfg)
    if cfg.low_sample_strength_shrinkage:
        filtered["sample_weight"] *= _low_sample_weights(filtered, cfg.min_team_matches_for_free_strength)
    row_audit = _row_audit(working, reasons.mask(reasons.eq(""), "included").tolist(), include)
    team_audit = _team_audit(working, filtered)
    return filtered.drop(columns=["_training_universe_row_id"]), row_audit, team_audit


def training_universe_summary(row_audit: pd.DataFrame, team_audit: pd.DataFrame) -> pd.DataFrame:
    """Return a compact summary table for reports and model cards."""
    before = int(row_audit["rows_before"].iloc[0]) if not row_audit.empty else 0
    after = int(row_audit["included"].sum()) if not row_audit.empty and "included" in row_audit else 0
    rows = [
        {"metric": "rows_before_filtering", "value": before},
        {"metric": "rows_after_filtering", "value": after},
        {"metric": "rows_filtered", "value": before - after},
        {"metric": "teams_included", "value": int((pd.to_numeric(team_audit.get("included_matches", 0), errors="coerce") > 0).sum()) if not team_audit.empty else 0},
        {"metric": "teams_excluded", "value": int((pd.to_numeric(team_audit.get("included_matches", 0), errors="coerce") == 0).sum()) if not team_audit.empty else 0},
    ]
    if not row_audit.empty:
        for reason, frame in row_audit[~row_audit["included"]].groupby("reason"):
            rows.append({"metric": f"excluded_{reason}", "value": int(len(frame))})
    return pd.DataFrame(rows)


def write_training_universe_report(row_audit: pd.DataFrame, team_audit: pd.DataFrame, path: str) -> None:
    """Write a markdown audit report for the selected training universe."""
    output = pd.io.common.stringify_path(path)
    summary = training_universe_summary(row_audit, team_audit)
    excluded = row_audit[~row_audit["included"]].copy() if not row_audit.empty else pd.DataFrame()
    low_sample = team_audit[pd.to_numeric(team_audit.get("included_matches", 0), errors="coerce") < 20].copy() if not team_audit.empty else pd.DataFrame()
    lines = [
        "# Training Universe Audit",
        "",
        "Final-model training data is filtered and weighted before fitting. No bookmaker, betting-market, implied-odds, or odds-derived fields are used.",
        "",
        "## Summary",
        "",
        _markdown(summary),
        "",
        "## Excluded Rows by Reason",
        "",
        _markdown(excluded["reason"].value_counts().rename_axis("reason").reset_index(name="rows") if not excluded.empty else pd.DataFrame()),
        "",
        "## Teams With Low Included Sample",
        "",
        _markdown(low_sample.sort_values(["included_matches", "team"]).head(50) if not low_sample.empty else pd.DataFrame()),
    ]
    from pathlib import Path

    path_obj = Path(output)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    path_obj.write_text("\n".join(lines), encoding="utf-8")


def _exclude(include: pd.Series, reasons: pd.Series, mask: pd.Series, reason: str) -> None:
    active = mask.fillna(False)
    reasons.loc[active] = reasons.loc[active].apply(lambda existing: reason if existing == "" else f"{existing};{reason}")
    include.loc[active] = False


def _team_values(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"team_a": frame["team_a"].astype(str).str.strip(), "team_b": frame["team_b"].astype(str).str.strip()}, index=frame.index)


def _competition_text(frame: pd.DataFrame) -> pd.Series:
    pieces: list[pd.Series] = []
    for column in ("competition", "tournament"):
        if column in frame.columns:
            pieces.append(frame[column].fillna("").astype(str).str.lower())
    if not pieces:
        return pd.Series("", index=frame.index)
    return pd.concat(pieces, axis=1).agg(" ".join, axis=1)


def _sample_weights(frame: pd.DataFrame, cfg: TrainingUniverseConfig) -> pd.Series:
    weights = pd.Series(1.0, index=frame.index, dtype=float)
    comp_text = _competition_text(frame)
    for term, value in COMPETITION_WEIGHT_TERMS:
        weights.loc[comp_text.str.contains(term, regex=False, na=False)] *= float(value)
    if cfg.use_time_decay and "date" in frame.columns:
        dates = pd.to_datetime(frame["date"], errors="coerce")
        as_of = pd.to_datetime(cfg.as_of_date) if cfg.as_of_date else dates.max()
        ages = (as_of - dates).dt.days.clip(lower=0)
        weights *= np.power(0.5, ages / float(cfg.half_life_days))
    return weights.clip(lower=0.05, upper=2.0)


def _low_sample_weights(frame: pd.DataFrame, min_matches: int) -> pd.Series:
    counts = _team_match_counts(frame)
    weights = []
    for row in frame.itertuples(index=False):
        a = counts.get(str(row.team_a), 0)
        b = counts.get(str(row.team_b), 0)
        factor = min(1.0, max(min(a, b), 1) / max(float(min_matches), 1.0))
        weights.append(0.35 + 0.65 * factor)
    return pd.Series(weights, index=frame.index, dtype=float)


def _team_match_counts(frame: pd.DataFrame) -> dict[str, int]:
    teams = pd.concat([frame["team_a"].astype(str), frame["team_b"].astype(str)], ignore_index=True)
    return teams.value_counts().astype(int).to_dict()


def _row_audit(frame: pd.DataFrame, reasons: Iterable[str], include: pd.Series) -> pd.DataFrame:
    out = frame[["_training_universe_row_id", "date", "team_a", "team_b"]].copy()
    for column in ("competition", "tournament", "source"):
        if column in frame.columns:
            out[column] = frame[column]
    out["reason"] = list(reasons)
    out["included"] = include.astype(bool).to_numpy()
    out["rows_before"] = len(frame)
    return out


def _team_audit(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    before_counts = _team_match_counts(before)
    after_counts = _team_match_counts(after) if not after.empty else {}
    teams = sorted(set(before_counts) | set(after_counts))
    return pd.DataFrame(
        [
            {
                "team": team,
                "total_matches": int(before_counts.get(team, 0)),
                "included_matches": int(after_counts.get(team, 0)),
                "excluded_matches": int(before_counts.get(team, 0) - after_counts.get(team, 0)),
            }
            for team in teams
        ]
    )


def _markdown(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)
