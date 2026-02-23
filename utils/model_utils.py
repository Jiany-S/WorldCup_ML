from __future__ import annotations

import numpy as np
import pandas as pd
import pymc as pm


def build_bayesian_model(model_data: dict) -> pm.Model:
    coords = {"team": model_data["teams"], "match": np.arange(model_data["n_matches"])}

    with pm.Model(coords=coords) as model:
        home_idx = pm.Data("home_idx", model_data["home_idx"], dims="match")
        away_idx = pm.Data("away_idx", model_data["away_idx"], dims="match")
        neutral = pm.Data("neutral", model_data["neutral"], dims="match")
        xg_form_diff = pm.Data("xg_form_diff", model_data["xg_form_diff"], dims="match")
        rank_diff = pm.Data("rank_diff", model_data["rank_diff"], dims="match")
        time_norm = pm.Data("time_norm", model_data["time_norm"], dims="match")

        attack_raw = pm.Normal("attack_raw", mu=0.0, sigma=1.0, dims="team")
        defense_raw = pm.Normal("defense_raw", mu=0.0, sigma=1.0, dims="team")
        attack = pm.Deterministic("attack", attack_raw - pm.math.mean(attack_raw), dims="team")
        defense = pm.Deterministic("defense", defense_raw - pm.math.mean(defense_raw), dims="team")

        attack_drift = pm.Normal("attack_drift", mu=0.0, sigma=0.2, dims="team")
        defense_drift = pm.Normal("defense_drift", mu=0.0, sigma=0.2, dims="team")

        intercept = pm.Normal("intercept", mu=np.log(1.2), sigma=0.5)
        home_adv = pm.Normal("home_adv", mu=0.0, sigma=0.3)
        beta_xg = pm.Normal("beta_xg", mu=0.0, sigma=0.5)
        beta_rank = pm.Normal("beta_rank", mu=0.0, sigma=0.5)

        att_home_t = attack[home_idx] + attack_drift[home_idx] * time_norm
        def_home_t = defense[home_idx] + defense_drift[home_idx] * time_norm
        att_away_t = attack[away_idx] + attack_drift[away_idx] * time_norm
        def_away_t = defense[away_idx] + defense_drift[away_idx] * time_norm

        venue_effect = home_adv * (1 - neutral)

        log_lambda_home = intercept + venue_effect + att_home_t - def_away_t + beta_xg * xg_form_diff + beta_rank * rank_diff
        log_lambda_away = intercept + att_away_t - def_home_t - beta_xg * xg_form_diff - beta_rank * rank_diff

        pm.Poisson("home_goals", mu=pm.math.exp(log_lambda_home), observed=model_data["home_goals"], dims="match")
        pm.Poisson("away_goals", mu=pm.math.exp(log_lambda_away), observed=model_data["away_goals"], dims="match")

    return model


def fit_bayesian_model(
    model: pm.Model,
    draws: int = 300,
    tune: int = 300,
    chains: int = 2,
    cores: int = 1,
    target_accept: float = 0.9,
    random_seed: int = 42,
):
    with model:
        idata = pm.sample(
            draws=draws,
            tune=tune,
            chains=chains,
            cores=cores,
            target_accept=target_accept,
            random_seed=random_seed,
            progressbar=True,
            compute_convergence_checks=False,
        )
        ppc = pm.sample_posterior_predictive(idata, var_names=["home_goals", "away_goals"], random_seed=random_seed)
        idata.extend(ppc)
    return idata


def extract_team_strengths(idata, teams: list[str]) -> pd.DataFrame:
    attack_mean = idata.posterior["attack"].mean(dim=("chain", "draw")).values
    defense_mean = idata.posterior["defense"].mean(dim=("chain", "draw")).values
    out = pd.DataFrame({"team": teams, "attack_mean": attack_mean, "defense_mean": defense_mean})
    out["net_strength"] = out["attack_mean"] - out["defense_mean"]
    return out.sort_values("net_strength", ascending=False).reset_index(drop=True)


def scalar_posterior_mean(idata, var_name: str) -> float:
    return float(idata.posterior[var_name].mean().values)
