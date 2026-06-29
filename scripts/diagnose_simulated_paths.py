"""Diagnose simulated knockout paths and opponent frequencies."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.run_final_pipeline import (
    _dynamic_strength_params,
    _feature_baseline_params,
    _model_labels,
    _predict_fixture_rows,
    _section,
)
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.dynamic_tournament import simulate_dynamic_tournament
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.utils.paths import data_dir
from wc26.utils.parsing import parse_bool
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


TRACE_COLUMNS = [
    "sim_id",
    "model_variant",
    "team",
    "group",
    "group_finish_position",
    "qualified_as",
    "round_of_32_opponent",
    "round_of_16_opponent",
    "quarter_final_opponent",
    "semi_final_opponent",
    "final_opponent",
    "eliminated_stage",
    "champion",
]
OPPONENT_STAGE_COLUMNS = {
    "round_of_32": "round_of_32_opponent",
    "round_of_16": "round_of_16_opponent",
    "quarter_final": "quarter_final_opponent",
    "semi_final": "semi_final_opponent",
    "final": "final_opponent",
}
OPPONENT_FREQUENCY_COLUMNS = [
    "model_variant",
    "team",
    "round",
    "opponent",
    "count",
    "frequency_over_all_sims",
    "reached_round_count",
    "frequency_given_reached_round",
]
DEFAULT_TEAMS = "Argentina,Morocco,Iran,Belgium,Portugal,Spain,Brazil,France,Germany,England"


def _parse_teams(raw: str) -> list[str]:
    return [team.strip() for team in raw.split(",") if team.strip()]


def _markdown_table(frame: pd.DataFrame, columns: list[str], *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows available._\n"
    subset = frame.loc[:, [col for col in columns if col in frame.columns]].head(max_rows)
    headers = list(subset.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def _display_path(path: str | Path) -> str:
    raw = Path(path)
    resolved = raw if raw.is_absolute() else (ROOT / raw)
    try:
        return resolved.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return raw.as_posix()


def _default_output_paths(config: dict[str, Any]) -> tuple[str, str, str]:
    outputs = _section(config, "outputs")
    data_out = ROOT / str(outputs.get("data_dir", "data/processed"))
    table_out = ROOT / str(outputs.get("reports_tables_dir", "reports/tables"))
    return (
        str(data_out / "simulated_path_traces.csv"),
        str(data_out / "simulated_path_opponent_frequencies.csv"),
        str(table_out / "simulated_path_diagnostics.md"),
    )


def _console_safe(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)


def _build_model_candidates(config: dict[str, Any], matches: pd.DataFrame) -> dict[str, dict[str, Any]]:
    models_cfg = _section(config, "models")
    candidates: dict[str, dict[str, Any]] = {}
    baseline_cfg = _section(models_cfg, "baseline_poisson")
    if baseline_cfg.get("enabled", False):
        model_name, model_variant = _model_labels(baseline_cfg, "baseline_poisson")
        candidates[model_variant] = {
            "model_name": model_name,
            "model_variant": model_variant,
            "model": BaselinePoissonModel().fit(matches),
        }
    feature_cfg = _section(models_cfg, "feature_baseline")
    if feature_cfg.get("enabled", False):
        model_name, model_variant = _model_labels(feature_cfg, "feature_aware_baseline_v2")
        candidates[model_variant] = {
            "model_name": model_name,
            "model_variant": model_variant,
            "model": FeatureAwareBaselineModel(**_feature_baseline_params(feature_cfg)).fit(matches),
        }
    dynamic_cfg = _section(models_cfg, "dynamic_strength")
    if dynamic_cfg.get("enabled", False):
        model_name, model_variant = _model_labels(dynamic_cfg, "dynamic_strength_model")
        params = _dynamic_strength_params(dynamic_cfg)
        params["model_name"] = model_name
        params["model_variant"] = model_variant
        candidates[model_variant] = {
            "model_name": model_name,
            "model_variant": model_variant,
            "model": DynamicStrengthModel(**params).fit(matches),
        }
    return candidates


def _selected_variants(model_variant: str, candidates: dict[str, dict[str, Any]]) -> list[str]:
    if model_variant == "all":
        preferred = ("baseline_v1", "baseline_v2", "dynamic_v1")
        return [variant for variant in preferred if variant in candidates] + [
            variant for variant in sorted(candidates) if variant not in preferred
        ]
    if model_variant not in candidates:
        available = ", ".join(sorted(candidates)) or "none"
        raise ValueError(f"Requested model variant `{model_variant}` is not available. Available: {available}")
    return [model_variant]


def run_trace_simulations(
    *,
    config: dict[str, Any],
    fixtures: pd.DataFrame,
    matches: pd.DataFrame,
    model_variant: str,
    n_sims: int,
    random_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run path-trace simulations for selected baseline model variants."""
    candidates = _build_model_candidates(config, matches)
    trace_frames: list[pd.DataFrame] = []
    stage_frames: list[pd.DataFrame] = []
    for variant in _selected_variants(model_variant, candidates):
        candidate = candidates[variant]
        sim_cfg = _section(config, "simulation")
        if (
            parse_bool(sim_cfg.get("dynamic_in_tournament", False))
            and parse_bool(sim_cfg.get("dynamic_match_engine", False))
            and isinstance(candidate["model"], DynamicStrengthModel)
        ):
            result = simulate_dynamic_tournament(
                fixtures,
                n_sims=n_sims,
                rng_seed=random_seed,
                model=candidate["model"],
                collect_traces=True,
                model_variant=variant,
                group_update_weight=float(sim_cfg.get("tournament_update_weight_group", 0.08)),
                knockout_update_weight=float(sim_cfg.get("tournament_update_weight_knockout", 0.12)),
                max_state_delta_per_match=float(sim_cfg.get("max_state_delta_per_match", 0.06)),
            )
        else:
            sim_fixtures = _predict_fixture_rows(
                candidate["model"],
                fixtures,
                str(candidate["model_name"]),
                str(candidate["model_variant"]),
            )
            result = simulate_tournament(
                sim_fixtures,
                n_sims=n_sims,
                rng_seed=random_seed,
                model=candidate["model"],
                collect_traces=True,
                model_variant=variant,
            )
        traces = result["path_traces"]
        if traces is None or traces.empty:
            raise RuntimeError(f"No path traces were collected for `{variant}`")
        trace_frames.append(traces.loc[:, TRACE_COLUMNS].copy())
        stage = result["stage_rates"].copy()
        stage.insert(0, "model_variant", variant)
        stage.insert(0, "model_name", str(candidate["model_name"]))
        stage_frames.append(stage)
    return pd.concat(trace_frames, ignore_index=True), pd.concat(stage_frames, ignore_index=True)


