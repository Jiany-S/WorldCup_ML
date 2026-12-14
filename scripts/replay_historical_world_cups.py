"""Replay historical World Cups for tournament-level model validation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.evaluation.tournament_replay_metrics import match_replay_metrics, tournament_replay_metrics
from wc26.ingestion.replay_results import regulation_results
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel, CalibratedEnsembleV2Model
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel
from wc26.schemas.historical_world_cup import validate_historical_world_cup_pack
from wc26.simulation.monte_carlo import simulate_group_stage
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.parsing import parse_bool
from wc26.utils.script_runner import run_script


REQUIRED_FILES = ("fixtures.csv", "teams.csv", "actual_results.csv", "pre_tournament_features.csv")
FIXTURE_COLUMNS = ["fixture_id", "date", "stage", "group", "team_a", "team_b", "neutral_site", "host_team_a", "host_team_b", "venue", "match_no"]
TEAM_COLUMNS = ["team", "group", "confederation", "host", "same_continent_as_host"]
ACTUAL_COLUMNS = ["fixture_id", "team_a", "team_b", "goals_a", "goals_b", "knockout_winner", "decided_by"]
PRE_TOURNAMENT_COLUMNS = [
    "team",
    "fifa_rank",
    "elo_rating",
    "host",
    "same_continent_as_host",
    "squad_value",
    "top5_league_players",
    "champions_league_players",
    "europa_league_players",
    "average_age",
    "coach_tenure",
    "recent_goals_for",
    "recent_goals_against",
    "recent_xg_for",
    "recent_xg_against",
    "data_coverage_score",
]
SQUAD_SIGNAL_COLUMNS = [
    "squad_value",
    "top5_league_players",
    "champions_league_players",
    "average_age",
]
STAGE_COLUMNS = [
    "team",
    "qualify_rate",
    "reach_round_of_16_rate",
    "reach_quarter_final_rate",
    "reach_semi_final_rate",
    "reach_final_rate",
    "champion_rate",
]
MODEL_VARIANTS = {
    "baseline_v2",
    "team_strength_v1",
    "calibrated_ensemble_v1",
    "calibrated_ensemble_v2",
    "regularized_wc_poisson_v1",
}
RATING_PRIOR_SOURCES = {
    "internal_rating",
    "fifa_rank",
    "fifa_points",
    "fifa_rank_and_points",
    "none",
}
ACTUAL_OUTCOMES = {
    2010: {
        "actual_champion": "Spain",
        "actual_runner_up": "Netherlands",
        "actual_semi_finalists": "Spain; Netherlands; Germany; Uruguay",
    },
    2014: {
        "actual_champion": "Germany",
        "actual_runner_up": "Argentina",
        "actual_semi_finalists": "Germany; Argentina; Netherlands; Brazil",
    },
    2018: {
        "actual_champion": "France",
        "actual_runner_up": "Croatia",
        "actual_semi_finalists": "France; Croatia; Belgium; England",
    },
    2022: {
        "actual_champion": "Argentina",
        "actual_runner_up": "France",
        "actual_semi_finalists": "Argentina; France; Croatia; Morocco",
    },
}


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", default="2010,2014,2018,2022")
    parser.add_argument("--n-sims", type=int, default=100000)
    parser.add_argument("--models", default="baseline_v2,team_strength_v1,calibrated_ensemble_v1")
    parser.add_argument("--historical-root", default=str(ROOT / "data" / "historical" / "world_cups"))
    parser.add_argument("--match-features", default=str(ROOT / "data" / "processed" / "match_features_rated.csv"))
    parser.add_argument("--output-dir", default=str(ROOT / "data" / "processed" / "historical_replays"))
    parser.add_argument("--report-dir", default=str(ROOT / "reports" / "tables" / "historical_replays"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rating-prior-sources", default="internal_rating")
    parser.add_argument("--strict-rating-source", action="store_true")
    return parser


def parse_list(value: str) -> list[str]:
    """Parse a comma-separated CLI list."""
    return [item.strip() for item in str(value).split(",") if item.strip()]


def load_world_cup_inputs(root: Path, year: int) -> tuple[dict[str, pd.DataFrame] | None, str]:
    """Load one historical World Cup directory if all required files exist."""
    year_dir = root / str(year)
    missing = [name for name in REQUIRED_FILES if not (year_dir / name).exists()]
    if missing:
        return None, f"missing required historical files: {', '.join(missing)}"
    fixtures = pd.read_csv(year_dir / "fixtures.csv")
    teams = pd.read_csv(year_dir / "teams.csv")
    actual = pd.read_csv(year_dir / "actual_results.csv")
    features = pd.read_csv(year_dir / "pre_tournament_features.csv")
    _validate_columns(fixtures, {"fixture_id", "date", "stage", "team_a", "team_b"}, year, "fixtures.csv")
    _validate_columns(teams, {"team"}, year, "teams.csv")
    _validate_columns(actual, {"fixture_id", "team_a", "team_b", "goals_a", "goals_b"}, year, "actual_results.csv")
    _validate_columns(features, {"team"}, year, "pre_tournament_features.csv")
    fixtures["date"] = pd.to_datetime(fixtures["date"], errors="coerce")
    start = tournament_start_date(fixtures)
    validation = validate_historical_world_cup_pack(
        fixtures,
        teams,
        actual,
        features,
        tournament_start=start,
    )
    if not validation.ok:
        raise ValueError(f"{year} historical World Cup pack failed validation: {'; '.join(validation.errors)}")
    packaged = root.resolve() == (ROOT / "data/historical/world_cups").resolve()
    known_ids = fixtures.fixture_id.astype(str).str.fullmatch(fr"{year}_\d{{3}}").any()
    if year in (2010, 2014, 2018, 2022) and (packaged or known_ids):
        actual = regulation_results(fixtures, actual, root.parent.parent / "raw/openfootball_worldcup", year)
    else:
        # Custom packs supply their own regulation-time goals.
        actual = fixtures[["fixture_id", "stage"]].merge(actual, on="fixture_id", how="right", validate="1:1")
    return {"fixtures": fixtures, "teams": teams, "actual": actual, "features": features}, "loaded"


def _validate_columns(frame: pd.DataFrame, required: set[str], year: int, name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{year}/{name} missing required columns: {sorted(missing)}")


def tournament_start_date(fixtures: pd.DataFrame) -> pd.Timestamp:
    """Return the first fixture date."""
    dates = pd.to_datetime(fixtures["date"], errors="coerce").dropna()
    if dates.empty:
        raise ValueError("Historical fixtures must include at least one valid date")
    return pd.Timestamp(dates.min())


def load_training_matches(path: Path, start_date: pd.Timestamp) -> pd.DataFrame:
    """Load training matches strictly before tournament start."""
    if not path.exists():
        return _fallback_world_cup_training(start_date)
    matches = pd.read_csv(path)
    if "date" not in matches.columns:
        return _fallback_world_cup_training(start_date)
    matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
    filtered = matches[matches["date"] < start_date].copy()
    if filtered.empty:
        return _fallback_world_cup_training(start_date)
    return filtered


def _fallback_world_cup_training(start_date: pd.Timestamp) -> pd.DataFrame:
    """Use prior local World Cup rows when full match features do not cover an old replay."""
    fallback = ROOT / "data" / "interim" / "world_cup_matches.csv"
    if not fallback.exists():
        return pd.DataFrame()
    matches = pd.read_csv(fallback)
    matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
    matches = matches[matches["date"] < start_date].copy()
    if matches.empty:
        return matches
    if "competition" not in matches.columns:
        matches["competition"] = "FIFA World Cup"
    return matches


def prepare_fixture_features(fixtures: pd.DataFrame, features: pd.DataFrame) -> pd.DataFrame:
    """Attach pre-tournament team features to side A and side B."""
    out = fixtures.copy()
    feature_map = features.set_index("team")
    for side, team_col in (("team_a", "team_a"), ("team_b", "team_b")):
        joined = out[team_col].map(lambda value: feature_map.loc[value].to_dict() if value in feature_map.index else {})
        side_rows = pd.DataFrame(list(joined), index=out.index)
        for col in side_rows.columns:
            if col == "team":
                continue
            dest = f"{side}_{_feature_name(col)}"
            out[dest] = side_rows[col]
    out["neutral_site"] = out.get("neutral_site", True).map(parse_bool) if "neutral_site" in out.columns else True
    return out


def prepare_rating_prior_features(
    fixtures: pd.DataFrame,
    features: pd.DataFrame,
    *,
    rating_prior_source: str,
) -> pd.DataFrame:
    """Prepare side-specific features for one rating-prior source."""
    out = prepare_fixture_features(fixtures, features)
    if rating_prior_source == "internal_rating":
        _copy_pair_feature(out, "team_a_elo_rating", "team_b_elo_rating", "team_a_rating", "team_b_rating")
        _clear_pair_feature(out, "team_a_fifa_rank", "team_b_fifa_rank")
        _clear_pair_feature(out, "team_a_fifa_points", "team_b_fifa_points")
    elif rating_prior_source == "fifa_rank":
        _copy_pair_feature(out, "team_a_fifa_rank", "team_b_fifa_rank", "team_a_rating_rank", "team_b_rating_rank")
        _clear_pair_feature(out, "team_a_rating", "team_b_rating")
        _clear_pair_feature(out, "team_a_elo_rating", "team_b_elo_rating")
        _clear_pair_feature(out, "team_a_fifa_points", "team_b_fifa_points")
    elif rating_prior_source == "fifa_points":
        _copy_pair_feature(out, "team_a_fifa_points", "team_b_fifa_points", "team_a_rating", "team_b_rating")
        _clear_pair_feature(out, "team_a_rating_rank", "team_b_rating_rank")
        _clear_pair_feature(out, "team_a_elo_rating", "team_b_elo_rating")
        _clear_pair_feature(out, "team_a_fifa_rank", "team_b_fifa_rank")
    elif rating_prior_source == "fifa_rank_and_points":
        _copy_pair_feature(out, "team_a_fifa_points", "team_b_fifa_points", "team_a_rating", "team_b_rating")
        _copy_pair_feature(out, "team_a_fifa_rank", "team_b_fifa_rank", "team_a_rating_rank", "team_b_rating_rank")
        _clear_pair_feature(out, "team_a_elo_rating", "team_b_elo_rating")
    elif rating_prior_source == "none":
        _clear_pair_feature(out, "team_a_rating", "team_b_rating")
        _clear_pair_feature(out, "team_a_rating_rank", "team_b_rating_rank")
        _clear_pair_feature(out, "team_a_elo_rating", "team_b_elo_rating")
        _clear_pair_feature(out, "team_a_fifa_rank", "team_b_fifa_rank")
        _clear_pair_feature(out, "team_a_fifa_points", "team_b_fifa_points")
    out["rating_prior_source"] = rating_prior_source
    return out


def _copy_pair_feature(out: pd.DataFrame, left_source: str, right_source: str, left_dest: str, right_dest: str) -> None:
    if left_source in out.columns:
        out[left_dest] = out[left_source]
    if right_source in out.columns:
        out[right_dest] = out[right_source]
    if left_dest in out.columns and right_dest in out.columns:
        diff = pd.to_numeric(out[left_dest], errors="coerce") - pd.to_numeric(out[right_dest], errors="coerce")
        if left_dest.endswith("_rank"):
            out["rating_rank_diff"] = diff
        else:
            out["rating_diff"] = diff


def _clear_pair_feature(out: pd.DataFrame, left: str, right: str) -> None:
    out[left] = pd.NA
    out[right] = pd.NA
    if left == "team_a_rating_rank":
        out["rating_rank_diff"] = pd.NA
    elif left == "team_a_rating":
        out["rating_diff"] = pd.NA


def apply_rating_prior_to_training(training: pd.DataFrame, *, rating_prior_source: str) -> pd.DataFrame:
    """Return training rows adjusted for a rating-prior source comparison."""
    out = training.copy()
    if rating_prior_source == "none":
        for col in ["team_a_rating", "team_b_rating", "rating_diff", "team_a_rating_rank", "team_b_rating_rank", "rating_rank_diff"]:
            if col in out.columns:
                out[col] = pd.NA
    return out


def features_for_rating_source(features: pd.DataFrame, *, rating_prior_source: str) -> pd.DataFrame:
    """Return pre-tournament team features scoped to the requested rating source."""
    out = features.copy()
    if rating_prior_source == "internal_rating":
        for col in ["fifa_rank", "fifa_points"]:
            if col in out.columns:
                out[col] = pd.NA
    elif rating_prior_source == "fifa_rank":
        for col in ["elo_rating", "fifa_points"]:
            if col in out.columns:
                out[col] = pd.NA
    elif rating_prior_source == "fifa_points":
        for col in ["elo_rating", "fifa_rank"]:
            if col in out.columns:
                out[col] = pd.NA
    elif rating_prior_source == "fifa_rank_and_points":
        if "elo_rating" in out.columns:
            out["elo_rating"] = pd.NA
    elif rating_prior_source == "none":
        for col in ["elo_rating", "fifa_rank", "fifa_points"]:
            if col in out.columns:
                out[col] = pd.NA
    return out


def _feature_name(name: str) -> str:
    mapping = {
        "elo_rating": "elo_rating",
        "fifa_rank": "fifa_rank",
        "squad_value": "squad_value",
        "top5_league_players": "top5_league_players",
        "champions_league_players": "champions_league_players",
        "data_coverage_score": "data_coverage_score",
    }
    return mapping.get(str(name), str(name))


def build_model(
    variant: str,
    training: pd.DataFrame,
    year: int,
    output_dir: Path,
    *,
    rating_prior_source: str = "internal_rating",
) -> Any:
    """Instantiate and fit a replay model variant."""
    if training.empty:
        raise ValueError("no training matches before tournament start")
    no_rating = rating_prior_source == "none"
    baseline = FeatureAwareBaselineModel(rating_weight=0.0, rank_weight=0.0) if no_rating else FeatureAwareBaselineModel()
    if variant == "baseline_v2":
        return baseline.fit(training)
    if variant == "team_strength_v1":
        return TeamStrengthModel(index_path=output_dir / f"{year}_team_strength_indexes.csv", base_model=baseline).fit(training)
    if variant == "calibrated_ensemble_v1":
        return CalibratedEnsembleModel(
            baseline_model=baseline,
            team_strength_model=TeamStrengthModel(index_path=output_dir / f"{year}_team_strength_indexes.csv", base_model=baseline),
        ).fit(training)
    if variant == "calibrated_ensemble_v2":
        v1_baseline = FeatureAwareBaselineModel(rating_weight=0.0, rank_weight=0.0) if no_rating else FeatureAwareBaselineModel()
        return CalibratedEnsembleV2Model(
            regularized_model=RegularizedWorldCupPoissonModel(),
            calibrated_v1_model=CalibratedEnsembleModel(
                baseline_model=v1_baseline,
                team_strength_model=TeamStrengthModel(index_path=output_dir / f"{year}_team_strength_indexes.csv", base_model=v1_baseline),
            ),
            baseline_model=baseline,
            rating_prior_source=rating_prior_source,
        ).fit(training)
    if variant == "regularized_wc_poisson_v1":
        return RegularizedWorldCupPoissonModel().fit(training)
    raise ValueError(f"Unsupported replay model variant: {variant}")


def model_warning(variant: str, year: int, output_dir: Path) -> str:
    """Return diagnostic warning for replay model setup."""
    if variant == "team_strength_v1" and not (output_dir / f"{year}_team_strength_indexes.csv").exists():
        return (
            f"team_strength_v1 fallback active: no historical team-strength index found for {year}; "
            "predictions equal baseline_v2."
        )
    if variant == "calibrated_ensemble_v2" and not (output_dir / f"{year}_team_strength_indexes.csv").exists():
        return (
            f"calibrated_ensemble_v2 partial fallback active: no historical team-strength index found for {year}; "
            "its calibrated_v1 component uses baseline-equivalent team-strength behavior."
        )
    return ""


def missing_rating_source_reason(features: pd.DataFrame, rating_prior_source: str) -> str | None:
    """Return an explicit skip reason for unavailable rating-prior sources."""
    if rating_prior_source in {"internal_rating", "none"}:
        return None
    required = {
        "fifa_rank": ["fifa_rank"],
        "fifa_points": ["fifa_points"],
        "fifa_rank_and_points": ["fifa_rank", "fifa_points"],
    }[rating_prior_source]
    missing_cols = [col for col in required if col not in features.columns]
    if missing_cols:
        return f"rating_prior_source={rating_prior_source} missing required columns: {missing_cols}"
    missing_values = [col for col in required if pd.to_numeric(features[col], errors="coerce").isna().any()]
    if missing_values:
        return f"rating_prior_source={rating_prior_source} missing values for columns: {missing_values}"
    return None


def predict_fixture_rows(model: Any, fixtures: pd.DataFrame, variant: str) -> pd.DataFrame:
    """Predict historical fixture lambdas/probabilities."""
    if hasattr(model, "predict_fixture_rows"):
        out = model.predict_fixture_rows(fixtures).copy()
    else:
        raise ValueError(f"Model {variant} does not support fixture prediction")
    out["model_variant"] = variant
    return out


def simulate_historical_replay(
    predictions: pd.DataFrame,
    *,
    n_sims: int,
    seed: int,
    model: Any | None = None,
    feature_source: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simulate a supplied historical fixture set.

    For 32-team World Cups with eight four-team groups, group standings are
    simulated first and the historical top-two bracket is built from simulated
    seeds. Other fixture shapes fall back to the supplied fixture list.
    """
    if _can_simulate_32_team_world_cup(predictions) and model is not None:
        return _simulate_world_cup_32(predictions, model=model, features=feature_source, n_sims=n_sims, seed=seed)
    return _simulate_fixed_fixture_replay(predictions, n_sims=n_sims, seed=seed)


