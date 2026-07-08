"""Audit regularized Poisson strengths against pairwise and tournament outputs."""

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

from scripts.build_pairwise_top_team_matrix import _fit_model
from scripts.run_final_pipeline import _section
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel
from wc26.reporting.champion_decomposition import pairwise_strength_rank
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


WATCHED_TEAMS = ["Norway", "Canada", "Austria", "Bosnia and Herzegovina", "Czech Republic", "Morocco"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_regularized_poisson.yaml"))
    parser.add_argument("--champion-rates", default=str(ROOT / "data" / "processed" / "regularized_poisson" / "report" / "final_champion_rates.csv"))
    parser.add_argument("--pairwise", default=str(ROOT / "data" / "processed" / "pairwise_top_team_matrix.csv"))
    parser.add_argument("--decomposition", default=str(ROOT / "data" / "processed" / "regularized_poisson" / "report" / "champion_decomposition.csv"))
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "regularized_poisson" / "realism_audit.csv"))
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "regularized_poisson" / "realism_audit.md"))
    return parser


def build_realism_audit(args: argparse.Namespace) -> tuple[pd.DataFrame, pd.DataFrame]:
    cfg = load_yaml_config(args.config)
    matches = load_csv_frame(ROOT / str(_section(cfg, "inputs").get("match_features")), parse_dates=["date"])
    model = _fit_model("regularized_poisson_v1", matches, cfg)
    if not isinstance(model, RegularizedPoissonStrengthModel):
        raise TypeError("realism audit expects regularized_poisson_v1")
    champion = _load_optional(args.champion_rates)
    pairwise = _load_optional(args.pairwise)
    decomposition = _load_optional(args.decomposition)
    strength = pairwise_strength_rank(pairwise)
    teams = sorted(set(model.attack_) | set(model.defense_) | set(champion.get("team", pd.Series(dtype=str)).astype(str)))
    rows: list[dict[str, Any]] = []
    attack_values = np.asarray([model.attack_.get(team, 0.0) for team in teams], dtype=float)
    defense_values = np.asarray([model.defense_.get(team, 0.0) for team in teams], dtype=float)
    combined_values = attack_values + defense_values
    champion_lookup = _value_lookup(champion, "champion_rate")
    champion_rank_lookup = _rank_lookup(champion, "champion_rate", descending=True)
    pair_rank_lookup = _value_lookup(strength, "pairwise_strength_rank")
    pair_score_lookup = _value_lookup(strength, "pairwise_strength_score")
    path_lookup = _value_lookup(decomposition, "path_advantage_score")
    difficulty_lookup = _value_lookup(decomposition, "average_knockout_path_difficulty")
    coverage_lookup = _coverage_lookup(decomposition)
    for team in teams:
        attack = float(model.attack_.get(team, 0.0))
        defense = float(model.defense_.get(team, 0.0))
        combined = attack + defense
        champ = float(champion_lookup.get(team, 0.0))
        pair_rank = pair_rank_lookup.get(team)
        champ_rank = champion_rank_lookup.get(team)
        flags = _flags(team, champ, pair_rank, _z(attack, attack_values), _z(defense, defense_values), coverage_lookup.get(team))
        driver = _driver(champ, pair_rank, path_lookup.get(team), flags)
        rows.append(
            {
                "team": team,
                "champion_rate": champ,
                "champion_rank": champ_rank,
                "pairwise_strength_score": pair_score_lookup.get(team),
                "pairwise_strength_rank": pair_rank,
                "champion_minus_pairwise_rank": (float(champ_rank) - float(pair_rank)) if champ_rank and pair_rank else np.nan,
                "attack_param": attack,
                "defense_param": defense,
                "combined_strength_param": combined,
                "attack_z": _z(attack, attack_values),
                "defense_z": _z(defense, defense_values),
                "combined_z": _z(combined, combined_values),
                "path_advantage_score": path_lookup.get(team),
                "average_knockout_path_difficulty": difficulty_lookup.get(team),
                "feature_coverage_score": coverage_lookup.get(team),
                "flags": ";".join(flags),
                "likely_driver": driver,
            }
        )
    audit = pd.DataFrame(rows).sort_values(["champion_rate", "pairwise_strength_score"], ascending=False, ignore_index=True)
    coefficients = model.coefficient_diagnostics()
    return audit, coefficients


