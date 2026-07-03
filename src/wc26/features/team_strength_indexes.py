"""Team-strength index construction from leakage-safe Sportmonks national features."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

INDEX_COLUMNS = [
    "team_id",
    "team_name",
    "as_of_date",
    "matches_available",
    "data_coverage_score",
    "xg_coverage_rate",
    "lineup_coverage_rate",
    "pressure_coverage_rate",
    "attack_creation_score",
    "attack_finishing_score",
    "defense_prevention_score",
    "defense_outcome_score",
    "pressure_score",
    "form_score",
    "rating_prior_score",
    "overall_attack_score",
    "overall_defense_score",
    "overall_team_strength_score",
    "score_confidence",
    "weighting_mode",
    "form_effective_matches",
    "strength_effective_matches",
    "profile_effective_matches",
    "mean_match_age_days_weighted",
    "recency_confidence_score",
    "source",
]


@dataclass(frozen=True)
class IndexBuildConfig:
    """Controls robust standardization and shrinkage for team indexes."""

    as_of_date: str = "2026-06-10"
    min_full_confidence_matches: int = 8
    winsor_quantile: float = 0.05
    effective_matches_for_full_confidence: float = 6.0
    match_confidence_weight: float = 0.45
    coverage_confidence_weight: float = 0.35
    recency_confidence_weight: float = 0.20
    recency_half_confidence_days: float = 730.0


def build_team_strength_indexes(
    team_match_features: str | Path,
    rolling_features: str | Path,
    *,
    fixture_input: str | Path | None = None,
    as_of_date: str = "2026-06-10",
) -> pd.DataFrame:
    """Build one leakage-safe team-strength index row per team."""
    cfg = IndexBuildConfig(as_of_date=as_of_date)
    rolling = pd.read_csv(rolling_features)
    if rolling.empty:
        return pd.DataFrame(columns=INDEX_COLUMNS)
    rolling = rolling.copy()
    rolling["date"] = pd.to_datetime(rolling["date"], errors="coerce")
    cutoff = pd.to_datetime(as_of_date)
    rolling = rolling[rolling["date"].notna() & (rolling["date"] <= cutoff)].copy()
    if rolling.empty:
        return pd.DataFrame(columns=INDEX_COLUMNS)
    latest = rolling.sort_values(["team_id", "date"]).groupby("team_id", as_index=False).tail(1).copy()
    latest["team_id"] = latest["team_id"].astype("string")

    match_counts = _match_counts(team_match_features, as_of_date)
    latest = latest.merge(match_counts, on="team_id", how="left")
    latest["matches_available"] = latest["matches_available"].fillna(latest["prior_matches"]).fillna(0).astype(int)

    fixture_ratings = _fixture_rating_prior(fixture_input)
    if not fixture_ratings.empty:
        latest = latest.merge(fixture_ratings, on="team_id", how="left")
    else:
        latest["rating_prior_raw"] = np.nan

    numeric_cols = [
        "goals_for_per_match",
        "goals_against_per_match",
        "xg_for_per_match",
        "xg_against_per_match",
        "shots_for_per_match",
        "shots_against_per_match",
        "shots_on_target_for_per_match",
        "shots_on_target_against_per_match",
        "pressure_coverage_rate",
        "sportmonks_coverage_score",
        "lineup_coverage_rate",
        "xg_coverage_rate",
        "pressure_for_per_match",
        "pressure_against_per_match",
        "rating_prior_raw",
        "form_effective_matches",
        "strength_effective_matches",
        "profile_effective_matches",
        "mean_match_age_days_weighted",
    ]
    for col in numeric_cols:
        if col in latest.columns:
            latest[col] = pd.to_numeric(latest[col], errors="coerce")
        else:
            latest[col] = np.nan

    z = {col: robust_zscore(latest[col], winsor_quantile=cfg.winsor_quantile) for col in numeric_cols}
    xg_cov = latest["xg_coverage_rate"].fillna(0.0).clip(0.0, 1.0)
    pressure_cov = latest["pressure_coverage_rate"].fillna(0.0).clip(0.0, 1.0)
    coverage = latest["sportmonks_coverage_score"].fillna(0.0).clip(0.0, 1.0)
    effective_matches = latest[["form_effective_matches", "strength_effective_matches", "profile_effective_matches"]].mean(axis=1, skipna=True)
    effective_matches = effective_matches.fillna(latest["matches_available"])
    match_confidence = (effective_matches / cfg.effective_matches_for_full_confidence).clip(0.0, 1.0)
    mean_age = latest["mean_match_age_days_weighted"]
    recency_confidence = np.exp(-mean_age.fillna(0.0).clip(lower=0.0) / cfg.recency_half_confidence_days)
    recency_confidence = recency_confidence.where(mean_age.notna(), match_confidence)
    confidence = (
        cfg.match_confidence_weight * match_confidence
        + cfg.coverage_confidence_weight * coverage
        + cfg.recency_confidence_weight * recency_confidence
    ).clip(0.0, 1.0)

    shot_creation = _mean_series(
        [
            z["shots_for_per_match"],
            z["shots_on_target_for_per_match"],
            z["xg_for_per_match"] * xg_cov,
        ]
    )
    attack_creation = shrink_score(shot_creation, confidence)

    finishing_raw = (z["goals_for_per_match"] - z["xg_for_per_match"]) * xg_cov
    attack_finishing = shrink_score(finishing_raw, confidence * xg_cov)

    prevention_raw = _mean_series(
        [
            -z["shots_against_per_match"],
            -z["shots_on_target_against_per_match"],
            -z["xg_against_per_match"] * xg_cov,
        ]
    )
    defense_prevention = shrink_score(prevention_raw, confidence)

    defense_outcome = shrink_score(-z["goals_against_per_match"], confidence)
    pressure = shrink_score((z["pressure_for_per_match"] - z["pressure_against_per_match"]) * pressure_cov, confidence * pressure_cov)
    form = shrink_score(z["goals_for_per_match"] - z["goals_against_per_match"], confidence)
    rating_prior = shrink_score(z["rating_prior_raw"].fillna(0.0), confidence.where(latest["rating_prior_raw"].notna(), 0.0))

    overall_attack = shrink_score(0.70 * attack_creation + 0.30 * attack_finishing, confidence)
    overall_defense = shrink_score(0.65 * defense_prevention + 0.35 * defense_outcome, confidence)
    overall = shrink_score(
        0.34 * overall_attack + 0.34 * overall_defense + 0.12 * pressure + 0.10 * form + 0.10 * rating_prior,
        confidence,
    )

    out = pd.DataFrame(
        {
            "team_id": latest["team_id"],
            "team_name": latest["team_name"],
            "as_of_date": as_of_date,
            "matches_available": latest["matches_available"],
            "data_coverage_score": coverage.round(4),
            "xg_coverage_rate": xg_cov.round(4),
            "lineup_coverage_rate": latest["lineup_coverage_rate"].fillna(0.0).clip(0, 1).round(4),
            "pressure_coverage_rate": pressure_cov.round(4),
            "attack_creation_score": attack_creation.round(6),
            "attack_finishing_score": attack_finishing.round(6),
            "defense_prevention_score": defense_prevention.round(6),
            "defense_outcome_score": defense_outcome.round(6),
            "pressure_score": pressure.round(6),
            "form_score": form.round(6),
            "rating_prior_score": rating_prior.round(6),
            "overall_attack_score": overall_attack.round(6),
            "overall_defense_score": overall_defense.round(6),
            "overall_team_strength_score": overall.round(6),
            "score_confidence": confidence.round(4),
            "weighting_mode": latest.get("weighting_mode", pd.Series("simple", index=latest.index)).fillna("simple"),
            "form_effective_matches": latest["form_effective_matches"].fillna(latest["matches_available"]).round(6),
            "strength_effective_matches": latest["strength_effective_matches"].fillna(latest["matches_available"]).round(6),
            "profile_effective_matches": latest["profile_effective_matches"].fillna(latest["matches_available"]).round(6),
            "mean_match_age_days_weighted": mean_age.round(6),
            "recency_confidence_score": recency_confidence.round(4),
            "source": "sportmonks_national_team_strength_v1",
        }
    )
    return out[INDEX_COLUMNS].sort_values("overall_team_strength_score", ascending=False).reset_index(drop=True)


def robust_zscore(series: pd.Series, *, winsor_quantile: float = 0.05) -> pd.Series:
    """Return winsorized robust z-scores using median and MAD."""
    values = pd.to_numeric(series, errors="coerce")
    non_null = values.dropna()
    if non_null.empty:
        return pd.Series(0.0, index=series.index)
    lo = non_null.quantile(winsor_quantile)
    hi = non_null.quantile(1.0 - winsor_quantile)
    clipped = values.clip(lower=lo, upper=hi)
    median = clipped.median()
    mad = (clipped - median).abs().median()
    scale = 1.4826 * mad
    if not np.isfinite(scale) or scale <= 1e-9:
        std = clipped.std(ddof=0)
        scale = std if np.isfinite(std) and std > 1e-9 else 1.0
    return ((clipped - median) / scale).fillna(0.0).clip(-4.0, 4.0)


def shrink_score(score: pd.Series, confidence: pd.Series | float) -> pd.Series:
    """Shrink standardized scores toward neutral by confidence."""
    conf = confidence if isinstance(confidence, pd.Series) else pd.Series(float(confidence), index=score.index)
    return pd.to_numeric(score, errors="coerce").fillna(0.0) * pd.to_numeric(conf, errors="coerce").fillna(0.0).clip(0.0, 1.0)


def _mean_series(series: list[pd.Series]) -> pd.Series:
    frame = pd.concat(series, axis=1)
    return frame.mean(axis=1, skipna=True).fillna(0.0)


def _match_counts(team_match_features: str | Path, as_of_date: str) -> pd.DataFrame:
    path = Path(team_match_features)
    if not path.exists():
        return pd.DataFrame(columns=["team_id", "matches_available"])
    frame = pd.read_csv(path, usecols=lambda col: col in {"team_id", "date", "provider_fixture_id"})
    if frame.empty:
        return pd.DataFrame(columns=["team_id", "matches_available"])
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame[frame["date"].notna() & (frame["date"] <= pd.to_datetime(as_of_date))].copy()
    frame["team_id"] = frame["team_id"].astype("string")
    return frame.groupby("team_id", as_index=False)["provider_fixture_id"].nunique().rename(
        columns={"provider_fixture_id": "matches_available"}
    )


def _fixture_rating_prior(fixture_input: str | Path | None) -> pd.DataFrame:
    if fixture_input is None or not Path(fixture_input).exists():
        return pd.DataFrame(columns=["team_id", "rating_prior_raw"])
    fixtures = pd.read_csv(fixture_input)
    rows: list[dict[str, Any]] = []
    for side in ("team_a", "team_b"):
        id_col = f"sportmonks_{side}_id"
        rating_col = f"{side}_rating"
        if id_col not in fixtures.columns or rating_col not in fixtures.columns:
            continue
        part = fixtures[[id_col, rating_col]].dropna().copy()
        part.columns = ["team_id", "rating_prior_raw"]
        rows.extend(part.to_dict("records"))
    if not rows:
        return pd.DataFrame(columns=["team_id", "rating_prior_raw"])
    frame = pd.DataFrame(rows)
    frame["team_id"] = frame["team_id"].map(_id_text).astype("string")
    frame["rating_prior_raw"] = pd.to_numeric(frame["rating_prior_raw"], errors="coerce")
    return frame.groupby("team_id", as_index=False)["rating_prior_raw"].mean()


def _id_text(value: Any) -> str | Any:
    if value is None or pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text
