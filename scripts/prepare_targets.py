"""Audit 90-minute targets and export pre-match inputs separately from responses."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.replay_historical_world_cups import load_world_cup_inputs
from wc26.evaluation.backtesting import prematch_frame
from wc26.evaluation.regulation import build_targets
from wc26.evaluation.uefa_groups import apply_group_rules


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _replays(root: Path, sources: list[Path]) -> pd.DataFrame:
    packs = root / "data/historical/world_cups"
    raw = root / "data/raw/openfootball_worldcup"
    years = []
    for year in (2010, 2014, 2018, 2022):
        loaded, status = load_world_cup_inputs(packs, year)
        if loaded is None:
            raise ValueError(status)
        sources.extend(sorted((packs / str(year)).glob("*.csv")))
        sources.extend(sorted(raw.glob(f"{year}--*/cup*.txt")))
        years.append(loaded["actual"])
    return pd.concat(years, ignore_index=True)


def prepare_targets(root: Path) -> dict:
    """Validate the existing build, then write only to runs/research/targets."""
    run = root / "runs/research"
    manifest = run / "inputs.json"
    inputs = json.loads(manifest.read_text(encoding="utf-8"))
    rated = run / "match_features_rated.csv"
    config = root / "configs/data_sources.yaml"
    events = root / "data/raw/international_results/goalscorers.csv"
    for path in (rated, config):
        if _sha(path) != inputs["sha256"][path.relative_to(root).as_posix()]:
            raise ValueError(f"Changed input since prepare_research.py: {path.name}")
    sources = [manifest, rated, config, events]
    cups = _replays(root, sources)
    matches = pd.read_csv(rated)
    aliases = yaml.safe_load(config.read_text(encoding="utf-8"))["team_aliases"]
    targets = apply_group_rules(build_targets(matches, cups, pd.read_csv(events), aliases))
    if len(matches) != inputs["matches"]:
        raise ValueError("Population disagrees with research manifest")
    predictors = prematch_frame(matches)
    predictors.insert(0, "match_id", matches.match_id)
    predictors["missing_prior"] = predictors[["rating_diff", "rating_rank_diff"]].isna().any(axis=1)
    coverage = targets.groupby(["window", "competition"], as_index=False).agg(
        matches=("match_id", "size"), period_source=("verified", "sum"),
        eligible=("eligible", "sum"), event_candidates=("candidate_available", "sum"),
    )
    extra = cups.loc[cups.decided_by.ne("regular_time")].copy()
    extra["score_changed"] = extra.goals_a.ne(extra.final_goals_a) | extra.goals_b.ne(extra.final_goals_b)
    extra["outcome_changed"] = extra.final_goals_a.ne(extra.final_goals_b)
    out = run / "targets"
    out.mkdir(parents=True, exist_ok=True)
    outputs = {
        "replays.csv": cups, "extra_time.csv": extra, "labels.csv": targets,
        "coverage.csv": coverage, "predictors.csv": predictors,
    }
    for name, frame in outputs.items():
        frame.to_csv(out / name, index=False, lineterminator="\n")
    summary = {
        "start": inputs["start"], "cutoff": inputs["cutoff"],
        "replay_rows": len(cups), "extra_time": len(extra),
        "score_changes": int(extra.score_changed.sum()), "outcome_changes": int(extra.outcome_changed.sum()),
        "windows": coverage.groupby("window").sum(numeric_only=True).to_dict(orient="index"),
        "event_status": targets.event_status.value_counts().to_dict(),
        "label_status": targets.label_status.value_counts().to_dict(),
        "input_sha256": {p.relative_to(root).as_posix(): _sha(p) for p in sources},
        "output_sha256": {name: _sha(out / name) for name in outputs},
    }
    (out / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    report = prepare_targets(ROOT)
    print(json.dumps({key: value for key, value in report.items() if not key.endswith("sha256")}, indent=2))
