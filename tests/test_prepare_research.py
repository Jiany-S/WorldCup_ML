"""Exercise the raw-to-report command in an empty, isolated project."""

import json
from pathlib import Path
import shutil
import sys

import pandas as pd
import pytest
import yaml

from scripts import prepare_research


def test_research_command_keeps_legacy_files_untouched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = tmp_path / "configs"
    settings.mkdir()
    for name in ("features.yaml", "data_sources.yaml"):
        shutil.copyfile(Path("configs") / name, settings / name)
    name = "final_pipeline_report_regularized_poisson_fast.yaml"
    config = yaml.safe_load((Path("configs") / name).read_text(encoding="utf-8"))
    config["simulation"]["n_sims"] = 2
    (settings / name).write_text(yaml.safe_dump(config), encoding="utf-8")

    raw = tmp_path / "data/raw/international_results"
    raw.mkdir(parents=True)
    (raw / "results.csv").write_text(
        "date,home_team,away_team,home_score,away_score,tournament,neutral\n"
        "2024-01-01,Amber,Blue,1,0,Friendly,True\n"
        "2024-02-01,Coral,Green,0,1,Friendly,True\n"
        "2024-03-01,Green,Amber,1,1,Friendly,True\n"
        "2024-04-01,Blue,Coral,2,1,Friendly,True\n"
        "2025-07-01,Amber,Blue,0,1,Friendly,True\n"
        "2026-06-11,Amber,Blue,8,0,Friendly,True\n",
        encoding="utf-8",
    )
    legacy = tmp_path / "data/processed"
    legacy.mkdir()
    shutil.copyfile("data/smoke/fixtures.csv", legacy / "fixture_prediction_input.csv")
    sentinel = legacy / "match_features_rated.csv"
    sentinel.write_text("archived", encoding="utf-8")

    monkeypatch.setattr(prepare_research, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["prepare_research.py", "--rebuild-elo", "--report"])
    prepare_research.main()

    out = tmp_path / "runs/research"
    manifest = json.loads((out / "inputs.json").read_text(encoding="utf-8"))
    assert manifest["matches"] == 5
    assert manifest["fixtures"] == 6
    assert manifest["snapshots"] == 10
    games = pd.read_csv(out / "match_features_rated.csv")
    assert games.match_id.is_unique
    assert pd.isna(games.iloc[0].rating_diff)
    assert "Research diagnostic" in (out / "tables/final_model_card.md").read_text(encoding="utf-8")
    assert (out / "data/final_model_comparison_predictions.csv").is_file()
    assert sentinel.read_text(encoding="utf-8") == "archived"
