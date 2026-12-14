from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from wc26.app.prediction_service import PredictionService
from wc26.app.result_locking import validate_known_results
from wc26.app.scenario_state import TournamentScenario
from wc26.app.serialization import compact_json, load_known_results, scenario_from_config, write_scenario_outputs
from wc26.app.stage_resume import simulate_tournament_with_known_results
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels


class ConstantModel:
    max_goals = 10

    def predict_score_rates(self, team_a: str, team_b: str, neutral_site: bool = True, context=None) -> tuple[float, float]:
        return 1.6, 1.0

    def predict_match_outcome_probs(self, team_a: str, team_b: str, neutral_site: bool = True, context=None) -> dict[str, float]:
        return {"team_a_win": 0.5, "draw": 0.25, "team_b_win": 0.25}


def _full_fixtures() -> pd.DataFrame:
    groups = {label: [f"{label}{idx}" for idx in range(1, 5)] for label in group_labels()}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["stage"] = "group"
    fixtures["neutral_site"] = True
    fixtures["match_no"] = range(1, len(fixtures) + 1)
    fixtures["lambda_a"] = 1.2
    fixtures["lambda_b"] = 1.0
    fixtures["p_team_a_win"] = 0.4
    fixtures["p_draw"] = 0.3
    fixtures["p_team_b_win"] = 0.3
    return ensure_fixture_ids(fixtures)


def _known_group_results(fixtures: pd.DataFrame) -> list[dict[str, object]]:
    rows = []
    order = {str(idx): idx for idx in range(1, 5)}
    for row in fixtures.itertuples(index=False):
        a_rank = order[str(row.team_a)[1]]
        b_rank = order[str(row.team_b)[1]]
        if a_rank < b_rank:
            goals_a, goals_b = 3, 0
        else:
            goals_a, goals_b = 0, 3
        rows.append(
            {
                "fixture_id": row.fixture_id,
                "match_no": int(row.match_no),
                "stage": "group",
                "team_a": row.team_a,
                "team_b": row.team_b,
                "goals_a": goals_a,
                "goals_b": goals_b,
                "decided_by": "regular_time",
            }
        )
    return rows


def _run_known(known: list[dict[str, object]], n_sims: int = 1) -> dict[str, object]:
    scenario = TournamentScenario(n_sims=n_sims, random_seed=7, score_rate_temperature=1.0)
    return simulate_tournament_with_known_results(_full_fixtures(), known, ConstantModel(), n_sims, 7, scenario)


@pytest.fixture
def service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> PredictionService:
    """Exercise the real model config with synthetic data and an unrelated cwd."""
    config = Path("configs/final_pipeline_report_regularized_poisson_fast.yaml")
    settings = yaml.safe_load(config.read_text(encoding="utf-8"))
    for key, source in (("match_features", "matches.csv"), ("fixture_prediction_input", "fixtures.csv")):
        target = tmp_path / settings["inputs"][key]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((Path("data/smoke") / source).read_bytes())
    local_config = tmp_path / config
    local_config.parent.mkdir()
    local_config.write_bytes(config.read_bytes())
    monkeypatch.chdir(tmp_path.parent)
    return PredictionService.load_from_config(local_config)


def test_prediction_service_loads_canonical_config_and_predicts_one_fixture(service: PredictionService) -> None:
    first = service.fixtures.iloc[0]

    prediction = service.predict_fixture(str(first.team_a), str(first.team_b))

    assert prediction["model_variant"] == "regularized_poisson_v1"
    assert prediction["lambda_a"] > 0
    assert abs(prediction["p_team_a_win"] + prediction["p_draw"] + prediction["p_team_b_win"] - 1.0) < 1e-6


def test_known_group_stage_result_is_locked_and_not_resimulated() -> None:
    fixtures = _full_fixtures()
    first = fixtures.iloc[0]
    known = [
        {
            "fixture_id": first.fixture_id,
            "match_no": int(first.match_no),
            "stage": "group",
            "team_a": first.team_a,
            "team_b": first.team_b,
            "goals_a": 9,
            "goals_b": 0,
        }
    ]

    result = _run_known(known, n_sims=3)

    locked = result["locked_results"]
    assert locked.loc[0, "goals_a"] == 9
    assert locked.loc[0, "goals_b"] == 0
    assert first.fixture_id not in set(result["remaining_fixture_predictions"]["fixture_id"])


