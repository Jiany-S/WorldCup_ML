from __future__ import annotations

import pandas as pd

from wc26.data.training_universe import TrainingUniverseConfig, apply_training_universe, training_universe_summary


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2009-01-01", "team_a": "Argentina", "team_b": "Brazil", "goals_a": 1, "goals_b": 1, "competition": "Friendly"},
            {"date": "2024-01-01", "team_a": "Argentina", "team_b": "Brazil", "goals_a": 2, "goals_b": 0, "competition": "FIFA World Cup qualification"},
            {"date": "2024-02-01", "team_a": "Yorkshire", "team_b": "Cascadia", "goals_a": 4, "goals_b": 0, "competition": "CONIFA World Football Cup"},
            {"date": "2024-03-01", "team_a": "Isle of Man", "team_b": "Shetland", "goals_a": 3, "goals_b": 2, "competition": "Island Games"},
        ]
    )


def test_training_universe_excludes_non_fifa_and_low_relevance_rows() -> None:
    filtered, audit, team_audit = apply_training_universe(
        _matches(),
        TrainingUniverseConfig(enabled=True, min_match_date="2010-01-01", use_time_decay=False),
    )

    assert set(filtered["team_a"]) == {"Argentina"}
    excluded_reasons = ";".join(audit.loc[~audit["included"], "reason"].astype(str))
    assert "non_fifa_or_alternative_federation_team" in excluded_reasons
    assert "low_relevance_competition" in excluded_reasons
    assert "before_min_match_date" in excluded_reasons
    assert team_audit.loc[team_audit["team"].eq("Yorkshire"), "included_matches"].iloc[0] == 0


def test_training_universe_summary_reports_filter_counts() -> None:
    _, audit, team_audit = apply_training_universe(
        _matches(),
        {"enabled": True, "min_match_date": "2010-01-01", "use_time_decay": False},
    )

    summary = training_universe_summary(audit, team_audit)
    values = dict(zip(summary["metric"], summary["value"]))

    assert values["rows_before_filtering"] == 4
    assert values["rows_after_filtering"] == 1
    assert values["rows_filtered"] == 3


def test_time_decay_gives_newer_matches_higher_weight() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2020-01-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0, "competition": "Friendly"},
            {"date": "2024-01-01", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0, "competition": "Friendly"},
        ]
    )

    filtered, _, _ = apply_training_universe(
        matches,
        TrainingUniverseConfig(enabled=True, use_time_decay=True, half_life_days=365, exclude_non_fifa_teams=False, exclude_low_relevance_competitions=False),
    )

    assert filtered.sort_values("date")["sample_weight"].iloc[1] > filtered.sort_values("date")["sample_weight"].iloc[0]
