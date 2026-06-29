# Dynamic V1 Baseline Snapshot

This snapshot was captured before adding `dynamic_v1`.

## Command

`python scripts/run_final_pipeline.py --config configs/final_pipeline_report_rated_fast.yaml`

## Runtime

59.08 seconds on the local Windows environment.

## Current Config

`configs/final_pipeline_report_rated_fast.yaml`

## Current Final Simulation Model Variant

`baseline_v2`

## Current Top 10 Champion Rates

| Rank | Team | Champion Rate |
| --- | --- | --- |
| 1 | Argentina | 19.48% |
| 2 | Morocco | 13.32% |
| 3 | Belgium | 9.52% |
| 4 | Portugal | 8.98% |
| 5 | Spain | 7.78% |
| 6 | Brazil | 7.08% |
| 7 | Iran | 5.56% |
| 8 | England | 4.78% |
| 9 | Germany | 4.78% |
| 10 | France | 3.72% |

## Notes

- This is the pre-`dynamic_v1` baseline snapshot.
- No model weights, bracket rules, qualification rules, or raw data were changed for this snapshot.
- Current diagnostics report one full tournament simulation output and champion rates summing to 1.0.