def _simulate_fixed_fixture_replay(
    predictions: pd.DataFrame,
    *,
    n_sims: int,
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fallback replay using the supplied knockout fixture list."""
    rng = np.random.default_rng(seed)
    teams = sorted(set(predictions["team_a"].astype(str)).union(set(predictions["team_b"].astype(str))))
    counts = {team: {col: 0 for col in STAGE_COLUMNS if col != "team"} for team in teams}
    group_rows = predictions[predictions["stage"].astype(str).str.lower().isin(["group", "group_stage"])].copy()
    knockout = predictions[~predictions.index.isin(group_rows.index)].copy()
    knockout["stage_key"] = knockout["stage"].astype(str).str.lower().str.replace(" ", "_").str.replace("-", "_")
    knockout = knockout.sort_values(["date", "match_no"], na_position="last") if "match_no" in knockout.columns else knockout.sort_values("date", na_position="last")

    for _ in range(n_sims):
        if not group_rows.empty and "group" in group_rows.columns:
            ranked = simulate_group_stage(group_rows, rng=rng)
            qualified = set()
            for ranking in ranked.values():
                top_n = 2 if len(ranking) >= 4 else max(1, min(2, len(ranking)))
                qualified.update(ranking.head(top_n)["team"].astype(str))
            for team in qualified:
                counts[team]["qualify_rate"] += 1
        for row in knockout.to_dict(orient="records"):
            stage = str(row["stage_key"])
            team_a = str(row["team_a"])
            team_b = str(row["team_b"])
            if stage == "round_of_16":
                counts[team_a]["reach_round_of_16_rate"] += 1
                counts[team_b]["reach_round_of_16_rate"] += 1
            elif stage == "quarter_final":
                counts[team_a]["reach_quarter_final_rate"] += 1
                counts[team_b]["reach_quarter_final_rate"] += 1
            elif stage == "semi_final":
                counts[team_a]["reach_semi_final_rate"] += 1
                counts[team_b]["reach_semi_final_rate"] += 1
            elif stage == "final":
                counts[team_a]["reach_final_rate"] += 1
                counts[team_b]["reach_final_rate"] += 1
                winner = _sample_knockout_winner(row, rng)
                counts[winner]["champion_rate"] += 1

    rows = []
    for team in teams:
        record = {"team": team}
        for col in STAGE_COLUMNS:
            if col == "team":
                continue
            record[col] = counts[team][col] / n_sims
        rows.append(record)
    stage_rates = pd.DataFrame(rows).sort_values(["champion_rate", "reach_final_rate"], ascending=False, ignore_index=True)
    champion_rates = stage_rates[["team", "champion_rate"]].sort_values("champion_rate", ascending=False, ignore_index=True)
    return stage_rates, champion_rates


def _can_simulate_32_team_world_cup(predictions: pd.DataFrame) -> bool:
    teams = set(predictions["team_a"].astype(str)).union(set(predictions["team_b"].astype(str)))
    groups = predictions.loc[predictions["stage"].astype(str).str.lower().isin(["group", "group_stage"]), "group"].dropna().astype(str)
    return len(teams) == 32 and groups.nunique() == 8 and set(groups.unique()) >= set("ABCDEFGH")


def _simulate_world_cup_32(
    predictions: pd.DataFrame,
    *,
    model: Any,
    features: pd.DataFrame | None,
    n_sims: int,
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    teams = sorted(set(predictions["team_a"].astype(str)).union(set(predictions["team_b"].astype(str))))
    team_to_idx = {team: idx for idx, team in enumerate(teams)}
    n_teams = len(teams)
    count_arrays = {col: np.zeros(n_teams, dtype=np.int64) for col in STAGE_COLUMNS if col != "team"}
    group_rows = predictions[predictions["stage"].astype(str).str.lower().isin(["group", "group_stage"])].copy()
    feature_lookup = _feature_lookup(features)
    rate_a, rate_b = _ordered_pair_rate_matrices(teams, model=model, features=feature_lookup)

    seeds: dict[str, np.ndarray] = {}
    for group, rows in group_rows.groupby("group"):
        group_teams = sorted(set(rows["team_a"].astype(str)).union(rows["team_b"].astype(str)))
        local_idx = {team: idx for idx, team in enumerate(group_teams)}
        points = np.zeros((n_sims, len(group_teams)), dtype=np.int16)
        goals_for = np.zeros((n_sims, len(group_teams)), dtype=np.int16)
        goals_against = np.zeros((n_sims, len(group_teams)), dtype=np.int16)
        for row in rows.itertuples(index=False):
            a = local_idx[str(row.team_a)]
            b = local_idx[str(row.team_b)]
            goals_a = rng.poisson(float(row.lambda_a), size=n_sims).astype(np.int16)
            goals_b = rng.poisson(float(row.lambda_b), size=n_sims).astype(np.int16)
            goals_for[:, a] += goals_a
            goals_against[:, a] += goals_b
            goals_for[:, b] += goals_b
            goals_against[:, b] += goals_a
            a_win = goals_a > goals_b
            b_win = goals_b > goals_a
            draw = ~(a_win | b_win)
            points[:, a] += a_win.astype(np.int16) * 3 + draw.astype(np.int16)
            points[:, b] += b_win.astype(np.int16) * 3 + draw.astype(np.int16)
        gd = goals_for - goals_against
        name_order = np.tile(np.arange(len(group_teams)), (n_sims, 1))
        order = np.lexsort((name_order, -goals_for, -gd, -points), axis=1)
        top1 = np.asarray([team_to_idx[group_teams[idx]] for idx in order[:, 0]], dtype=np.int16)
        top2 = np.asarray([team_to_idx[group_teams[idx]] for idx in order[:, 1]], dtype=np.int16)
        seeds[f"{group}1"] = top1
        seeds[f"{group}2"] = top2
        _add_counts(count_arrays["qualify_rate"], top1, n_teams)
        _add_counts(count_arrays["qualify_rate"], top2, n_teams)
        _add_counts(count_arrays["reach_round_of_16_rate"], top1, n_teams)
        _add_counts(count_arrays["reach_round_of_16_rate"], top2, n_teams)

    r16_slots = [
        ("A1", "B2"),
        ("C1", "D2"),
        ("B1", "A2"),
        ("D1", "C2"),
        ("E1", "F2"),
        ("G1", "H2"),
        ("F1", "E2"),
        ("H1", "G2"),
    ]
    r16_winners = [
        _simulate_knockout_arrays(seeds[left], seeds[right], rate_a=rate_a, rate_b=rate_b, rng=rng)
        for left, right in r16_slots
    ]
    qf_pairs = [(0, 1), (4, 5), (2, 3), (6, 7)]
    qf_winners: list[np.ndarray] = []
    for left_idx, right_idx in qf_pairs:
        left = r16_winners[left_idx]
        right = r16_winners[right_idx]
        _add_counts(count_arrays["reach_quarter_final_rate"], left, n_teams)
        _add_counts(count_arrays["reach_quarter_final_rate"], right, n_teams)
        qf_winners.append(_simulate_knockout_arrays(left, right, rate_a=rate_a, rate_b=rate_b, rng=rng))

    semi_pairs = [(0, 1), (2, 3)]
    semi_winners: list[np.ndarray] = []
    for left_idx, right_idx in semi_pairs:
        left = qf_winners[left_idx]
        right = qf_winners[right_idx]
        _add_counts(count_arrays["reach_semi_final_rate"], left, n_teams)
        _add_counts(count_arrays["reach_semi_final_rate"], right, n_teams)
        semi_winners.append(_simulate_knockout_arrays(left, right, rate_a=rate_a, rate_b=rate_b, rng=rng))

    finalist_a, finalist_b = semi_winners
    _add_counts(count_arrays["reach_final_rate"], finalist_a, n_teams)
    _add_counts(count_arrays["reach_final_rate"], finalist_b, n_teams)
    champion = _simulate_knockout_arrays(finalist_a, finalist_b, rate_a=rate_a, rate_b=rate_b, rng=rng)
    _add_counts(count_arrays["champion_rate"], champion, n_teams)

    rows = []
    for idx, team in enumerate(teams):
        record = {"team": team}
        for col in STAGE_COLUMNS:
            if col == "team":
                continue
            record[col] = count_arrays[col][idx] / n_sims
        rows.append(record)
    stage_rates = pd.DataFrame(rows).sort_values(["champion_rate", "reach_final_rate"], ascending=False, ignore_index=True)
    champion_rates = stage_rates[["team", "champion_rate"]].sort_values("champion_rate", ascending=False, ignore_index=True)
    return stage_rates, champion_rates


def _add_counts(target: np.ndarray, values: np.ndarray, n_teams: int) -> None:
    target += np.bincount(values.astype(np.int64), minlength=n_teams)


def _ordered_pair_rate_matrices(
    teams: list[str],
    *,
    model: Any,
    features: dict[str, dict[str, Any]],
) -> tuple[np.ndarray, np.ndarray]:
    n = len(teams)
    rate_a = np.full((n, n), 1.0, dtype=float)
    rate_b = np.full((n, n), 1.0, dtype=float)
    for i, team_a in enumerate(teams):
        for j, team_b in enumerate(teams):
            if i == j:
                continue
            context = _generated_context(team_a, team_b, features)
            try:
                lambdas = model.predict_score_rates(team_a, team_b, neutral_site=True, context=context)
            except TypeError as exc:
                if "context" not in str(exc):
                    raise
                lambdas = model.predict_score_rates(team_a, team_b, neutral_site=True)
            rate_a[i, j] = max(float(lambdas[0]), 1e-6)
            rate_b[i, j] = max(float(lambdas[1]), 1e-6)
    return rate_a, rate_b


def _simulate_knockout_arrays(
    team_a: np.ndarray,
    team_b: np.ndarray,
    *,
    rate_a: np.ndarray,
    rate_b: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    lambda_a = rate_a[team_a, team_b]
    lambda_b = rate_b[team_a, team_b]
    goals_a = rng.poisson(lambda_a)
    goals_b = rng.poisson(lambda_b)
    a_win = goals_a > goals_b
    b_win = goals_b > goals_a
    ties = ~(a_win | b_win)
    winners = np.where(a_win, team_a, team_b)
    if ties.any():
        p_a = lambda_a[ties] / np.maximum(lambda_a[ties] + lambda_b[ties], 1e-9)
        tie_roll = rng.random(ties.sum())
        tie_winners = np.where(tie_roll < p_a, team_a[ties], team_b[ties])
        winners[ties] = tie_winners
    return winners.astype(np.int16)


def _feature_lookup(features: pd.DataFrame | None) -> dict[str, dict[str, Any]]:
    if features is None or features.empty or "team" not in features.columns:
        return {}
    return {str(row["team"]): row for row in features.to_dict(orient="records")}


def _simulate_generated_knockout(
    team_a: str,
    team_b: str,
    *,
    model: Any,
    features: dict[str, dict[str, Any]],
    rng: np.random.Generator,
) -> str:
    context = _generated_context(team_a, team_b, features)
    try:
        lambda_a, lambda_b = model.predict_score_rates(team_a, team_b, neutral_site=True, context=context)
    except TypeError as exc:
        if "context" not in str(exc):
            raise
        lambda_a, lambda_b = model.predict_score_rates(team_a, team_b, neutral_site=True)
    return _sample_knockout_winner({"team_a": team_a, "team_b": team_b, "lambda_a": lambda_a, "lambda_b": lambda_b}, rng)


def _generated_context(team_a: str, team_b: str, features: dict[str, dict[str, Any]]) -> dict[str, Any]:
    context: dict[str, Any] = {"team_a": team_a, "team_b": team_b, "neutral_site": True}
    for side, team in (("team_a", team_a), ("team_b", team_b)):
        for key, value in features.get(team, {}).items():
            if key == "team":
                continue
            context[f"{side}_{_feature_name(key)}"] = value
    return context


def _sample_knockout_winner(row: dict[str, Any], rng: np.random.Generator) -> str:
    team_a = str(row["team_a"])
    team_b = str(row["team_b"])
    lambda_a = float(row["lambda_a"])
    lambda_b = float(row["lambda_b"])
    goals_a = int(rng.poisson(lambda_a))
    goals_b = int(rng.poisson(lambda_b))
    if goals_a > goals_b:
        return team_a
    if goals_b > goals_a:
        return team_b
    total = max(lambda_a + lambda_b, 1e-9)
    return str(rng.choice([team_a, team_b], p=[lambda_a / total, lambda_b / total]))


def skipped_metrics(
    year: int,
    variant: str,
    reason: str,
    n_sims: int,
    *,
    rating_prior_source: str = "internal_rating",
) -> dict[str, Any]:
    """Return a skipped replay metrics row."""
    return {
        "year": year,
        "model_variant": variant,
        "rating_prior_source": rating_prior_source,
        "status": "skipped",
        "skip_reason": reason,
        "n_sims": n_sims,
    }


def write_replay_summary(metrics: pd.DataFrame, report_path: Path, output_dir: Path, report_dir: Path) -> None:
    """Write markdown summary for historical replays."""
    lines = [
        "# Historical World Cup Replay Summary",
        "",
        "Diagnostic only. No team-specific tuning, raw-data changes, betting data, or 2026 bracket changes were performed.",
        "",
        f"- output dir: `{output_dir}`",
        f"- report dir: `{report_dir}`",
        f"- metric rows: `{len(metrics)}`",
        "",
    ]
    if not metrics.empty:
        status_cols = ["year", "model_variant", "rating_prior_source", "status", "skip_reason"]
        lines.extend(["## Status", "", _markdown_table(metrics[[c for c in status_cols if c in metrics.columns]].drop_duplicates(), max_rows=100), ""])
        complete = metrics[metrics["status"].eq("ok")]
        if not complete.empty:
            cols = [
                "year",
                "model_variant",
                "rating_prior_source",
                "match_log_loss",
                "match_brier_score",
                "actual_champion_probability",
                "actual_runner_up_reach_final_probability",
                "actual_semi_finalists_reach_semi_probability",
                "average_probability_assigned_to_actual_stage",
            ]
            lines.extend(["## Replay Metrics", "", _markdown_table(complete[[c for c in cols if c in complete.columns]], max_rows=80), ""])
            outcome_rows = []
            for row in complete.to_dict("records"):
                outcome = ACTUAL_OUTCOMES.get(int(row["year"]), {})
                outcome_rows.append(
                    {
                        "year": row["year"],
                        "model_variant": row["model_variant"],
                        "rating_prior_source": row.get("rating_prior_source", "internal_rating"),
                        **outcome,
                        "actual_champion_probability": row.get("actual_champion_probability"),
                        "actual_runner_up_reach_final_probability": row.get("actual_runner_up_reach_final_probability"),
                        "actual_semi_finalists_reach_semi_probability": row.get("actual_semi_finalists_reach_semi_probability"),
                    }
                )
            lines.extend(["## Actual Outcome Probability Rows", "", _markdown_table(pd.DataFrame(outcome_rows), max_rows=80), ""])
            lines.extend(
                [
                    "## Rating Prior Notes",
                    "",
                    "- `internal_rating` uses the local pre-tournament rating prior when available.",
                    "- `none` removes the rating-prior columns and is a sensitivity check, not a recommended default by itself.",
                    "- FIFA rank/points variants skip when the local pre-tournament FIFA ranking files are missing or incomplete; no ranks or points are invented.",
                    "- Spain 2014, Belgium 2018/2022, Morocco 2022, and the title-winning sides can be inspected in the generated stage-rate CSVs by `year`, `model_variant`, and `rating_prior_source`.",
                    "",
                ]
            )
            warnings = complete.get("model_warning", pd.Series(dtype=str)).dropna().astype(str)
            warnings = sorted({warning for warning in warnings if warning.strip()})
            if warnings:
                lines.extend(["## Model Warnings", "", *[f"- {warning}" for warning in warnings], ""])
        else:
            lines.extend(
                [
                    "## Replay Metrics",
                    "",
                    "No historical tournaments were replayed because required local historical inputs or pre-tournament training rows are missing.",
                    "",
                ]
            )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def write_squad_quality_replay_report(features_by_year: dict[int, pd.DataFrame], report_dir: Path) -> None:
    """Write replay-time squad-quality coverage diagnostics."""
    lines = [
        "# Squad Quality Coverage",
        "",
        "Diagnostic only. Missing values are not imputed and no team-name corrections are applied.",
        "",
    ]
    if not features_by_year:
        lines.extend(["No replay years with pre-tournament features were loaded.", ""])
    else:
        rows = []
        missing_rows = []
        scored_frames = []
        for year, frame in sorted(features_by_year.items()):
            data = frame.copy()
            data.insert(0, "year", year)
            for col in SQUAD_SIGNAL_COLUMNS:
                if col not in data.columns:
                    data[col] = pd.NA
            data["has_squad_value"] = pd.to_numeric(data["squad_value"], errors="coerce").notna()
            data["has_top5_league_players"] = pd.to_numeric(data["top5_league_players"], errors="coerce").notna()
            data["has_cl_players"] = pd.to_numeric(data["champions_league_players"], errors="coerce").notna()
            data["has_age_profile"] = pd.to_numeric(data["average_age"], errors="coerce").notna()
            data["squad_quality_coverage_score"] = data[
                ["has_squad_value", "has_top5_league_players", "has_cl_players", "has_age_profile"]
            ].mean(axis=1)
            rows.append(
                {
                    "year": year,
                    "teams": len(data),
                    "has_squad_value_rate": data["has_squad_value"].mean(),
                    "has_top5_league_players_rate": data["has_top5_league_players"].mean(),
                    "has_cl_players_rate": data["has_cl_players"].mean(),
                    "has_age_profile_rate": data["has_age_profile"].mean(),
                    "avg_coverage_score": data["squad_quality_coverage_score"].mean(),
                }
            )
            missing_rows.append(
                data.loc[data["squad_quality_coverage_score"].lt(1.0), ["year", "team", "squad_quality_coverage_score"]]
            )
            score_cols = []
            for col in SQUAD_SIGNAL_COLUMNS:
                numeric = pd.to_numeric(data[col], errors="coerce")
                if numeric.notna().any():
                    std = numeric.std()
                    data[f"{col}_z"] = 0.0 if not std else (numeric - numeric.mean()) / std
                    score_cols.append(f"{col}_z")
            data["squad_quality_score"] = data[score_cols].mean(axis=1, skipna=True) if score_cols else pd.NA
            scored_frames.append(data[["year", "team", "squad_quality_score", "squad_quality_coverage_score"]])
        coverage = pd.DataFrame(rows)
        missing = pd.concat(missing_rows, ignore_index=True) if missing_rows else pd.DataFrame()
        scored = pd.concat(scored_frames, ignore_index=True) if scored_frames else pd.DataFrame()
        lines.extend(["## Coverage By Year", "", _markdown_table(coverage), ""])
        lines.extend(["## Teams With Missing Squad-Quality Data", "", _markdown_table(missing, max_rows=100), ""])
        lines.extend(
            [
                "## Biggest Squad-Quality Scores",
                "",
                _markdown_table(scored.dropna(subset=["squad_quality_score"]).sort_values("squad_quality_score", ascending=False), max_rows=20),
                "",
                "## Lowest Squad-Quality Scores",
                "",
                _markdown_table(scored.dropna(subset=["squad_quality_score"]).sort_values("squad_quality_score"), max_rows=20),
                "",
            ]
        )
        if coverage["avg_coverage_score"].fillna(0).lt(1.0).any():
            lines.append("Warning: one or more replay years lack complete squad-quality data, so replay models have limited squad-depth signal.")
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "squad_quality_coverage.md").write_text("\n".join(lines), encoding="utf-8")


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    shown = frame.head(max_rows).copy()
    return shown.to_markdown(index=False)


def run_replays(args: argparse.Namespace) -> pd.DataFrame:
    """Run all requested historical replays and write artifacts."""
    years = [int(year) for year in parse_list(args.years)]
    models = parse_list(args.models)
    rating_sources = parse_list(getattr(args, "rating_prior_sources", "internal_rating"))
    unknown = sorted(set(models) - MODEL_VARIANTS)
    if unknown:
        raise ValueError(f"Unsupported models requested: {unknown}")
    unknown_sources = sorted(set(rating_sources) - RATING_PRIOR_SOURCES)
    if unknown_sources:
        raise ValueError(f"Unsupported rating-prior sources requested: {unknown_sources}")
    historical_root = Path(args.historical_root)
    output_dir = Path(args.output_dir)
    report_dir = Path(args.report_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    metric_rows: list[dict[str, Any]] = []
    features_by_year: dict[int, pd.DataFrame] = {}
    for year in years:
        loaded, status = load_world_cup_inputs(historical_root, year)
        if loaded is None:
            metric_rows.extend(
                skipped_metrics(year, model, status, args.n_sims, rating_prior_source=source)
                for source in rating_sources
                for model in models
            )
            continue
        features_by_year[year] = loaded["features"].copy()

        start = tournament_start_date(loaded["fixtures"])
        training = load_training_matches(Path(args.match_features), start)
        if training.empty:
            reason = f"no pre-tournament training rows before {start.date()} in {args.match_features}"
            metric_rows.extend(
                skipped_metrics(year, model, reason, args.n_sims, rating_prior_source=source)
                for source in rating_sources
                for model in models
            )
            continue

        for rating_source in rating_sources:
            missing_source = missing_rating_source_reason(loaded["features"], rating_source)
            if missing_source is not None:
                if getattr(args, "strict_rating_source", False):
                    raise ValueError(missing_source)
                metric_rows.extend(
                    skipped_metrics(year, model, missing_source, args.n_sims, rating_prior_source=rating_source)
                    for model in models
                )
                continue
            source_features = features_for_rating_source(loaded["features"], rating_prior_source=rating_source)
            fixtures = prepare_rating_prior_features(loaded["fixtures"], source_features, rating_prior_source=rating_source)
            training_for_source = apply_rating_prior_to_training(training, rating_prior_source=rating_source)
            for model_variant in models:
                try:
                    model = build_model(model_variant, training_for_source, year, output_dir, rating_prior_source=rating_source)
                    predictions = predict_fixture_rows(model, fixtures, model_variant)
                    predictions["rating_prior_source"] = rating_source
                    stage_rates, champion_rates = simulate_historical_replay(
                        predictions,
                        n_sims=args.n_sims,
                        seed=args.seed,
                        model=model,
                        feature_source=source_features,
                    )
                    stage_rates.insert(0, "model_variant", model_variant)
                    stage_rates.insert(1, "rating_prior_source", rating_source)
                    stage_rates.insert(0, "year", year)
                    champion_rates.insert(0, "model_variant", model_variant)
                    champion_rates.insert(1, "rating_prior_source", rating_source)
                    champion_rates.insert(0, "year", year)
                    predictions.insert(0, "year", year)
                    source_suffix = rating_source
                    write_csv_artifact(
                        stage_rates,
                        output_dir / f"{year}_{model_variant}_{source_suffix}_stage_rates.csv",
                        artifact_type="historical_replay_stage_rates",
                        source_paths=[historical_root / str(year) / name for name in REQUIRED_FILES],
                        params={"year": year, "model_variant": model_variant, "rating_prior_source": rating_source, "n_sims": args.n_sims, "seed": args.seed},
                    )
                    write_csv_artifact(
                        champion_rates,
                        output_dir / f"{year}_{model_variant}_{source_suffix}_champion_rates.csv",
                        artifact_type="historical_replay_champion_rates",
                        source_paths=[historical_root / str(year) / name for name in REQUIRED_FILES],
                        params={"year": year, "model_variant": model_variant, "rating_prior_source": rating_source, "n_sims": args.n_sims, "seed": args.seed},
                    )
                    write_csv_artifact(
                        predictions,
                        output_dir / f"{year}_{model_variant}_{source_suffix}_fixture_predictions.csv",
                        artifact_type="historical_replay_fixture_predictions",
                        source_paths=[historical_root / str(year) / name for name in REQUIRED_FILES],
                        params={"year": year, "model_variant": model_variant, "rating_prior_source": rating_source},
                    )
                    metrics = {
                        "year": year,
                        "model_variant": model_variant,
                        "rating_prior_source": rating_source,
                        "status": "ok",
                        "skip_reason": "",
                        "model_warning": model_warning(model_variant, year, output_dir),
                        "n_sims": args.n_sims,
                        "training_rows": len(training),
                        **match_replay_metrics(predictions, loaded["actual"]),
                        **tournament_replay_metrics(stage_rates, champion_rates, loaded["actual"]),
                    }
                    metric_rows.append(metrics)
                except Exception as exc:
                    metric_rows.append(skipped_metrics(year, model_variant, str(exc), args.n_sims, rating_prior_source=rating_source))

    metrics = pd.DataFrame(metric_rows)
    write_csv_artifact(
        metrics,
        output_dir / "replay_metrics.csv",
        artifact_type="historical_replay_metrics",
        params={"years": years, "models": models, "rating_prior_sources": rating_sources, "n_sims": args.n_sims, "seed": args.seed},
    )
    write_replay_summary(metrics, report_dir / "replay_summary.md", output_dir, report_dir)
    write_squad_quality_replay_report(features_by_year, report_dir)
    return metrics


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        metrics = run_replays(args)
        print(f"wrote historical replay metrics: {Path(args.output_dir) / 'replay_metrics.csv'}")
        print(f"metric rows: {len(metrics)}")

    run_script("wc26.replay_historical_world_cups", _run)


if __name__ == "__main__":
    main()
