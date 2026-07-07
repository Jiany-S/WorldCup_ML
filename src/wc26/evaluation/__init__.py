"""Evaluation and backtesting helpers."""

from wc26.evaluation.backtesting import (
    chronological_split,
    leave_one_tournament_out_backtest,
    run_chronological_backtest,
)
from wc26.evaluation.calibration import (
    TemperatureCalibrator,
    all_outcome_calibration_bins,
    calibration_bins,
    confidence_calibration_bins,
)
from wc26.evaluation.diagnostics import (
    champion_rate_sum_summary,
    final_pipeline_diagnostic_summary,
    posterior_summary_checks,
    stage_rate_monotonicity_summary,
    validate_prediction_probability_sums,
)
from wc26.evaluation.metrics import (
    brier_score,
    log_loss,
    ranked_probability_score,
    score_prediction_table,
    validate_probability_columns,
)
from wc26.evaluation.model_comparison import (
    build_model_comparison_table,
    compare_prediction_metric_tables,
    summarize_model_metrics,
)

__all__ = [
    "chronological_split",
    "leave_one_tournament_out_backtest",
    "run_chronological_backtest",
    "TemperatureCalibrator",
    "all_outcome_calibration_bins",
    "calibration_bins",
    "brier_score",
    "build_model_comparison_table",
    "champion_rate_sum_summary",
    "compare_prediction_metric_tables",
    "confidence_calibration_bins",
    "final_pipeline_diagnostic_summary",
    "log_loss",
    "posterior_summary_checks",
    "ranked_probability_score",
    "score_prediction_table",
    "stage_rate_monotonicity_summary",
    "summarize_model_metrics",
    "validate_probability_columns",
    "validate_prediction_probability_sums",
]