def opponent_frequencies(traces: pd.DataFrame, teams: list[str], *, num_sims: int) -> pd.DataFrame:
    """Summarize most common knockout opponents by team and round."""
    selected = traces[traces["team"].isin(teams)].copy()
    rows: list[dict[str, Any]] = []
    for (variant, team), team_df in selected.groupby(["model_variant", "team"]):
        for round_name, col in OPPONENT_STAGE_COLUMNS.items():
            opponents = team_df[col].dropna().astype(str).str.strip()
            opponents = opponents[opponents.ne("")]
            reached_round_count = int(len(opponents))
            for opponent, count in opponents.value_counts().items():
                rows.append(
                    {
                        "model_variant": variant,
                        "team": team,
                        "round": round_name,
                        "opponent": opponent,
                        "count": int(count),
                        "frequency_over_all_sims": float(count / num_sims),
                        "reached_round_count": reached_round_count,
                        "frequency_given_reached_round": float(count / reached_round_count)
                        if reached_round_count
                        else 0.0,
                    }
                )
    return pd.DataFrame(rows, columns=OPPONENT_FREQUENCY_COLUMNS)


def _frequency_table(traces: pd.DataFrame, teams: list[str], column: str, label: str) -> pd.DataFrame:
    selected = traces[traces["team"].isin(teams)].copy()
    rows: list[dict[str, Any]] = []
    for (variant, team), team_df in selected.groupby(["model_variant", "team"]):
        counts = team_df[column].fillna("none").astype(str).value_counts()
        total = len(team_df)
        for value, count in counts.items():
            rows.append(
                {
                    "model_variant": variant,
                    "team": team,
                    label: value,
                    "count": int(count),
                    "rate": float(count / total) if total else 0.0,
                }
            )
    return pd.DataFrame(rows)


