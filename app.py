"""Streamlit entrypoint for World Cup scenario predictions."""

from __future__ import annotations

from io import StringIO

import pandas as pd

from wc26.app.prediction_service import PredictionService
from wc26.app.serialization import compact_json, load_known_results
from wc26.app.scenario_state import TournamentScenario


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="World Cup Prediction Engine", layout="wide")
    config_path = st.sidebar.text_input("Model config", "configs/final_pipeline_report_regularized_poisson_fast.yaml")
    n_sims = st.sidebar.number_input("Simulations", min_value=100, max_value=50000, value=1000, step=100)
    temperature = st.sidebar.number_input("Score-rate temperature", min_value=0.25, max_value=5.0, value=1.25, step=0.05)
    seed = st.sidebar.number_input("Random seed", min_value=0, max_value=999999, value=42, step=1)
    alpha = st.sidebar.slider("Penalty strength", min_value=0.0, max_value=1.0, value=0.15, step=0.01)
    uploaded = st.sidebar.file_uploader("Known results CSV", type=["csv"])

    @st.cache_resource
    def load_service(path: str) -> PredictionService:
        return PredictionService.load_from_config(path)

    service = load_service(config_path)
    scenario = TournamentScenario(
        n_sims=int(n_sims),
        random_seed=int(seed),
        score_rate_temperature=float(temperature),
        penalty_strength_alpha=float(alpha),
    )
    if uploaded is not None:
        known = pd.read_csv(uploaded)
    else:
        known = load_known_results(None, service.fixtures)
    result = service.simulate_from_results(known, scenario) if not known.empty else service.simulate_tournament(scenario)

    st.title("World Cup Prediction Engine")
    tab_champions, tab_stages, tab_fixtures, tab_locked, tab_export = st.tabs(
        ["Champions", "Stages", "Fixtures", "Locked", "Export"]
    )
    with tab_champions:
        st.dataframe(result.champion_rates, use_container_width=True)
    with tab_stages:
        columns = ["team", "reach_semi_final_rate", "reach_final_rate", "champion_rate"]
        st.dataframe(result.stage_rates[[col for col in columns if col in result.stage_rates.columns]], use_container_width=True)
    with tab_fixtures:
        st.dataframe(result.remaining_fixture_predictions, use_container_width=True)
    with tab_locked:
        st.dataframe(result.locked_results, use_container_width=True)
        st.dataframe(result.simulation_diagnostics, use_container_width=True)
    with tab_export:
        st.download_button("Scenario JSON", compact_json(result), file_name="scenario_output.json", mime="application/json")
        csv_buffer = StringIO()
        result.champion_rates.to_csv(csv_buffer, index=False)
        st.download_button("Champion CSV", csv_buffer.getvalue(), file_name="champion_rates.csv", mime="text/csv")


if __name__ == "__main__":
    main()
