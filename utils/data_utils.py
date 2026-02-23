from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "date",
    "home_team",
    "away_team",
    "home_goals",
    "away_goals",
    "xg_home",
    "xg_away",
    "fifa_rank_home",
    "fifa_rank_away",
    "neutral",
]


def standardize_team_names(df: pd.DataFrame, home_col: str = "home_team", away_col: str = "away_team") -> pd.DataFrame:
    mapping = {
        "USA": "United States",
        "Korea Republic": "South Korea",
        "IR Iran": "Iran",
        "Cote d'Ivoire": "Ivory Coast",
    }
    out = df.copy()
    out[home_col] = out[home_col].astype(str).str.strip().replace(mapping)
    out[away_col] = out[away_col].astype(str).str.strip().replace(mapping)
    return out


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values("date").reset_index(drop=True)
    out["neutral"] = out["neutral"].astype(int)

    base_h = float(out["xg_home"].mean())
    base_a = float(out["xg_away"].mean())
    history: dict[str, list[float]] = {}
    xg_form_home = []
    xg_form_away = []

    for r in out.itertuples():
        h_hist = history.get(r.home_team, [])
        a_hist = history.get(r.away_team, [])
        xg_form_home.append(float(np.mean(h_hist[-5:])) if h_hist else base_h)
        xg_form_away.append(float(np.mean(a_hist[-5:])) if a_hist else base_a)
        history.setdefault(r.home_team, []).append(float(r.xg_home))
        history.setdefault(r.away_team, []).append(float(r.xg_away))

    out["xg_form_home"] = xg_form_home
    out["xg_form_away"] = xg_form_away
    out["xg_diff"] = out["xg_home"] - out["xg_away"]
    out["rank_diff"] = out["fifa_rank_away"] - out["fifa_rank_home"]
    day0 = out["date"].min()
    out["days_from_start"] = (out["date"] - day0).dt.days.astype(float)
    return out


def validate_match_df(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    assert not missing, f"Missing columns: {missing}"
    assert len(df) > 0, "Dataset is empty"
    assert df[["home_team", "away_team"]].isna().sum().sum() == 0, "NaN team values found"
    assert (df["home_team"] != df["away_team"]).all(), "Invalid matches with same team"
    assert pd.to_datetime(df["date"], errors="coerce").notna().all(), "Invalid date values"
    for c in ["home_goals", "away_goals", "xg_home", "xg_away"]:
        assert (df[c] >= 0).all(), f"Negative values in {c}"


def make_model_matrices(df: pd.DataFrame) -> dict:
    teams = sorted(pd.unique(pd.concat([df["home_team"], df["away_team"]], axis=0)))
    t2i = {t: i for i, t in enumerate(teams)}

    home_idx = df["home_team"].map(t2i).astype(int).values
    away_idx = df["away_team"].map(t2i).astype(int).values
    xg_form_diff = (df["xg_form_home"] - df["xg_form_away"]).astype(float).values
    rank_diff = df["rank_diff"].astype(float).values

    xg_scale = np.std(xg_form_diff) if np.std(xg_form_diff) > 0 else 1.0
    rank_scale = np.std(rank_diff) if np.std(rank_diff) > 0 else 1.0
    max_day = float(df["days_from_start"].max())
    time_norm = (df["days_from_start"].values / max_day) if max_day > 0 else np.zeros(len(df))

    return {
        "teams": teams,
        "n_teams": len(teams),
        "n_matches": len(df),
        "home_idx": home_idx,
        "away_idx": away_idx,
        "home_goals": df["home_goals"].astype(int).values,
        "away_goals": df["away_goals"].astype(int).values,
        "neutral": df["neutral"].astype(int).values,
        "xg_form_diff": xg_form_diff / xg_scale,
        "rank_diff": rank_diff / rank_scale,
        "time_norm": time_norm.astype(float),
    }