def conditional_title_probabilities(traces: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute conditional title probabilities from path traces."""
    selected = traces[traces["team"].isin(teams)].copy()
    rows = []
    for (variant, team), team_df in selected.groupby(["model_variant", "team"]):
        champion = int(team_df["champion"].astype(bool).sum())
        qualified = int(team_df["qualified_as"].fillna("").astype(str).str.strip().ne("").sum())
        qf = int(team_df["quarter_final_opponent"].notna().sum())
        sf = int(team_df["semi_final_opponent"].notna().sum())
        final = int(team_df["final_opponent"].notna().sum())
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "champion_rate": champion / len(team_df),
                "champion_given_qualified": champion / qualified if qualified else 0.0,
                "champion_given_qf": champion / qf if qf else 0.0,
                "champion_given_sf": champion / sf if sf else 0.0,
                "champion_given_final": champion / final if final else 0.0,
                "qualified_rate": qualified / len(team_df),
                "qf_rate": qf / len(team_df),
                "sf_rate": sf / len(team_df),
                "final_rate": final / len(team_df),
            }
        )
    return pd.DataFrame(rows).sort_values(["model_variant", "champion_rate"], ascending=[True, False])


def _top_opponents(opponents: pd.DataFrame, stage: str) -> pd.DataFrame:
    if opponents.empty:
        return opponents
    return (
        opponents[opponents["round"].eq(stage)]
        .sort_values(["model_variant", "team", "count"], ascending=[True, True, False])
        .groupby(["model_variant", "team"], as_index=False)
        .head(3)
    )


def build_markdown_report(
    *,
    config_path: str,
    model_variant: str,
    traces: pd.DataFrame,
    opponents: pd.DataFrame,
    teams: list[str],
    num_sims: int,
    seed: int,
    trace_output: str,
    freq_output: str,
    report_output: str,
) -> str:
    """Build simulated path diagnostics markdown."""
    variants = sorted(traces["model_variant"].astype(str).unique())
    expected_rows = num_sims * 48 * max(len(variants), 1)
    champion_rates = (
        traces.groupby(["model_variant", "team"], as_index=False)["champion"]
        .mean()
        .rename(columns={"champion": "champion_rate"})
        .sort_values(["model_variant", "champion_rate", "team"], ascending=[True, False, True])
    )
    elimination = _frequency_table(traces, teams, "eliminated_stage", "eliminated_stage")
    selected_opponents = opponents[opponents["team"].isin(teams)].sort_values(
        ["model_variant", "team", "round", "count"],
        ascending=[True, True, True, False],
    )

    lines = [
        "# Simulated Path Diagnostics",
        "",
        "## Run Metadata",
        f"- config path: `{config_path}`",
        f"- model variant: `{model_variant}`",
        f"- resolved model variants: {', '.join(variants)}",
        f"- number of simulations: `{num_sims}`",
        f"- seed: `{seed}`",
        f"- trace output: `{_display_path(trace_output)}`",
        f"- frequency output: `{_display_path(freq_output)}`",
        f"- report output: `{_display_path(report_output)}`",
        "- diagnostic only: no model, bracket, qualification, raw-data, or tuning changes were performed.",
        "",
        "## Trace Row Count Sanity Check",
        f"- trace rows: `{len(traces)}`",
        f"- expected rows: `{expected_rows}`",
        f"- status: `{'pass' if len(traces) == expected_rows else 'check'}`",
        "",
        "## Champion Rates From Trace Run",
        _markdown_table(champion_rates, ["model_variant", "team", "champion_rate"], max_rows=20),
        "## Stage Elimination Counts And Rates For Notable Teams",
        _markdown_table(elimination, ["model_variant", "team", "eliminated_stage", "count", "rate"], max_rows=80),
        "## Opponent-Frequency Summaries For Notable Teams",
        _markdown_table(
            selected_opponents,
            [
                "model_variant",
                "team",
                "round",
                "opponent",
                "count",
                "frequency_over_all_sims",
                "reached_round_count",
                "frequency_given_reached_round",
            ],
            max_rows=120,
        ),
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_rated_fast.yaml"))
    parser.add_argument("--fixtures", default=str(data_dir("processed", "fixture_prediction_input_rated.csv")))
    parser.add_argument("--matches", default=str(data_dir("processed", "match_features_rated.csv")))
    parser.add_argument("--teams", default=DEFAULT_TEAMS)
    parser.add_argument("--model-variant", default="baseline_v2")
    parser.add_argument("--num-sims", "--n-sims", dest="num_sims", type=int, default=2000)
    parser.add_argument("--seed", "--random-seed", dest="seed", type=int, default=42)
    parser.add_argument(
        "--report-output",
        "--output",
        dest="report_output",
        default=None,
    )
    parser.add_argument(
        "--trace-output",
        "--traces-output",
        dest="trace_output",
        default=None,
    )
    parser.add_argument(
        "--freq-output",
        "--opponents-output",
        dest="freq_output",
        default=None,
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run simulated path diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        default_trace, default_freq, default_report = _default_output_paths(config)
        trace_output = args.trace_output or default_trace
        freq_output = args.freq_output or default_freq
        report_output = args.report_output or default_report
        fixtures = load_csv_frame(args.fixtures)
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        teams = _parse_teams(args.teams)
        traces, stage_rates = run_trace_simulations(
            config=config,
            fixtures=fixtures,
            matches=matches,
            model_variant=args.model_variant,
            n_sims=args.num_sims,
            random_seed=args.seed,
        )
        opponents = opponent_frequencies(traces, teams, num_sims=args.num_sims)
        report = build_markdown_report(
            config_path=args.config,
            model_variant=args.model_variant,
            traces=traces,
            opponents=opponents,
            teams=teams,
            num_sims=args.num_sims,
            seed=args.seed,
            trace_output=trace_output,
            freq_output=freq_output,
            report_output=report_output,
        )
        traces_path = Path(trace_output)
        opponents_path = Path(freq_output)
        report_path = Path(report_output)
        traces_path.parent.mkdir(parents=True, exist_ok=True)
        opponents_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        traces.to_csv(traces_path, index=False)
        opponents.to_csv(opponents_path, index=False)
        report_path.write_text(report, encoding="utf-8")
        print(_console_safe(report))
        print(f"wrote simulated path traces to {traces_path.resolve()}")
        print(f"wrote opponent frequencies to {opponents_path.resolve()}")
        print(f"wrote simulated path diagnostics to {report_path.resolve()}")

    run_script("wc26.diagnose_simulated_paths", _run)


if __name__ == "__main__":
    main()