def test_known_knockout_result_advances_winner() -> None:
    known = _known_group_results(_full_fixtures())
    known.append({"match_no": 73, "stage": "round_of_32", "team_a": "A2", "team_b": "B2", "goals_a": 2, "goals_b": 0})

    result = _run_known(known)
    knockout = result["last_knockout_results"]

    assert knockout.loc[knockout["match_no"].eq(73), "winner"].item() == "A2"
    assert "B2" not in set(knockout.loc[knockout["match_no"].gt(73), ["winner", "team_a", "team_b"]].stack())


def test_penalty_result_with_tied_goals_advances_provided_winner() -> None:
    known = _known_group_results(_full_fixtures())
    known.append(
        {
            "match_no": 73,
            "stage": "round_of_32",
            "team_a": "A2",
            "team_b": "B2",
            "goals_a": 1,
            "goals_b": 1,
            "winner": "B2",
            "loser": "A2",
            "decided_by": "penalties",
        }
    )

    result = _run_known(known)
    row = result["last_knockout_results"].loc[lambda df: df["match_no"].eq(73)].iloc[0]

    assert row["winner"] == "B2"
    assert row["decided_by"] == "penalties"


def test_partial_round_of_16_state_creates_quarterfinal_slot() -> None:
    known = _known_group_results(_full_fixtures())
    known.extend(
        [
            {"match_no": 73, "stage": "round_of_32", "team_a": "A2", "team_b": "B2", "goals_a": 1, "goals_b": 0},
            {"match_no": 76, "stage": "round_of_32", "team_a": "C1", "team_b": "F2", "goals_a": 1, "goals_b": 0},
            {"match_no": 78, "stage": "round_of_32", "team_a": "E2", "team_b": "I2", "goals_a": 1, "goals_b": 0},
            {"match_no": 91, "stage": "round_of_16", "team_a": "C1", "team_b": "E2", "goals_a": 1, "goals_b": 0},
        ]
    )

    # M91 takes W76 and W78. The old route incorrectly fed W73 into M91.
    with pytest.raises(ValueError, match="Known result teams do not match"):
        _run_known([*known[:-1], dict(known[-1], team_a="A2")])
    result = _run_known(known)
    match_99 = result["last_knockout_results"].loc[lambda df: df["match_no"].eq(99)].iloc[0]

    assert match_99["team_a"] == "C1"


def test_partial_quarterfinal_state_creates_semifinal_slot() -> None:
    baseline = _run_known(_known_group_results(_full_fixtures()))
    prior = baseline["last_knockout_results"].loc[lambda df: df["match_no"].lt(99)]
    known = _known_group_results(_full_fixtures())
    for row in prior.itertuples(index=False):
        known.append(
            {
                "match_no": int(row.match_no),
                "stage": row.stage,
                "team_a": row.team_a,
                "team_b": row.team_b,
                "goals_a": row.goals_a,
                "goals_b": row.goals_b,
                "winner": row.winner,
                "loser": row.loser,
                "decided_by": row.decided_by,
            }
        )
    match_99 = baseline["last_knockout_results"].loc[lambda df: df["match_no"].eq(99)].iloc[0]
    known.append(
        {
            "match_no": 99,
            "stage": "quarter_final",
            "team_a": match_99.team_a,
            "team_b": match_99.team_b,
            "goals_a": 2,
            "goals_b": 0,
            "winner": match_99.team_a,
            "loser": match_99.team_b,
        }
    )

    result = _run_known(known)
    match_102 = result["last_knockout_results"].loc[lambda df: df["match_no"].eq(102)].iloc[0]

    assert match_99.team_a in {match_102["team_a"], match_102["team_b"]}


