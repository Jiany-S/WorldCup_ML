"""Rebuild historical inputs and a coverage report without touching legacy outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import build_features, build_team_elo_ratings, ingest_international_results
from scripts import ingest_team_ratings, merge_team_ratings


START = "2016-01-01"
CUTOFF = "2026-06-10"


def prepare(root: Path, *, rebuild_elo: bool) -> Path:
    """Build dated artifacts and a separate config for optional diagnostic runs."""
    out = root / "runs/research"
    results = root / "data/raw/international_results/results.csv"
    fixtures = root / "data/processed/fixture_prediction_input.csv"
    ratings = root / "data/raw/team_ratings.csv"
    matches = out / "matches_canonical.csv"
    features = out / "match_features.csv"
    canonical = out / "team_ratings_canonical.csv"
    rated = out / "match_features_rated.csv"
    future = out / "fixture_prediction_input_rated.csv"
    sources = root / "configs/data_sources.yaml"
    settings = root / "configs/features.yaml"
    template = root / "configs/final_pipeline_report_regularized_poisson_fast.yaml"
    out.mkdir(parents=True, exist_ok=True)
    ingest_international_results.main([
        "--config", str(sources), "--team-aliases-config", str(sources),
        "--input", str(results), "--output", str(matches), "--start-date", START, "--end-date", CUTOFF,
    ])
    build_features.main(["--config", str(settings), "--input", str(matches), "--output", str(features)])
    if rebuild_elo:
        ratings = out / "team_ratings.csv"
        build_team_elo_ratings.main([
            "--config", str(sources), "--matches", str(results), "--output", str(ratings),
            "--output-start-date", START, "--end-date", CUTOFF,
        ])
    ingest_team_ratings.main(["--config", str(sources), "--input", str(ratings), "--output", str(canonical)])
    merge_team_ratings.main([
        "--matches", str(features), "--ratings", str(canonical), "--fixtures", str(fixtures),
        "--fixture-as-of-date", CUTOFF, "--output", str(rated), "--fixture-output", str(future),
        "--coverage-output", str(out / "coverage.csv"),
    ])

    games = pd.read_csv(rated)
    ids = pd.read_csv(matches).match_id
    if ids.isna().any() or not ids.is_unique or set(games.match_id) != set(ids) or len(games) != len(ids):
        raise ValueError("Match IDs changed during feature construction")
    snapshots = pd.read_csv(canonical)
    dates = games.set_index("match_id").date
    if not snapshots.last_match_id.map(dates).eq(snapshots.date).all():
        raise ValueError("Rating snapshot does not match the source match date and ID")
    paths = [results, fixtures, ratings, sources, settings, template, matches, features, canonical, rated, future]
    report = {
        "start": START, "cutoff": CUTOFF, "rebuilt_elo": rebuild_elo,
        "matches": len(games), "snapshots": len(snapshots), "fixtures": len(pd.read_csv(future)),
        "incomplete_prior_pairs": int(games[["rating_diff", "rating_rank_diff"]].isna().any(axis=1).sum()),
        "sha256": {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    }
    (out / "inputs.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    config = yaml.safe_load(template.read_text(encoding="utf-8"))
    config["inputs"].update(
        match_features=str(rated),
        fixture_prediction_input=str(future),
        pairwise_matrix=str(out / "pairwise_top_team_matrix.csv"),
    )
    config["outputs"].update(
        data_dir=str(out / "data"),
        reports_tables_dir=str(out / "tables"),
        reports_figures_dir=str(out / "figures"),
    )
    path = out / "diagnostic.yaml"
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    print(f"Verified {len(ids)} matches. See {out / 'inputs.json'}")
    return path


def main() -> None:
    """Prepare inputs, optionally rebuilding Elo or running the legacy diagnostic."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild-elo", action="store_true", help="Recompute ratings from the full results history")
    parser.add_argument("--report", action="store_true", help="Also run the retrospective fast model report")
    args = parser.parse_args()
    config = prepare(ROOT, rebuild_elo=args.rebuild_elo)
    if args.report:
        from scripts.run_final_pipeline import main as run_pipeline

        run_pipeline(["--config", str(config)])


if __name__ == "__main__":
    main()
