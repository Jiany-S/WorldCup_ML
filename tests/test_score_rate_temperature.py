from __future__ import annotations

from wc26.models.score_rate_temperature import ScoreRateTemperatureModel, temper_score_rates


def test_temper_score_rates_preserves_total_and_shrinks_edge() -> None:
    lambda_a, lambda_b = temper_score_rates(3.0, 0.75, temperature=2.0)

    assert abs((lambda_a + lambda_b) - 3.75) < 1e-9
    assert lambda_a > lambda_b
    assert lambda_a / lambda_b < 3.0 / 0.75


def test_score_rate_temperature_wrapper_returns_tempered_probs() -> None:
    class Model:
        max_goals = 10

        def predict_score_rates(self, team_a: str, team_b: str, neutral_site: bool = False, context=None) -> tuple[float, float]:
            return 3.0, 0.75

    wrapped = ScoreRateTemperatureModel(Model(), temperature=2.0)
    lambda_a, lambda_b = wrapped.predict_score_rates("A", "B")
    probs = wrapped.predict_match_outcome_probs("A", "B")

    assert lambda_a > lambda_b
    assert abs(sum(probs.values()) - 1.0) < 1e-6
    assert probs["team_a_win"] > probs["team_b_win"]
