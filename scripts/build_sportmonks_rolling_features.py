"""Build leakage-safe rolling Sportmonks team features from fixture-team rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.time_decay import (
    effective_sample_size,
    exponential_decay_weight,
    weighted_mean,
)
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

ROLLING_COLUMNS = [
    "date",
    "team_id",
    "team_name",
    "prior_matches",
    "goals_for_per_match",
    "goals_against_per_match",
    "xg_for_per_match",
    "xg_against_per_match",
    "xg_diff_per_match",
    "shots_for_per_match",
    "shots_against_per_match",
    "shots_on_target_for_per_match",
    "shots_on_target_against_per_match",
    "possession_pct_avg",
    "corners_for_per_match",
    "corners_against_per_match",
    "cards_for_per_match",
    "cards_against_per_match",
    "pressure_for_per_match",
    "pressure_against_per_match",
    "lineup_coverage_rate",
    "xg_coverage_rate",
    "pressure_coverage_rate",
    "sportmonks_coverage_score",
    "weighting_mode",
    "form_effective_matches",
    "strength_effective_matches",
    "profile_effective_matches",
    "lineup_effective_matches",
    "oldest_match_age_days_used",
    "newest_match_age_days_used",
    "mean_match_age_days_weighted",
    "form_weight_sum",
    "strength_weight_sum",
    "profile_weight_sum",
    "lineup_weight_sum",
    "time_decay_config_id",
    "leakage_safe",
    "source",
]

PER_MATCH_PAIRS = [
    ("goals_for", "goals_for_per_match"),
    ("goals_against", "goals_against_per_match"),
    ("xg_for", "xg_for_per_match"),
    ("xg_against", "xg_against_per_match"),
    ("shots_for", "shots_for_per_match"),
    ("shots_against", "shots_against_per_match"),
    ("shots_on_target_for", "shots_on_target_for_per_match"),
    ("shots_on_target_against", "shots_on_target_against_per_match"),
    ("corners_for", "corners_for_per_match"),
    ("corners_against", "corners_against_per_match"),
    ("pressure_for", "pressure_for_per_match"),
    ("pressure_against", "pressure_against_per_match"),
]


def build_rolling_features(
    team_match_features: str | Path,
    *,
    window_matches: int = 5,
    as_of_date: str = "2026-06-10",
    weighting_mode: str = "simple",
    form_half_life_days: float = 180,
    strength_half_life_days: float = 365,
    profile_half_life_days: float = 365,
    lineup_half_life_days: float = 180,
    form_max_age_days: float = 730,
    strength_max_age_days: float = 1095,
    profile_max_age_days: float = 1095,
    lineup_max_age_days: float = 540,
    min_effective_matches: float = 3,
) -> pd.DataFrame:
    """Build rolling features using strictly earlier matches only."""
    if weighting_mode not in {"simple", "exponential"}:
        raise ValueError("weighting_mode must be one of: simple, exponential")
    frame = pd.read_csv(team_match_features)
    if frame.empty:
        return pd.DataFrame(columns=ROLLING_COLUMNS)
    frame = frame.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame[frame["date"].notna()].copy()
    cutoff = pd.to_datetime(as_of_date)
    frame = frame[frame["date"] <= cutoff].copy()
    if frame.empty:
        return pd.DataFrame(columns=ROLLING_COLUMNS)
    for col in _numeric_columns():
        if col in frame.columns:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    for col in ("has_lineups", "has_xg", "has_pressure"):
        if col in frame.columns:
            frame[col] = frame[col].map(_bool_value).astype(float)

    rows: list[dict[str, object]] = []
    frame = frame.sort_values(["team_id", "date", "provider_fixture_id"])
    for _, match in frame.iterrows():
        team_id = match["team_id"]
        prior = frame[(frame["team_id"].eq(team_id)) & (frame["date"] < match["date"])].tail(window_matches)
        weights = _weights(prior, match["date"], weighting_mode=weighting_mode, form_half_life_days=form_half_life_days, strength_half_life_days=strength_half_life_days, profile_half_life_days=profile_half_life_days, lineup_half_life_days=lineup_half_life_days, form_max_age_days=form_max_age_days, strength_max_age_days=strength_max_age_days, profile_max_age_days=profile_max_age_days, lineup_max_age_days=lineup_max_age_days)
        row = {
            "date": match["date"].date().isoformat(),
            "team_id": team_id,
            "team_name": match.get("team_name"),
            "prior_matches": int(len(prior)),
            "weighting_mode": weighting_mode,
            "leakage_safe": True,
            "source": "sportmonks",
        }
        for source_col, output_col in PER_MATCH_PAIRS:
            group = _feature_group(source_col)
            row[output_col] = _weighted_or_simple_mean(prior, source_col, weights[group], weighting_mode)
        row["xg_diff_per_match"] = _diff(row.get("xg_for_per_match"), row.get("xg_against_per_match"))
        row["possession_pct_avg"] = _weighted_or_simple_mean(prior, "possession_pct_for", weights["profile"], weighting_mode)
        row["cards_for_per_match"] = _sum_mean(prior, ["yellow_cards_for", "red_cards_for"], weights["profile"], weighting_mode)
        row["cards_against_per_match"] = _sum_mean(prior, ["yellow_cards_against", "red_cards_against"], weights["profile"], weighting_mode)
        row["lineup_coverage_rate"] = _weighted_or_simple_mean(prior, "has_lineups", weights["lineup"], weighting_mode)
        row["xg_coverage_rate"] = _weighted_or_simple_mean(prior, "has_xg", weights["profile"], weighting_mode)
        row["pressure_coverage_rate"] = _weighted_or_simple_mean(prior, "has_pressure", weights["profile"], weighting_mode)
        row["sportmonks_coverage_score"] = _weighted_or_simple_mean(prior, "sportmonks_coverage_score", weights["strength"], weighting_mode)
        row.update(_decay_diagnostics(prior, weights, weighting_mode, min_effective_matches, match["date"]))
        rows.append(row)
    return pd.DataFrame(rows, columns=ROLLING_COLUMNS)


def _numeric_columns() -> list[str]:
    return [
        "goals_for",
        "goals_against",
        "xg_for",
        "xg_against",
        "shots_for",
        "shots_against",
        "shots_on_target_for",
        "shots_on_target_against",
        "possession_pct_for",
        "corners_for",
        "corners_against",
        "yellow_cards_for",
        "yellow_cards_against",
        "red_cards_for",
        "red_cards_against",
        "sportmonks_coverage_score",
        "pressure_for",
        "pressure_against",
    ]


def _mean(frame: pd.DataFrame, column: str) -> float | None:
    if frame.empty or column not in frame.columns:
        return None
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    if values.empty:
        return None
    return round(float(values.mean()), 6)


def _weighted_or_simple_mean(frame: pd.DataFrame, column: str, weights: list[float], weighting_mode: str) -> float | None:
    if weighting_mode == "simple":
        return _mean(frame, column)
    if frame.empty or column not in frame.columns:
        return None
    value = weighted_mean(frame[column], weights)
    if pd.isna(value):
        return None
    return round(float(value), 6)


def _sum_mean(frame: pd.DataFrame, columns: list[str], weights: list[float] | None = None, weighting_mode: str = "simple") -> float | None:
    if frame.empty or any(col not in frame.columns for col in columns):
        return None
    values = frame[columns].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1).dropna()
    if values.empty:
        return None
    if weighting_mode == "exponential" and weights is not None:
        value = weighted_mean(frame[columns].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1), weights)
        if pd.isna(value):
            return None
        return round(float(value), 6)
    return round(float(values.mean()), 6)


def _diff(left: object, right: object) -> float | None:
    if left is None or right is None or pd.isna(left) or pd.isna(right):
        return None
    return round(float(left) - float(right), 6)


def _bool_value(value: object) -> bool:
    if value is None or pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y"}
    return bool(value)


def _feature_group(column: str) -> str:
    if column in {"goals_for", "goals_against"}:
        return "form"
    if column.startswith(("xg_", "shots_", "pressure_", "corners_")):
        return "profile"
    return "strength"


def _weights(
    prior: pd.DataFrame,
    as_of: pd.Timestamp,
    *,
    weighting_mode: str,
    form_half_life_days: float,
    strength_half_life_days: float,
    profile_half_life_days: float,
    lineup_half_life_days: float,
    form_max_age_days: float,
    strength_max_age_days: float,
    profile_max_age_days: float,
    lineup_max_age_days: float,
) -> dict[str, list[float]]:
    if prior.empty:
        return {key: [] for key in ("form", "strength", "profile", "lineup")}
    ages = [(as_of - date).days for date in prior["date"]]
    if any(age <= 0 for age in ages):
        raise ValueError("Rolling features received non-prior matches; dates must be strictly earlier than current match date")
    if weighting_mode == "simple":
        ones = [1.0] * len(prior)
        return {key: ones for key in ("form", "strength", "profile", "lineup")}
    specs = {
        "form": (form_half_life_days, form_max_age_days),
        "strength": (strength_half_life_days, strength_max_age_days),
        "profile": (profile_half_life_days, profile_max_age_days),
        "lineup": (lineup_half_life_days, lineup_max_age_days),
    }
    out: dict[str, list[float]] = {}
    for key, (half_life, max_age) in specs.items():
        out[key] = [
            0.0 if age > max_age else exponential_decay_weight(age, half_life)
            for age in ages
        ]
    return out


def _decay_diagnostics(
    prior: pd.DataFrame,
    weights: dict[str, list[float]],
    weighting_mode: str,
    min_effective_matches: float,
    current_date: pd.Timestamp,
) -> dict[str, object]:
    if prior.empty:
        ages: list[float] = []
    else:
        ages = [(current_date - date).days for date in prior["date"]]
    profile_weights = weights.get("profile", [])
    used_ages = [age for age, weight in zip(ages, profile_weights) if weight > 0]
    mean_age = weighted_mean(ages, profile_weights) if ages else float("nan")
    config_id = f"{weighting_mode}:min_eff={min_effective_matches}"
    return {
        "form_effective_matches": round(effective_sample_size(weights.get("form", [])), 6),
        "strength_effective_matches": round(effective_sample_size(weights.get("strength", [])), 6),
        "profile_effective_matches": round(effective_sample_size(weights.get("profile", [])), 6),
        "lineup_effective_matches": round(effective_sample_size(weights.get("lineup", [])), 6),
        "oldest_match_age_days_used": max(used_ages) if used_ages else None,
        "newest_match_age_days_used": min(used_ages) if used_ages else None,
        "mean_match_age_days_weighted": round(float(mean_age), 6) if not pd.isna(mean_age) else None,
        "form_weight_sum": round(float(sum(weights.get("form", []))), 6),
        "strength_weight_sum": round(float(sum(weights.get("strength", []))), 6),
        "profile_weight_sum": round(float(sum(weights.get("profile", []))), 6),
        "lineup_weight_sum": round(float(sum(weights.get("lineup", []))), 6),
        "time_decay_config_id": config_id,
    }


def build_time_decay_report(features: pd.DataFrame) -> str:
    """Build a compact time-decay diagnostics report."""
    lines = ["# Time Decay Diagnostics", "", "Experimental Sportmonks rolling-feature weighting diagnostics.", ""]
    if features.empty:
        lines.append("No rows.")
        return "\n".join(lines)
    latest = features.sort_values(["team_id", "date"]).groupby("team_id", as_index=False).tail(1)
    lines.extend(
        [
            f"- rolling rows: `{len(features)}`",
            f"- teams: `{latest['team_id'].nunique()}`",
            f"- weighting modes: `{', '.join(sorted(features['weighting_mode'].dropna().astype(str).unique()))}`",
            f"- average form effective matches: `{latest['form_effective_matches'].mean():.3f}`",
            f"- average profile effective matches: `{latest['profile_effective_matches'].mean():.3f}`",
            "",
            "## Lowest Effective Samples",
            "",
            _markdown_table(latest.sort_values("form_effective_matches").head(10)[["team_name", "prior_matches", "form_effective_matches", "mean_match_age_days_weighted"]]),
            "",
            "## Oldest Weighted Profiles",
            "",
            _markdown_table(latest.sort_values("mean_match_age_days_weighted", ascending=False).head(10)[["team_name", "prior_matches", "profile_effective_matches", "mean_match_age_days_weighted"]]),
            "",
        ]
    )
    return "\n".join(lines)


def _markdown_table(frame: pd.DataFrame) -> str:
    headers = list(frame.columns)
    rows = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in frame.iterrows():
        rows.append("| " + " | ".join(_fmt(row[col]) for col in headers) + " |")
    return "\n".join(rows)


def _fmt(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks rolling feature building."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-match-features", default=str(data_dir("processed", "sportmonks_team_match_features.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_team_rolling_features.csv")))
    parser.add_argument("--window-matches", type=int, default=5)
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--weighting-mode", choices=["simple", "exponential"], default="simple")
    parser.add_argument("--form-half-life-days", type=float, default=180)
    parser.add_argument("--strength-half-life-days", type=float, default=365)
    parser.add_argument("--profile-half-life-days", type=float, default=365)
    parser.add_argument("--lineup-half-life-days", type=float, default=180)
    parser.add_argument("--form-max-age-days", type=float, default=730)
    parser.add_argument("--strength-max-age-days", type=float, default=1095)
    parser.add_argument("--profile-max-age-days", type=float, default=1095)
    parser.add_argument("--lineup-max-age-days", type=float, default=540)
    parser.add_argument("--min-effective-matches", type=float, default=3)
    parser.add_argument("--include-time-decay-diagnostics", action="store_true")
    parser.add_argument("--diagnostics-output", default=str(ROOT / "reports" / "tables" / "time_decay_diagnostics.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write leakage-safe rolling Sportmonks features."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        features = build_rolling_features(
            args.team_match_features,
            window_matches=args.window_matches,
            as_of_date=args.as_of_date,
            weighting_mode=args.weighting_mode,
            form_half_life_days=args.form_half_life_days,
            strength_half_life_days=args.strength_half_life_days,
            profile_half_life_days=args.profile_half_life_days,
            lineup_half_life_days=args.lineup_half_life_days,
            form_max_age_days=args.form_max_age_days,
            strength_max_age_days=args.strength_max_age_days,
            profile_max_age_days=args.profile_max_age_days,
            lineup_max_age_days=args.lineup_max_age_days,
            min_effective_matches=args.min_effective_matches,
        )
        write_csv_artifact(
            features,
            args.output,
            artifact_type="sportmonks_team_rolling_features",
            source_paths=[args.team_match_features],
            params={
                "window_matches": args.window_matches,
                "as_of_date": args.as_of_date,
                "weighting_mode": args.weighting_mode,
                "form_half_life_days": args.form_half_life_days,
                "strength_half_life_days": args.strength_half_life_days,
                "profile_half_life_days": args.profile_half_life_days,
                "lineup_half_life_days": args.lineup_half_life_days,
                "form_max_age_days": args.form_max_age_days,
                "strength_max_age_days": args.strength_max_age_days,
                "profile_max_age_days": args.profile_max_age_days,
                "lineup_max_age_days": args.lineup_max_age_days,
            },
            overwrite=True,
        )
        if args.include_time_decay_diagnostics:
            diagnostics = Path(args.diagnostics_output)
            diagnostics.parent.mkdir(parents=True, exist_ok=True)
            diagnostics.write_text(build_time_decay_report(features), encoding="utf-8")
            print(f"wrote time-decay diagnostics to {diagnostics.resolve()}")
        print(f"wrote Sportmonks rolling features to {Path(args.output).resolve()}")
        print(f"rolling rows: {len(features)}")
        print("leakage_safe: true; rolling windows use strictly earlier matches only")

    run_script("wc26.build_sportmonks_rolling_features", _run)


if __name__ == "__main__":
    main()
