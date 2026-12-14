"""Paired, expanding-window benchmark on the audited regulation-time cohort."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import gammaln, softmax

from wc26.evaluation.metrics import PROBABILITY_COLUMNS, validate_probability_columns
from wc26.evaluation.regulation import WINDOWS, scoring_window
from wc26.models.research import FEATURES, MODELS, forecast, outcome


def join_cohort(labels, predictors):
    """Check ID, side and date alignment before any response can reach a fit."""
    keys = ["match_id", "date", "competition", "team_a", "team_b"]
    if any(frame[keys].isna().any().any() or not frame.match_id.is_unique for frame in (labels, predictors)):
        raise ValueError("Missing key or duplicate match ID")
    cols = ["neutral_site", "rating_diff", "rating_rank_diff"]
    data = labels.merge(predictors[keys + cols], on=keys, validate="1:1")
    if not len(labels) == len(predictors) == len(data):
        raise ValueError("The label and predictor populations differ")
    data["date"] = pd.to_datetime(data.date)
    if not scoring_window(data.date).equals(data.window):
        raise ValueError("Invalid window assignment")
    if data.neutral_site.dtype != bool or data.eligible.dtype != bool:
        raise ValueError("Invalid venue or eligibility flags")
    data = data[data.eligible].copy()
    goals = data[["goals_a", "goals_b"]].to_numpy()
    if not np.isfinite(goals).all() or (goals < 0).any() or (goals != np.floor(goals)).any():
        raise ValueError("Invalid eligible regulation targets")
    data["venue_sign"] = (~data.neutral_site).astype(int)
    return data.sort_values("date", kind="stable").reset_index(drop=True)


def _temperature(probs, temperature):
    return softmax(np.log(np.maximum(probs, 1e-12)) / temperature, axis=1)


def _loss(probs, y):
    return -np.log(np.maximum(probs[np.arange(len(y)), y], 1e-12))


def _predict(model, train, test, cutoff):
    raw, rates, fit = forecast(model, train[["date", *FEATURES, "goals_a", "goals_b"]],
                               test[list(FEATURES)], cutoff)
    validate_probability_columns(pd.DataFrame(raw, columns=PROBABILITY_COLUMNS))
    fit.update(model=model, fit_before=cutoff.date().isoformat(), train_rows=len(train),
               train_end=train.date.max().date().isoformat(), predicted_rows=len(test))
    return raw, rates, fit


def evaluate_fold(data, start, end, model):
    """Generate prior-year calibration predictions, refit and score one bounded fold."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    previous = start - pd.DateOffset(years=1)
    train = data[data.date < start]
    calibration = train[train.date >= previous]
    test = data[(data.date >= start) & (data.date < end)]
    prior, _, prior_fit = _predict(model, train[train.date < previous], calibration, previous)
    actual = outcome(calibration)
    opt = minimize_scalar(lambda t: _loss(_temperature(prior, t), actual).mean(),
                          bounds=(.5, 2.), method="bounded")
    if not opt.success or not np.isfinite(opt.fun):
        raise RuntimeError("Temperature fit failed")
    raw, rates, outer_fit = _predict(model, train, test, start)
    outer_fit.update(temperature=opt.x, calibration_rows=len(calibration))
    prior_fit.update(purpose="calibration")
    outer_fit.update(purpose="evaluation")
    ledger = test[["match_id", "date", "window", "team_a", "team_b", "competition", "neutral_site",
                   "goals_a", "goals_b"]].copy()
    ledger["model"] = model
    ledger["temperature"] = opt.x
    ledger["fallback"] = test[["rating_diff", "rating_rank_diff"]].isna().any(axis=1)
    counts = pd.concat([train.team_a, train.team_b]).value_counts()
    ledger["thin_history"] = (test.team_a.map(counts).fillna(0).lt(10) | test.team_b.map(counts).fillna(0).lt(10))
    y = outcome(test)
    ledger["outcome_index"] = y
    ledger[["lambda_a", "lambda_b"]] = rates
    goals = test[["goals_a", "goals_b"]].to_numpy()
    ledger["exact_score_loss"] = (rates - goals * np.log(rates) + gammaln(goals + 1)).sum(axis=1)
    for prefix, p in (("raw_", raw), ("", _temperature(raw, opt.x))):
        ledger[[prefix + key for key in PROBABILITY_COLUMNS]] = p
        diff = p - np.eye(3)[y]
        ledger[prefix + "log_loss"] = _loss(p, y)
        ledger[prefix + "brier"] = (diff ** 2).sum(axis=1)
        ledger[prefix + "rps"] = (diff.cumsum(axis=1)[:, :2] ** 2).mean(axis=1)
    validate_probability_columns(ledger)
    return ledger, [prior_fit, outer_fit]


