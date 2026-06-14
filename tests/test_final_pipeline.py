from __future__ import annotations

from pathlib import Path

from scripts import run_final_pipeline
from wc26.utils.script_runner import load_yaml_config


def test_final_pipeline_parser_accepts_config_override(tmp_path: Path) -> None:
    args = run_final_pipeline.build_parser().parse_args(["--config", str(tmp_path / "config.yaml")])

    assert args.config.endswith("config.yaml")


def test_final_pipeline_default_config_is_smoke_safe() -> None:
    cfg = load_yaml_config("configs/final_pipeline.yaml")

    assert cfg["models"]["baseline_poisson"]["enabled"] is True
    assert cfg["models"]["feature_baseline"]["enabled"] is True
    assert cfg["models"]["bayesian_static"]["require_bayesian"] is False
    assert cfg["models"]["bayesian_dynamic"]["require_bayesian"] is False
    assert int(cfg["simulation"]["n_sims"]) <= 50
