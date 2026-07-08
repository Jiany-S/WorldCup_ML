"""Build neutral-site pairwise probability diagnostics for top teams."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel
from wc26.data.training_universe import TrainingUniverseConfig, apply_training_universe
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import load_csv_frame, run_script

TEAM_FEATURE_ALIASES: dict[str, tuple[str, ...]] = {
    "rating": ("team_{side}_rating", "rating_{side}", "{side}_rating"),
    "elo_rating": ("team_{side}_elo_rating", "elo_rating_{side}", "{side}_elo_rating"),
    "fifa_rank": ("team_{side}_fifa_rank", "fifa_rank_{side}", "{side}_fifa_rank"),
    "fifa_points": ("team_{side}_fifa_points", "fifa_points_{side}", "{side}_fifa_points"),
    "rolling_goals_for": ("rolling_goals_for_{side}", "team_{side}_rolling_goals_for"),
    "rolling_goals_against": ("rolling_goals_against_{side}", "team_{side}_rolling_goals_against"),
    "rolling_goal_diff": ("rolling_goal_diff_{side}", "team_{side}_rolling_goal_diff"),
    "xg_for": ("team_{side}_xg_for", "xg_for_{side}", "recent_xg_for_{side}"),
    "xg_against": ("team_{side}_xg_against", "xg_against_{side}", "recent_xg_against_{side}"),
    "shots_for": ("team_{side}_shots_for", "shots_for_{side}"),
    "tempo": ("team_{side}_tempo", "tempo_{side}"),
    "event_coverage": ("team_{side}_event_coverage", "event_coverage_{side}"),
    "data_coverage_score": ("team_{side}_data_coverage_score", "data_coverage_score_{side}"),
    "squad_quality": ("team_{side}_squad_quality", "squad_quality_{side}", "team_{side}_squad_quality_score"),
}


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_regularized_poisson_fast.yaml"))
    parser.add_argument("--match-features")
    parser.add_argument("--fixture-input")
    parser.add_argument("--model-variant", default="regularized_poisson_v1")
    parser.add_argument("--top-n", type=int, default=16)
    parser.add_argument("--watched-teams", default="Norway,Canada,Austria,Bosnia and Herzegovina,Czech Republic,Morocco,Iran,Algeria,Spain,Argentina,France,England,Brazil")
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "pairwise_top_team_matrix.csv"))
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "pairwise_top_team_matrix.md"))
    return parser


def build_pairwise_matrix(args: argparse.Namespace) -> pd.DataFrame:
    """Fit the requested model and return ordered pairwise neutral-site predictions."""
    cfg = _load_config(args.config)
    matches_path = Path(args.match_features or ROOT / str(cfg.get("inputs", {}).get("match_features", "data/processed/match_features.csv")))
    fixture_path = Path(args.fixture_input or ROOT / str(cfg.get("inputs", {}).get("fixture_prediction_input", "data/processed/fixture_prediction_input.csv")))
    matches = load_csv_frame(matches_path, parse_dates=["date"])
    matches = _apply_configured_training_universe(matches, cfg)
    fixtures = load_csv_frame(fixture_path) if fixture_path.exists() else pd.DataFrame()
    model = _fit_model(args.model_variant, matches, cfg)
    watched = [team.strip() for team in str(args.watched_teams).split(",") if team.strip()]
    team_features = _latest_team_features(matches, fixtures)
    teams = _top_teams(team_features, model, top_n=args.top_n, include_teams=watched)
    rows: list[dict[str, Any]] = []
    for team_a in teams:
        for team_b in teams:
            if team_a == team_b:
                continue
            context = _context_for_pair(team_a, team_b, team_features)
            lambda_a, lambda_b = model.predict_score_rates(team_a, team_b, neutral_site=True, context=context)
            probs = model.predict_match_outcome_probs(team_a, team_b, neutral_site=True, context=context)
            rows.append(
                {
                    "team_a": team_a,
                    "team_b": team_b,
                    "lambda_a": lambda_a,
                    "lambda_b": lambda_b,
                    "p_team_a_win": probs["team_a_win"],
                    "p_draw": probs["draw"],
                    "p_team_b_win": probs["team_b_win"],
                    "model_variant": args.model_variant,
                }
            )
    return pd.DataFrame(rows)


def write_report(matrix: pd.DataFrame, path: str | Path) -> None:
    """Write a compact markdown report for watched elite-team diagnostics."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    watched = ["Norway", "Canada", "Austria", "Bosnia and Herzegovina", "Czech Republic", "Morocco", "Iran", "Algeria", "Spain", "Argentina", "France", "England", "Brazil"]
    subset = matrix[matrix["team_a"].isin(watched) & matrix["team_b"].isin(watched)].copy()
    lines = [
        "# Pairwise Top-Team Matrix",
        "",
        "Neutral-site diagnostic only. No bookmaker, betting-market, implied-odds, or odds-derived data is used.",
        "",
        "## Watched Team Matchups",
        "",
        _markdown_table(subset.sort_values(["team_a", "team_b"]), max_rows=80),
        "",
        "## Strongest Pairwise Favorites",
        "",
        _markdown_table(matrix.sort_values("p_team_a_win", ascending=False).head(25)),
        "",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def _load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    return yaml.safe_load(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}


def _fit_model(model_variant: str, matches: pd.DataFrame, cfg: dict[str, Any]) -> Any:
    matches = _apply_configured_training_universe(matches, cfg)
    models = cfg.get("models", {})
    if model_variant == "baseline_v2":
        params = {name: float(models.get("feature_baseline", {}).get(name)) for name in ("form_weight", "defense_weight", "rating_weight", "rank_weight", "max_log_adjustment") if name in models.get("feature_baseline", {})}
        return FeatureAwareBaselineModel(**params).fit(matches)
    params_cfg = models.get("regularized_poisson_strength", {})
    params = {
        name: float(params_cfg[name])
        for name in ("team_regularization", "covariate_regularization", "home_regularization", "learning_rate", "tolerance", "min_rate", "max_rate")
        if name in params_cfg
    }
    for name in ("max_iter", "max_goals"):
        if name in params_cfg:
            params[name] = int(params_cfg[name])
    if "covariate_allowlist" in params_cfg:
        params["covariate_allowlist"] = list(params_cfg["covariate_allowlist"])
    return RegularizedPoissonStrengthModel(**params).fit(matches)


def _apply_configured_training_universe(matches: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    universe_cfg = TrainingUniverseConfig.from_mapping(cfg.get("training_universe", {}))
    if not universe_cfg.enabled or "sample_weight" in matches.columns:
        return matches
    filtered, _, _ = apply_training_universe(matches, universe_cfg)
    return filtered


def _top_teams(team_features: pd.DataFrame, model: Any, *, top_n: int, include_teams: list[str] | None = None) -> list[str]:
    scores: dict[str, float] = {}
    if not team_features.empty:
        for row in team_features.to_dict("records"):
            score = _first_numeric(row, ("rating", "elo_rating", "fifa_points", "squad_quality"))
            if score is not None:
                scores[str(row["team"])] = float(score)
    if len(scores) < top_n and hasattr(model, "attack_"):
        for team, attack in getattr(model, "attack_", {}).items():
            scores.setdefault(str(team), float(attack) - float(getattr(model, "defense_", {}).get(team, 0.0)))
    ranked = [team for team, _ in sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:top_n]]
    seen = set(ranked)
    for team in include_teams or []:
        if team in scores and team not in seen:
            ranked.append(team)
            seen.add(team)
    return ranked


def _latest_team_features(matches: pd.DataFrame, fixtures: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for priority, frame in enumerate((fixtures, matches)):
        if frame.empty:
            continue
        frame = frame.copy()
        date_values = pd.to_datetime(frame["date"], errors="coerce") if "date" in frame.columns else pd.Series(pd.NaT, index=frame.index)
        for idx, values in enumerate(frame.to_dict("records")):
            for side in ("a", "b"):
                team = values.get(f"team_{side}")
                if pd.isna(team) or str(team) == "":
                    continue
                record: dict[str, Any] = {"team": str(team), "_priority": priority, "_date": date_values.iloc[idx]}
                for feature, aliases in TEAM_FEATURE_ALIASES.items():
                    value = _value_from_aliases(values, aliases, side)
                    if value is not None:
                        record[feature] = value
                rows.append(record)
    if not rows:
        return pd.DataFrame(columns=["team"])
    long = pd.DataFrame(rows).sort_values(["team", "_priority", "_date"], ascending=[True, True, False], na_position="last")
    output_rows: list[dict[str, Any]] = []
    for team, frame in long.groupby("team", sort=True):
        out: dict[str, Any] = {"team": team}
        for feature in TEAM_FEATURE_ALIASES:
            values = pd.to_numeric(frame.get(feature), errors="coerce") if feature in frame.columns else pd.Series(dtype=float)
            valid = values.dropna()
            if not valid.empty:
                out[feature] = float(valid.iloc[0])
        output_rows.append(out)
    return pd.DataFrame(output_rows)


def _context_for_pair(team_a: str, team_b: str, team_features: pd.DataFrame) -> dict[str, Any]:
    feature_map = team_features.set_index("team").to_dict("index") if not team_features.empty else {}
    a = feature_map.get(team_a, {})
    b = feature_map.get(team_b, {})
    context: dict[str, Any] = {"team_a": team_a, "team_b": team_b, "neutral_site": True}
    _add_pair_feature(context, a, b, "rating", "team_a_rating", "team_b_rating", "rating_diff")
    _add_pair_feature(context, a, b, "elo_rating", "team_a_elo_rating", "team_b_elo_rating", "elo_rating_diff")
    _add_pair_feature(context, a, b, "fifa_rank", "team_a_fifa_rank", "team_b_fifa_rank", "fifa_rank_diff")
    _add_pair_feature(context, a, b, "fifa_points", "team_a_fifa_points", "team_b_fifa_points", "fifa_points_diff")
    _add_pair_feature(context, a, b, "rolling_goals_for", "rolling_goals_for_a", "rolling_goals_for_b", "rolling_goals_for_diff")
    _add_pair_feature(context, a, b, "rolling_goals_against", "rolling_goals_against_a", "rolling_goals_against_b", "rolling_goals_against_diff")
    _add_pair_feature(context, a, b, "rolling_goal_diff", "rolling_goal_diff_a", "rolling_goal_diff_b", "rolling_goal_diff")
    _add_pair_feature(context, a, b, "xg_for", "team_a_xg_for", "team_b_xg_for", "xg_for_diff")
    _add_pair_feature(context, a, b, "xg_against", "team_a_xg_against", "team_b_xg_against", "xg_against_diff")
    if "xg_for" in a and "xg_for" in b:
        context["xg_diff_a_minus_b"] = float(a.get("xg_for", 0.0)) - float(b.get("xg_for", 0.0))
    _add_pair_feature(context, a, b, "shots_for", "team_a_shots_for", "team_b_shots_for", "shot_volume_diff")
    _add_pair_feature(context, a, b, "tempo", "team_a_tempo", "team_b_tempo", "tempo_diff")
    _add_pair_feature(context, a, b, "event_coverage", "team_a_event_coverage", "team_b_event_coverage", "event_coverage_diff")
    _add_pair_feature(context, a, b, "data_coverage_score", "team_a_data_coverage_score", "team_b_data_coverage_score", "data_coverage_diff")
    _add_pair_feature(context, a, b, "squad_quality", "team_a_squad_quality", "team_b_squad_quality", "squad_quality_diff")
    return context


def _add_pair_feature(context: dict[str, Any], a: dict[str, Any], b: dict[str, Any], feature: str, left: str, right: str, diff: str) -> None:
    value_a = _as_float(a.get(feature))
    value_b = _as_float(b.get(feature))
    if value_a is None or value_b is None:
        return
    context[left] = value_a
    context[right] = value_b
    context[diff] = value_a - value_b


def _value_from_aliases(values: dict[str, Any], aliases: tuple[str, ...], side: str) -> float | None:
    for template in aliases:
        value = _as_float(values.get(template.format(side=side)))
        if value is not None:
            return value
    return None


def _first_numeric(row: dict[str, Any], columns: tuple[str, ...]) -> float | None:
    for column in columns:
        value = _as_float(row.get(column))
        if value is not None:
            return value
    return None


def _as_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if pd.notna(out) else None


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 40) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        matrix = build_pairwise_matrix(args)
        write_csv_artifact(matrix, args.output, artifact_type="pairwise_top_team_matrix", config_path=args.config)
        write_report(matrix, args.report_output)
        print(f"wrote pairwise matrix: {args.output}")
        print(f"wrote pairwise report: {args.report_output}")
        print(f"rows: {len(matrix)}")

    run_script("wc26.build_pairwise_top_team_matrix", _run)


if __name__ == "__main__":
    main()
