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

from scripts.run_final_pipeline import _feature_baseline_params, _model_labels, _predict_fixture_rows, _section
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.simulation.monte_carlo import simulate_tournament
from wc26.utils.paths import data_dir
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
    "stage",
    "opponent",
    "count",
    "rate_among_stage_appearances",
    "stage_appearances",
]
DEFAULT_TEAMS = "Argentina,Morocco,Belgium,Spain,Portugal,Brazil,Iran,England,Germany,France,Netherlands,Colombia"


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
    return candidates


def _selected_variants(model_variant: str, candidates: dict[str, dict[str, Any]]) -> list[str]:
    if model_variant == "all":
        return [variant for variant in ("baseline_v1", "baseline_v2") if variant in candidates]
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


def opponent_frequencies(traces: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Summarize most common knockout opponents by team/stage."""
    selected = traces[traces["team"].isin(teams)].copy()
    rows: list[dict[str, Any]] = []
    for (variant, team), team_df in selected.groupby(["model_variant", "team"]):
        for stage, col in OPPONENT_STAGE_COLUMNS.items():
            opponents = team_df[col].dropna().astype(str)
            total = int(len(opponents))
            for opponent, count in opponents.value_counts().items():
                rows.append(
                    {
                        "model_variant": variant,
                        "team": team,
                        "stage": stage,
                        "opponent": opponent,
                        "count": int(count),
                        "rate_among_stage_appearances": float(count / total) if total else 0.0,
                        "stage_appearances": total,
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
        qualified = int(team_df["qualified_as"].ne("eliminated_group").sum())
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
        opponents[opponents["stage"].eq(stage)]
        .sort_values(["model_variant", "team", "count"], ascending=[True, True, False])
        .groupby(["model_variant", "team"], as_index=False)
        .head(3)
    )


def build_markdown_report(
    *,
    traces: pd.DataFrame,
    stage_rates: pd.DataFrame,
    opponents: pd.DataFrame,
    teams: list[str],
    n_sims: int,
    random_seed: int,
) -> str:
    """Build simulated path diagnostics markdown."""
    selected_stage = stage_rates[stage_rates["team"].isin(teams)].sort_values(
        ["model_variant", "champion_rate"],
        ascending=[True, False],
    )
    group_finish = _frequency_table(traces, teams, "group_finish_position", "group_finish_position")
    qual_type = _frequency_table(traces, teams, "qualified_as", "qualified_as")
    elimination = _frequency_table(traces, teams, "eliminated_stage", "eliminated_stage")
    conditionals = conditional_title_probabilities(traces, teams)
    direct_teams = ["Argentina", "Morocco", "Belgium", "Spain", "France", "Germany", "Netherlands", "Colombia"]
    direct = conditionals[conditionals["team"].isin(direct_teams)]

    lines = [
        "# Simulated Path Diagnostics",
        "",
        f"- n_sims: `{n_sims}`",
        f"- random_seed: `{random_seed}`",
        f"- model variants: {', '.join(sorted(traces['model_variant'].astype(str).unique()))}",
        "",
        "## Champion Rates From Trace Run",
        _markdown_table(selected_stage, ["model_variant", "team", "champion_rate", "reach_final_rate", "qualify_rate"], max_rows=40),
        "## Group Finish Frequencies",
        _markdown_table(group_finish, ["model_variant", "team", "group_finish_position", "count", "rate"], max_rows=60),
        "## Qualification Type Frequencies",
        _markdown_table(qual_type, ["model_variant", "team", "qualified_as", "count", "rate"], max_rows=60),
        "## Most Common Round Of 32 Opponents",
        _markdown_table(_top_opponents(opponents, "round_of_32"), ["model_variant", "team", "opponent", "count", "rate_among_stage_appearances"], max_rows=60),
        "## Most Common Round Of 16 Opponents",
        _markdown_table(_top_opponents(opponents, "round_of_16"), ["model_variant", "team", "opponent", "count", "rate_among_stage_appearances"], max_rows=60),
        "## Most Common Quarter-Final Opponents",
        _markdown_table(_top_opponents(opponents, "quarter_final"), ["model_variant", "team", "opponent", "count", "rate_among_stage_appearances"], max_rows=60),
        "## Most Common Semi-Final Opponents",
        _markdown_table(_top_opponents(opponents, "semi_final"), ["model_variant", "team", "opponent", "count", "rate_among_stage_appearances"], max_rows=60),
        "## Most Common Final Opponents",
        _markdown_table(_top_opponents(opponents, "final"), ["model_variant", "team", "opponent", "count", "rate_among_stage_appearances"], max_rows=60),
        "## Elimination Stage Frequencies",
        _markdown_table(elimination, ["model_variant", "team", "eliminated_stage", "count", "rate"], max_rows=80),
        "## Conditional Title Probabilities",
        _markdown_table(
            conditionals,
            [
                "model_variant",
                "team",
                "champion_rate",
                "champion_given_qualified",
                "champion_given_qf",
                "champion_given_sf",
                "champion_given_final",
            ],
            max_rows=60,
        ),
        "## Direct Comparison",
        _markdown_table(
            direct,
            ["model_variant", "team", "champion_rate", "qualified_rate", "qf_rate", "sf_rate", "final_rate", "champion_given_final"],
            max_rows=40,
        ),
        "## Interpretation Guide",
        "- Easy group: high `group_winner` or `group_runner_up` rates and high `qualified_rate`.",
        "- Easy R32/R16: repeated lower-strength or lower-seeded opponents in early-stage opponent frequency tables.",
        "- Avoiding top teams until late: QF/SF/final opponent tables show whether elite teams appear late rather than early.",
        "- High win rate once in final: compare `champion_given_final` across teams.",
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
    parser.add_argument("--n-sims", type=int, default=2000)
    parser.add_argument("--random-seed", type=int, default=42)
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "simulated_path_diagnostics.md"))
    parser.add_argument("--traces-output", default=str(data_dir("processed", "simulated_path_traces.csv")))
    parser.add_argument(
        "--opponents-output",
        default=str(data_dir("processed", "simulated_path_opponent_frequencies.csv")),
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run simulated path diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        fixtures = load_csv_frame(args.fixtures)
        matches = load_csv_frame(args.matches, parse_dates=["date"])
        teams = _parse_teams(args.teams)
        traces, stage_rates = run_trace_simulations(
            config=config,
            fixtures=fixtures,
            matches=matches,
            model_variant=args.model_variant,
            n_sims=args.n_sims,
            random_seed=args.random_seed,
        )
        opponents = opponent_frequencies(traces, teams)
        report = build_markdown_report(
            traces=traces,
            stage_rates=stage_rates,
            opponents=opponents,
            teams=teams,
            n_sims=args.n_sims,
            random_seed=args.random_seed,
        )
        traces_path = Path(args.traces_output)
        opponents_path = Path(args.opponents_output)
        report_path = Path(args.output)
        traces_path.parent.mkdir(parents=True, exist_ok=True)
        opponents_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        traces.to_csv(traces_path, index=False)
        opponents.to_csv(opponents_path, index=False)
        report_path.write_text(report, encoding="utf-8")
        print(report)
        print(f"wrote simulated path traces to {traces_path.resolve()}")
        print(f"wrote opponent frequencies to {opponents_path.resolve()}")
        print(f"wrote simulated path diagnostics to {report_path.resolve()}")

    run_script("wc26.diagnose_simulated_paths", _run)


if __name__ == "__main__":
    main()
