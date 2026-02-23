from pathlib import Path
import numpy as np
import pandas as pd

from utils import data_utils


def test_feature_engineering_and_validation():
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=6, freq="7D"),
            "home_team": ["A", "B", "C", "A", "B", "C"],
            "away_team": ["B", "C", "A", "C", "A", "B"],
            "home_goals": [1, 2, 0, 1, 3, 1],
            "away_goals": [0, 1, 1, 1, 1, 2],
            "xg_home": [1.2, 1.6, 0.8, 1.1, 2.0, 1.2],
            "xg_away": [0.6, 1.1, 1.0, 1.0, 0.9, 1.4],
            "fifa_rank_home": [10, 20, 30, 10, 20, 30],
            "fifa_rank_away": [20, 30, 10, 30, 10, 20],
            "neutral": [0, 1, 1, 0, 1, 1],
        }
    )

    out = data_utils.engineer_features(df)
    data_utils.validate_match_df(out)

    assert out["xg_form_home"].notna().all()
    assert out["rank_diff"].dtype.kind in "if"
