"""Design checks for the fixed 90-minute benchmark."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import check_grad
from scipy.sparse import csr_matrix

from wc26.evaluation.research import block_interval, evaluate_fold, join_cohort, predict_all, summaries
from wc26.models import research
from wc26.models.research import FEATURES, MODELS, elo_objective, forecast, poisson_objective


def _data():
    rows = []
    for year in range(2019, 2026):
        for i, (a, b, ga, gb) in enumerate([("A", "B", 2, 0), ("B", "C", 1, 1), ("C", "A", 0, 1),
                                            ("D", "C", 0, 2), ("A", "D", 1, 1), ("B", "D", 2, 1)]):
            date = pd.Timestamp(year, 6 + i, 1)
            rows.append(dict(match_id=f"{year}-{i}", date=date, team_a=a, team_b=b, goals_a=ga, goals_b=gb,
                             competition="cup", neutral_site=i % 2 == 0, venue_sign=i % 2,
                             rating_diff=25 * (ord(b) - ord(a)), rating_rank_diff=ord(a) - ord(b),
                             window="history" if year < 2023 else f"{year}-06-01", eligible=True))
    return pd.DataFrame(rows)


@pytest.mark.parametrize("model", MODELS)
def test_no_outer_response_changes_its_forecast_or_temperature(model):
    data = _data()
    start, end = "2023-06-01", "2024-06-01"
    original, fits = evaluate_fold(data, start, end, model)
    data.loc[data.date >= start, "goals_a"] = 8
    modified, new_fits = evaluate_fold(data, start, end, model)
    assert fits == new_fits
    assert fits[0]["train_end"] < "2022-06-01" and fits[1]["train_end"] < start
    assert original.date.min() == pd.Timestamp(start) and original.date.max() < pd.Timestamp(end)
    assert not original.log_loss.equals(modified.log_loss)
    for name in ("temperature", "p_team_a_win", "p_draw", "p_team_b_win", "lambda_a", "lambda_b"):
        pd.testing.assert_series_equal(original[name], modified[name])


@pytest.mark.parametrize("model", MODELS)
def test_reversing_teams_and_signed_venue_reverses_predictions(model):
    train = _data()
    test = pd.DataFrame([["A", "B", 100, -20, 0], ["B", "A", -100, 20, 0],
                         ["C", "A", -75, 8, 1], ["A", "C", 75, -8, -1],
                         ["A", "new", np.nan, np.nan, 1]], columns=FEATURES)
    p, rates, _ = forecast(model, train, test, pd.Timestamp("2026-01-01"))
    np.testing.assert_allclose(p[[0, 2]], p[[1, 3], ::-1], atol=1e-12, rtol=0)
    np.testing.assert_allclose(rates[[0, 2]], rates[[1, 3], ::-1], atol=1e-12, rtol=0)
    venue, _, _ = forecast("venue", train, test, pd.Timestamp("2026-01-01"))
    np.testing.assert_allclose(p[-1], venue[-1])
    with pytest.raises(ValueError, match="approved"):
        forecast(model, train, test.assign(goals_a=6), pd.Timestamp("2026-01-01"))


def test_gradients_and_failure_handling(monkeypatch):
    rng = np.random.default_rng(2026)
    for fn, params, x, extra in [
        (elo_objective, np.array([.7, .2, -.5]), rng.normal(size=(6, 2)), ()),
        (poisson_objective, np.array([.2, .4, .1]), csr_matrix(rng.normal(size=(6, 3))), (np.array([0, 20, 80]),)),
    ]:
        args = (x, np.arange(6) % 3, np.linspace(.4, 1., 6), *extra)
        error = check_grad(lambda p: fn(p, *args)[0], lambda p: fn(p, *args)[1], params)
        assert error < 1e-5
    monkeypatch.setattr(research, "minimize", lambda *a, **kw: SimpleNamespace(
        success=False, fun=1., jac=np.zeros(3), message="failed test fit"))
    with pytest.raises(RuntimeError, match="failed test fit"):
        forecast("elo", _data(), _data()[list(FEATURES)], pd.Timestamp("2026-01-01"))


def test_full_ledger_pairs_once_and_fails_on_wrong_side_or_id():
    data = _data()
    keys = ["match_id", "date", "team_a", "team_b", "competition"]
    labels = data[keys + ["eligible", "window", "goals_a", "goals_b"]]
    inputs = data[keys + ["rating_diff", "rating_rank_diff", "neutral_site"]]
    joined = join_cohort(labels, inputs.sample(frac=1, random_state=42))
    ledger, fits = predict_all(joined)
    assert len(fits) == 36
    assert len(ledger) == 18 * len(MODELS)
    assert not ledger.duplicated(["match_id", "model"]).any()
    for changed in (inputs.iloc[:-1], inputs.assign(team_a="invalid"), pd.concat([inputs, inputs.iloc[:1]])):
        with pytest.raises(ValueError):
            join_cohort(labels, changed)
    with pytest.raises(ValueError, match="Pairing"):
        summaries(ledger.iloc[1:])


def test_paired_blocks_preserve_identical_deltas():
    dates = pd.Series(pd.date_range("2023-06-01", periods=36, freq="MS"))
    for months in (1, 3, 6):
        low, high = block_interval(dates, np.full(36, -.003), months)
        np.testing.assert_allclose([low, high], [-.003, -.003])
