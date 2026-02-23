from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple


def _strength_map(strength_df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    return strength_df.set_index("team")[["attack_mean", "defense_mean"]].to_dict(orient="index")


def expected_goals(home_team: str, away_team: str, strength_map: Dict[str, Dict[str, float]], intercept: float, home_adv: float = 0.0, neutral: bool = True) -> Tuple[float, float]:
    h = strength_map[home_team]
    a = strength_map[away_team]
    venue = 0.0 if neutral else home_adv
    lam_h = np.exp(intercept + venue + h["attack_mean"] - a["defense_mean"])
    lam_a = np.exp(intercept + a["attack_mean"] - h["defense_mean"])
    return float(np.clip(lam_h, 0.05, 5.0)), float(np.clip(lam_a, 0.05, 5.0))


def simulate_group_stage(teams: List[str], strength_map: Dict[str, Dict[str, float]], intercept: float, home_adv: float, rng: np.random.Generator) -> pd.DataFrame:
    table = {t: {"team": t, "pts": 0, "gf": 0, "ga": 0, "gd": 0} for t in teams}
    fixtures = [(0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2)]

    for i, j in fixtures:
        h, a = teams[i], teams[j]
        lam_h, lam_a = expected_goals(h, a, strength_map, intercept, home_adv=home_adv, neutral=True)
        gh, ga = int(rng.poisson(lam_h)), int(rng.poisson(lam_a))

        table[h]["gf"] += gh
        table[h]["ga"] += ga
        table[a]["gf"] += ga
        table[a]["ga"] += gh

        if gh > ga:
            table[h]["pts"] += 3
        elif ga > gh:
            table[a]["pts"] += 3
        else:
            table[h]["pts"] += 1
            table[a]["pts"] += 1

    df = pd.DataFrame(table.values())
    df["gd"] = df["gf"] - df["ga"]
    df["rand"] = rng.random(len(df))
    return df.sort_values(["pts", "gd", "gf", "rand"], ascending=False).drop(columns=["rand"]).reset_index(drop=True)


def simulate_knockout_match(team_a: str, team_b: str, strength_map: Dict[str, Dict[str, float]], intercept: float, home_adv: float, rng: np.random.Generator):
    lam_a, lam_b = expected_goals(team_a, team_b, strength_map, intercept, home_adv=home_adv, neutral=True)
    ga, gb = int(rng.poisson(lam_a)), int(rng.poisson(lam_b))

    if ga == gb:
        ga += int(rng.poisson(max(0.03, lam_a * 0.33)))
        gb += int(rng.poisson(max(0.03, lam_b * 0.33)))
    if ga == gb:
        pa = 1.0 / (1.0 + np.exp(-(lam_a - lam_b)))
        return team_a if rng.random() < pa else team_b
    return team_a if ga > gb else team_b


def simulate_world_cup_2026(groups: Dict[str, List[str]], strength_df: pd.DataFrame, intercept: float, home_adv: float = 0.0, n_sims: int = 300, seed: int = 42):
    rng = np.random.default_rng(seed)
    smap = _strength_map(strength_df)
    teams = sorted({t for v in groups.values() for t in v})
    winner_counts = {t: 0 for t in teams}

    for _ in range(n_sims):
        qualified = []
        thirds = []

        for g, gteams in groups.items():
            table = simulate_group_stage(gteams, smap, intercept, home_adv, rng)
            qualified.extend(table.head(2)["team"].tolist())
            third = table.iloc[2]
            thirds.append({"group": g, "team": third["team"], "pts": third["pts"], "gd": third["gd"], "gf": third["gf"]})

        best_thirds = (
            pd.DataFrame(thirds)
            .sort_values(["pts", "gd", "gf"], ascending=False)
            .head(8)["team"]
            .tolist()
        )
        qualified.extend(best_thirds)

        round_teams = qualified
        while len(round_teams) > 1:
            rng.shuffle(round_teams)
            winners = []
            for i in range(0, len(round_teams), 2):
                winners.append(simulate_knockout_match(round_teams[i], round_teams[i + 1], smap, intercept, home_adv, rng))
            round_teams = winners

        winner_counts[round_teams[0]] += 1

    winners_df = pd.DataFrame({"team": list(winner_counts.keys()), "winner_prob": [v / n_sims for v in winner_counts.values()]})
    return winners_df.sort_values("winner_prob", ascending=False).reset_index(drop=True)