def write_report(audit: pd.DataFrame, coefficients: pd.DataFrame, path: str | Path) -> None:
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    watched = audit[audit["team"].isin(WATCHED_TEAMS)]
    lines = [
        "# Regularized Poisson Realism Audit",
        "",
        "Diagnostic only. No bookmaker, betting-market, implied-odds, or odds-derived data is used.",
        "",
        "## Top Champion vs Pairwise Strength Gaps",
        "",
        _markdown(audit.sort_values("champion_minus_pairwise_rank", ascending=False).head(20)),
        "",
        "## Watched Surprising Teams",
        "",
        _markdown(watched),
        "",
        "## Top Attack Parameters",
        "",
        _markdown(audit.sort_values("attack_param", ascending=False).head(15)[["team", "attack_param", "attack_z", "champion_rate", "pairwise_strength_rank"]]),
        "",
        "## Top Defense Parameters",
        "",
        _markdown(audit.sort_values("defense_param", ascending=False).head(15)[["team", "defense_param", "defense_z", "champion_rate", "pairwise_strength_rank"]]),
        "",
        "## Coefficient Diagnostics",
        "",
        _markdown(coefficients),
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def _load_optional(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    return load_csv_frame(path) if path.exists() else pd.DataFrame()


def _value_lookup(frame: pd.DataFrame, column: str) -> dict[str, float]:
    if frame.empty or "team" not in frame.columns or column not in frame.columns:
        return {}
    return dict(zip(frame["team"].astype(str), pd.to_numeric(frame[column], errors="coerce")))


def _rank_lookup(frame: pd.DataFrame, column: str, *, descending: bool) -> dict[str, int]:
    if frame.empty or "team" not in frame.columns or column not in frame.columns:
        return {}
    out = frame[["team", column]].copy()
    out[column] = pd.to_numeric(out[column], errors="coerce")
    out = out.sort_values(column, ascending=not descending, na_position="last").reset_index(drop=True)
    return {str(row.team): int(idx + 1) for idx, row in enumerate(out.itertuples(index=False))}


def _coverage_lookup(frame: pd.DataFrame) -> dict[str, float]:
    for column in ("feature_coverage_score", "data_coverage_score", "pairwise_strength_score"):
        values = _value_lookup(frame, column)
        if values:
            return values
    return {}


def _z(value: float, values: np.ndarray) -> float:
    std = float(np.nanstd(values))
    if std <= 1e-9:
        return 0.0
    return float((value - float(np.nanmean(values))) / std)


def _flags(team: str, champion_rate: float, pair_rank: float | None, attack_z: float, defense_z: float, coverage: float | None) -> list[str]:
    flags: list[str] = []
    if pair_rank and pair_rank > 25 and champion_rate > 0.03:
        flags.append("high_champion_outside_top25_pairwise")
    if pair_rank and pair_rank > 30 and champion_rate > 0.02:
        flags.append("high_champion_outside_top30_pairwise")
    if abs(attack_z) > 2.5:
        flags.append("extreme_attack_param")
    if abs(defense_z) > 2.5:
        flags.append("extreme_defense_param")
    if coverage is not None and coverage < 0.5 and champion_rate > 0.02:
        flags.append("high_champion_low_feature_coverage")
    if team in WATCHED_TEAMS and champion_rate > 0.02 and not flags:
        flags.append("watched_high_team")
    return flags


def _driver(champion_rate: float, pair_rank: float | None, path_advantage: float | None, flags: list[str]) -> str:
    if pair_rank and pair_rank <= 10:
        return "model_strength"
    if path_advantage is not None and float(path_advantage) > 0:
        return "path_advantage"
    if any("coverage" in flag for flag in flags):
        return "data_coverage"
    if champion_rate > 0.02:
        return "mixed_or_suspicious"
    return "not_high_champion"


def _markdown(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    def _run() -> None:
        audit, coefficients = build_realism_audit(args)
        write_csv_artifact(audit, args.output, artifact_type="regularized_poisson_realism_audit", config_path=args.config)
        coeff_path = Path(args.output).with_name("regularized_poisson_coefficients.csv")
        write_csv_artifact(coefficients, coeff_path, artifact_type="regularized_poisson_coefficients", config_path=args.config)
        write_report(audit, coefficients, args.report_output)
        print(f"wrote realism audit: {args.output}")
        print(f"wrote coefficient diagnostics: {coeff_path}")
        print(f"wrote realism report: {args.report_output}")

    run_script("wc26.audit_regularized_poisson_realism", _run)


if __name__ == "__main__":
    main()
