# Phase 05 Load Test - 10 Concurrency

## Execution Evidence
- Command log: `artifacts/phase-05/run-10/logs/load_command.log`
- Exit code: `2`
- Summary: `artifacts/phase-05/run-10/metrics/summary.json`
- Raw timings: `artifacts/phase-05/run-10/raw/request_timings.csv`

## Metrics
| Metric | Value |
|---|---:|
| Request count | 120 |
| Respond-only p95 | 3656.62 ms |
| Respond-only p99 | 3901.69 ms |
| HITL resume p95 | 6173.47 ms |
| HITL resume p99 | 7687.47 ms |
| WS p95 | 1456.95 ms |
| WS p99 | 2245.11 ms |
| LLM p95 | 3262.43 ms |
| System CPU p95 | 71.59 % |
| RSS slope | 75704.46 B/s |
| Overall error rate | 0.00 % |

## Budget Evaluation
| Budget | Result |
|---|---|
| respond_only_under_5s | PASS |
| hitl_resume_under_3s | FAIL |
| ws_under_200ms | FAIL |
| tail_p99_lte_2x_p95 | PASS |
| cpu_under_80_sustained | PASS |
| memory_slope_flat | PASS |

## Notes
- Baseline FAIL باقی ماند.
- before/after baseline gate در `artifacts/phase-05/diffs/run10_budgetfix_diff.json` ثبت شده است.