def predict_all(data):
    """Run all fixed variants on the same IDs exactly once, without model selection."""
    rows, fits = [], []
    for start, end in zip(WINDOWS, (*WINDOWS[1:], "2026-06-11"), strict=True):
        for model in MODELS:
            frame, diagnostics = evaluate_fold(data, start, end, model)
            fits.extend(diagnostics)
            rows.append(frame)
    ledger = pd.concat(rows, ignore_index=True)
    expected = set(data.loc[data.window != "history", "match_id"])
    for model in MODELS:
        ids = ledger.loc[ledger.model.eq(model), "match_id"]
        if not ids.is_unique or set(ids) != expected:
            raise ValueError(f"Unequal evaluation population for {model}")
    return ledger, pd.DataFrame(fits)


def block_interval(dates, differences, length, draws=5000):
    """Resample contiguous calendar months, preserving all within-month pairs."""
    calendar = pd.period_range("2023-06", "2026-06", freq="M")
    months = calendar.get_indexer(dates.dt.to_period("M"))
    if (months < 0).any() or not np.isfinite(differences).all():
        raise ValueError("Invalid month or nonfinite paired difference")
    total = np.bincount(months, weights=differences, minlength=len(calendar))
    count = np.bincount(months, minlength=len(calendar))
    rng = np.random.default_rng(1729)
    starts = rng.integers(len(calendar), size=(draws, (len(calendar) + length - 1) // length))
    blocks = (starts[:, :, None] + np.arange(length)) % len(calendar)
    indices = blocks.reshape(draws, -1)[:, :len(calendar)]
    n = count[indices].sum(axis=1)
    if not (n > 0).all():
        raise ValueError("Empty bootstrap sample")
    return np.quantile(total[indices].sum(axis=1) / n, [.025, .975])


def summaries(ledger):
    """Pool per-match scores, report reliability and stress the matched comparison."""
    pooled = pd.concat([ledger, ledger.assign(window="pooled")], ignore_index=True)
    scores = pooled.groupby(["model", "window"]).agg(
        matches=("match_id", "size"), fallback=("fallback", "sum"), log_loss=("log_loss", "mean"),
        brier=("brier", "mean"), rps=("rps", "mean"), exact_score_loss=("exact_score_loss", "mean"),
        raw_log_loss=("raw_log_loss", "mean"), raw_brier=("raw_brier", "mean"), raw_rps=("raw_rps", "mean"),
    ).reset_index()
    reliability = []
    for i, name in enumerate(PROBABILITY_COLUMNS):
        bins = np.minimum((ledger[name] * 10).astype(int), 9)
        groups = ledger.assign(bin=bins, observed=ledger.outcome_index.eq(i)).groupby(["model", "bin"])
        table = groups.agg(n=(name, "size"), prediction=(name, "mean"), frequency=("observed", "mean"))
        reliability.append(table.reset_index().assign(outcome=name))
    intervals, stress = [], []
    comparisons = [(m, "elo") for m in MODELS if m != "elo"] + [("poisson_team_elo", "poisson_elo")]
    for model, benchmark in comparisons:
        a = ledger[ledger.model.eq(model)].sort_values("match_id").reset_index(drop=True)
        b = ledger[ledger.model.eq(benchmark)].sort_values("match_id").reset_index(drop=True)
        keys = ["match_id", "date", "team_a", "team_b", "goals_a", "goals_b", "window"]
        if not a[keys].equals(b[keys]) or not a.match_id.is_unique:
            raise ValueError("Pairing mismatch")
        delta = a.log_loss - b.log_loss
        for length in (1, 3, 6):
            low, high = block_interval(a.date, delta, length)
            intervals.append(dict(model=model, reference=benchmark, months=length, difference=delta.mean(),
                                  lower=low, upper=high, draws=5000, seed=1729))
        masks = {"neutral": a.neutral_site, "host": ~a.neutral_site, "thin": a.thin_history,
                 "established": ~a.thin_history, "complete": ~a.fallback & ~b.fallback}
        for team in sorted(set(a.team_a) | set(a.team_b)):
            masks["omit_team_" + team] = ~a.team_a.eq(team) & ~a.team_b.eq(team)
        for comp in sorted(a.competition.unique()):
            masks["omit_competition_" + comp] = a.competition.ne(comp)
        for key, mask in masks.items():
            stress.append(dict(model=model, reference=benchmark, subset=key, n=int(mask.sum()),
                               difference=delta[mask].mean()))
    return {"scores": scores, "reliability": pd.concat(reliability, ignore_index=True),
            "intervals": pd.DataFrame(intervals), "sensitivity": pd.DataFrame(stress)}
