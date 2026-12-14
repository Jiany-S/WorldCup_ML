"""Fixed, symmetric comparators for the regulation-time experiment."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.sparse import csr_matrix, hstack
from scipy.special import gammaln, log_softmax, softmax


MODELS = ("venue", "elo", "poisson_elo", "poisson_team", "poisson_team_elo", "poisson_team_elo_rank")
FEATURES = ("team_a", "team_b", "rating_diff", "rating_rank_diff", "venue_sign")


def outcome(frame: pd.DataFrame) -> np.ndarray:
    """Encode regulation win, draw, loss in that order."""
    return 1 - np.sign(frame.goals_a.to_numpy() - frame.goals_b.to_numpy()).astype(int)


def _logits(x, params):
    z = x @ params[:2]
    return np.column_stack((z, np.full(len(z), params[2]), -z))


def elo_objective(params, x, y, w):
    """Weighted multinomial negative log likelihood and analytic gradient."""
    logp = log_softmax(_logits(x, params), axis=1)
    residual = (np.exp(logp) - np.eye(3)[y]) * w[:, None]
    loss = -(w @ logp[np.arange(len(y)), y]) + .5 * (params[:2] @ params[:2])
    grad = x.T @ (residual[:, 0] - residual[:, 2]) + params[:2]
    return loss, np.r_[grad, residual[:, 1].sum()]


def poisson_objective(params, x, y, w, penalty):
    """Penalized independent Poisson log likelihood, omitting constants."""
    eta = x @ params
    mu = np.exp(eta)
    loss = w @ (mu - y * eta) + .5 * (penalty @ (params ** 2))
    return loss, x.T @ (w * (mu - y)) + penalty * params


def _fit(objective, n, *args):
    result = minimize(objective, np.zeros(n), args=args, jac=True, method="L-BFGS-B",
                      options={"maxiter": 500, "ftol": 1e-13, "gtol": 1e-7})
    norm = float(np.linalg.norm(result.jac, ord=np.inf))
    if not result.success or not np.isfinite(result.fun) or not norm < 1e-3:
        raise RuntimeError(f"Fit failed: {result.message}, max gradient {norm}")
    return result.x, dict(iterations=int(result.nit), max_gradient=norm, objective=float(result.fun))


def _poisson_design(frame, model, teams, scales):
    # First n rows score for A, next n score for B.
    venue = frame.venue_sign.to_numpy()
    columns = [np.ones(2 * len(frame)), np.r_[venue > 0, venue < 0]]
    penalties = [0., 20.]
    for key, scale in scales.items():
        values = frame[key].to_numpy() / scale
        columns.append(np.r_[values, -values])
        penalties.append(72.)
    x = csr_matrix(np.column_stack(columns))
    if "team" in model:
        ids = teams.get_indexer(pd.concat([frame.team_a, frame.team_b]))
        seen = np.flatnonzero(ids >= 0)
        attack = csr_matrix((np.ones(len(seen)), (seen, ids[seen])), shape=(len(ids), len(teams)))
        opposite = np.roll(np.arange(len(ids)), len(frame))
        x = hstack([x, attack, -attack[opposite]], format="csr")
        penalties.extend([80.] * (2 * len(teams)))
    return x, np.asarray(penalties)


def _score_grid(rates):
    goals = np.arange(51)
    pmf = np.exp(np.log(rates[:, :, None]) * goals - rates[:, :, None] - gammaln(goals + 1))
    a, b = pmf[:, 0], pmf[:, 1]
    draw = (a * b).sum(axis=1)
    win = (a * (b.cumsum(axis=1) - b)).sum(axis=1)
    loss = (b * (a.cumsum(axis=1) - a)).sum(axis=1)
    probs = np.column_stack([win, draw, loss])
    mass = probs.sum(axis=1, keepdims=True)
    error = float(np.max(np.abs(1 - mass)))
    if not error < 1e-10:
        raise ValueError("Poisson score grid omits material mass")
    return probs / mass, error


def _venue_probs(train, y, w, fixtures):
    out = np.empty((len(fixtures), 3))
    for neutral in (True, False):
        subset = train.venue_sign.eq(0).to_numpy() == neutral
        codes = np.where(train.venue_sign < 0, 2 - y, y)
        counts = 1. + np.bincount(codes[subset], weights=w[subset], minlength=3)
        if neutral:
            counts[0] = counts[2] = (counts[0] + counts[2]) / 2
        mask = fixtures.venue_sign.eq(0).to_numpy() == neutral
        out[mask] = counts / counts.sum()
    away = fixtures.venue_sign.lt(0).to_numpy()
    out[away] = out[away, ::-1]
    return out


def forecast(model: str, train: pd.DataFrame, fixtures: pd.DataFrame, cutoff: pd.Timestamp):
    """Fit on prior responses only. Pass only pre-match columns for inference."""
    if model not in MODELS or train.empty or fixtures.empty or not train.date.lt(cutoff).all():
        raise ValueError("Unknown model, empty fold or nonhistorical training row")
    if set(fixtures) != set(FEATURES):
        raise ValueError("Prediction frame must contain only the approved predictor columns")
    w = np.exp2(-(cutoff - train.date).dt.days.to_numpy() / 730.)
    fallback = _venue_probs(train, outcome(train), w, fixtures)
    cols = ["rating_diff", "rating_rank_diff"]
    missing = fixtures[cols].isna().any(axis=1).to_numpy()
    rates = np.full((len(fixtures), 2), np.nan)
    if model == "venue":
        return fallback, rates, {"method": "smoothed frequencies"}
    valid = ~train[cols].isna().any(axis=1).to_numpy()
    if not valid.any():
        raise ValueError("No training rating pairs")
    train, w = train.loc[valid], w[valid]
    test = fixtures.fillna({name: 0. for name in cols})
    if model == "elo":
        def design(frame):
            return np.column_stack([frame.rating_diff / 400., frame.venue_sign])

        params, diag = _fit(elo_objective, 3, design(train), outcome(train), w)
        probs = softmax(_logits(design(test), params), axis=1)
        diag.update(elo_slope=params[0], venue_slope=params[1], draw_intercept=params[2])
    else:
        teams = pd.Index(sorted(set(train.team_a) | set(train.team_b)))
        features = [name for token, name in zip(("elo", "rank"), cols) if token in model]
        scales = {name: np.sqrt(np.mean(train[name].to_numpy() ** 2)) or 1. for name in features}
        x, penalty = _poisson_design(train, model, teams, scales)
        targets = np.r_[train.goals_a.to_numpy(), train.goals_b.to_numpy()]
        params, diag = _fit(poisson_objective, x.shape[1], x, targets, np.tile(w, 2), penalty)
        design, _ = _poisson_design(test, model, teams, scales)
        rates = np.exp(design @ params).reshape(2, -1).T
        probs, error = _score_grid(rates)
        diag.update(intercept=params[0], home=params[1], grid_error=error)
        for idx, (key, scale) in enumerate(scales.items(), 2):
            diag[key + "_scale"] = scale
            diag[key + "_slope"] = params[idx]
    probs[missing] = fallback[missing]
    rates[missing] = np.nan
    return probs, rates, dict(method="L-BFGS-B", **diag)
