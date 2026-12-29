# Phase 05 Load Test - 50 Concurrency

## Execution Evidence
- Command log: `artifacts/phase-05/run-50/logs/load_command.log`
- Exit code: `0` (report-only tier, no hard gate)
- Summary: `artifacts/phase-05/run-50/metrics/summary.json`
- Raw timings: `artifacts/phase-05/run-50/raw/request_timings.csv`

## Metrics
| Metric | Value |
|---|---:|
| Request count | 250 |
| Respond-only p95 | 15094.42 ms |
| Respond-only p99 | 16242.64 ms |
| HITL resume p95 | 27864.67 ms |
| HITL resume p99 | 37296.44 ms |
| WS p95 | 11155.20 ms |
| WS p99 | 13726.81 ms |
| LLM p95 | 14653.79 ms |
| System CPU p95 | 74.59 % |
| RSS slope | 69712.20 B/s |
| Overall error rate | 0.00 % |

## Budget Evaluation
| Budget | Result |
|---|---|
| respond_only_under_5s | FAIL |
| hitl_resume_under_3s | FAIL |
| ws_under_200ms | FAIL |
| tail_p99_lte_2x_p95 | PASS |
| cpu_under_80_sustained | PASS |
| memory_slope_flat | PASS |

## Finding
- breakpoint در tier=50 رخ داده: `HITL resume` و `WS latency` از budget خارج شدند.
- evidence: `artifacts/phase-05/diffs/breakpoint_analysis.json`
