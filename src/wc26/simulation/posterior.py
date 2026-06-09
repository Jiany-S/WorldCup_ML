"""Posterior draw contracts for future Bayesian-aware simulation."""

from __future__ import annotations

from typing import Any

import pandas as pd

from wc26.simulation.outputs import simulation_diagnostics
from wc26.utils.ids import canonical_fixture_id


POSTERIOR_DRAW_COLUMNS = ["fixture_id", "draw_id", "lambda_a", "lambda_b"]


def validate_posterior_score_rate_draws(draws: pd.DataFrame) -> pd.DataFrame:
    """Validate posterior score-rate draw tables without running Bayesian inference."""
    missing = set(POSTERIOR_DRAW_COLUMNS) - set(draws.columns)
    if missing:
        raise ValueError(f"Missing posterior draw columns: {sorted(missing)}")
    if draws.empty:
        raise ValueError("Posterior score-rate draw table must not be empty")
    out = draws.copy()
    out["lambda_a"] = pd.to_numeric(out["lambda_a"], errors="raise")
    out["lambda_b"] = pd.to_numeric(out["lambda_b"], errors="raise")
    if ((out["lambda_a"] <= 0) | (out["lambda_b"] <= 0)).any():
        raise ValueError("Posterior score-rate lambdas must be positive")
    return out[POSTERIOR_DRAW_COLUMNS].sort_values(["fixture_id", "draw_id"]).reset_index(drop=True)


def ensure_fixture_ids(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Return fixtures with stable fixture IDs when missing."""
    required = {"team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns for fixture IDs: {sorted(missing)}")
    out = fixtures.copy()
    if "fixture_id" not in out.columns:
        out["fixture_id"] = None
    out["fixture_id"] = [
        fixture_id
        if fixture_id is not None and not pd.isna(fixture_id) and str(fixture_id).strip()
        else canonical_fixture_id(
            fixture_date=row.get("date", idx),
            stage=row.get("stage", "unknown"),
            team_a=row.get("team_a"),
            team_b=row.get("team_b"),
            match_no=row.get("match_no", idx),
            group=row.get("group"),
        )
        for idx, (fixture_id, row) in enumerate(zip(out["fixture_id"], out.to_dict(orient="records")))
    ]
    return out


def simulate_tournament_from_posterior_draws(
    fixtures: pd.DataFrame,
    posterior_draws: pd.DataFrame,
    *,
    n_sims: int,
    rng_seed: int = 42,
    model: Any | None = None,
) -> dict[str, Any]:
    """Run tournament simulations by cycling through posterior score-rate draws."""
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")
    from wc26.simulation.monte_carlo import simulate_tournament

    fixture_frame = ensure_fixture_ids(fixtures)
    draws = validate_posterior_score_rate_draws(posterior_draws)
    draw_ids = sorted(draws["draw_id"].unique())
    stage_frames: list[pd.DataFrame] = []
    champion_frames: list[pd.DataFrame] = []
    last_result: dict[str, Any] | None = None

    for sim_idx in range(n_sims):
        draw_id = draw_ids[sim_idx % len(draw_ids)]
        selected_draw = draws[draws["draw_id"] == draw_id][["fixture_id", "lambda_a", "lambda_b"]]
        sim_fixtures = fixture_frame.drop(columns=[col for col in ["lambda_a", "lambda_b"] if col in fixture_frame])
        sim_fixtures = sim_fixtures.merge(selected_draw, on="fixture_id", how="left")
        if sim_fixtures[["lambda_a", "lambda_b"]].isna().any().any():
            raise ValueError("Posterior draw table does not cover every fixture_id")
        last_result = simulate_tournament(sim_fixtures, n_sims=1, rng_seed=rng_seed + sim_idx, model=model)
        stage_frames.append(last_result["stage_rates"])
        champion_frames.append(last_result["champion_rates"])

    stage_rates = _average_rate_frames(stage_frames)
    champion_rates = _average_rate_frames(champion_frames)
    full_tournament = bool(last_result and last_result.get("last_knockout_results") is not None)
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=full_tournament)
    return {
        "stage_rates": stage_rates,
        "champion_rates": champion_rates,
        "diagnostics": diagnostics,
        "last_result": last_result,
        "posterior_draw_ids_used": [draw_ids[i % len(draw_ids)] for i in range(n_sims)],
    }


def _average_rate_frames(frames: list[pd.DataFrame]) -> pd.DataFrame:
    if not frames:
        raise ValueError("Cannot average empty simulation output")
    combined = pd.concat(frames, ignore_index=True)
    rate_cols = [col for col in combined.columns if col.endswith("_rate")]
    return (
        combined.groupby("team", as_index=False)[rate_cols]
        .mean()
        .sort_values(rate_cols[::-1], ascending=False, ignore_index=True)
    )