def test_duplicate_known_results_fail_validation() -> None:
    frame = pd.DataFrame(
        [
            {"fixture_id": "x", "stage": "group", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"fixture_id": "x", "stage": "group", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
        ]
    )

    with pytest.raises(ValueError, match="Duplicate"):
        validate_known_results(frame)


def test_winner_team_mismatch_fails_validation() -> None:
    frame = pd.DataFrame(
        [{"match_no": 73, "stage": "round_of_32", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 1, "winner": "C"}]
    )

    with pytest.raises(ValueError, match="winner"):
        validate_known_results(frame)


def test_future_round_inconsistency_fails_validation_during_resume() -> None:
    known = _known_group_results(_full_fixtures())
    known.append({"match_no": 91, "stage": "round_of_16", "team_a": "NotA", "team_b": "NotB", "goals_a": 1, "goals_b": 0})

    with pytest.raises(ValueError, match="Known result teams"):
        _run_known(known)


def test_score_rate_temperature_is_applied_to_scenario_fixture_predictions(service: PredictionService) -> None:
    raw = service.fixture_predictions(TournamentScenario(score_rate_temperature=1.0)).iloc[0]
    tempered = service.fixture_predictions(TournamentScenario(score_rate_temperature=2.0)).iloc[0]

    assert abs((raw.lambda_a + raw.lambda_b) - (tempered.lambda_a + tempered.lambda_b)) < 1e-9
    assert abs(tempered.lambda_a - tempered.lambda_b) < abs(raw.lambda_a - raw.lambda_b)


def test_scenario_config_can_run_with_tiny_synthetic_fixtures(tmp_path: Path) -> None:
    matches = tmp_path / "matches.csv"
    fixtures = tmp_path / "fixtures.csv"
    config = tmp_path / "config.yaml"
    known = tmp_path / "known.csv"
    pd.DataFrame(
        [
            {"date": "2024-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2024-01-02", "team_a": "C", "team_b": "D", "goals_a": 1, "goals_b": 1},
            {"date": "2024-01-03", "team_a": "A", "team_b": "C", "goals_a": 1, "goals_b": 0},
        ]
    ).to_csv(matches, index=False)
    ensure_fixture_ids(create_round_robin_group_fixtures({"A": ["A", "B", "C", "D"]}).assign(stage="group", neutral_site=True)).to_csv(fixtures, index=False)
    pd.DataFrame([{"stage": "group", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0}]).to_csv(known, index=False)
    config.write_text(
        f"""
inputs:
  match_features: {matches.as_posix()}
  fixture_prediction_input: {fixtures.as_posix()}
training_universe:
  enabled: false
models:
  regularized_poisson_strength:
    enabled: true
    model_variant: regularized_poisson_v1
    max_iter: 5
    covariate_allowlist: []
""",
        encoding="utf-8",
    )
    service = PredictionService.load_from_config(config)
    scenario = scenario_from_config({"simulation": {"n_sims": 2, "score_rate_temperature": 1.0}})

    result = service.simulate_from_results(load_known_results(known, service.fixtures), scenario)

    assert not result.stage_rates.empty
    assert not result.locked_results.empty
    assert not (
        result.remaining_fixture_predictions["team_a"].eq("A")
        & result.remaining_fixture_predictions["team_b"].eq("B")
    ).any()


def test_scenario_output_json_includes_public_keys(tmp_path: Path) -> None:
    result = _run_known(_known_group_results(_full_fixtures()))
    from wc26.app.scenario_state import SimulationResult

    wrapped = SimulationResult(
        stage_rates=result["stage_rates"],
        champion_rates=result["champion_rates"],
        fixture_predictions=result["fixture_predictions"],
        locked_results=result["locked_results"],
        remaining_fixture_predictions=result["remaining_fixture_predictions"],
        simulation_diagnostics=result["simulation_diagnostics"],
    )

    paths = write_scenario_outputs(wrapped, {"data_dir": tmp_path / "data", "tables_dir": tmp_path / "tables"})
    payload = json.loads(compact_json(wrapped))

    assert paths["scenario_json"].exists()
    assert {"champion_rates", "stage_rates", "locked_results", "remaining_fixture_predictions"} <= set(payload)


def test_app_layer_does_not_use_forbidden_market_columns() -> None:
    app_files = list(Path("src/wc26/app").glob("*.py"))
    text = "\n".join(path.read_text(encoding="utf-8").lower() for path in app_files)

    assert "bookmaker" not in text
    assert "betting" not in text
    assert "market" not in text
    assert "implied" not in text
