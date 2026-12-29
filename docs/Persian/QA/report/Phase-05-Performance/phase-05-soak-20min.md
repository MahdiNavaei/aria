# Phase 05 Soak Test - 20 Minutes

## Execution Evidence
- Command log: `artifacts/phase-05/soak-20min/logs/load_command.log`
- Exit code: `0`
- Summary: `artifacts/phase-05/soak-20min/metrics/summary.json`
- Resource samples: `artifacts/phase-05/soak-20min/metrics/resource_samples.csv`

## Duration Check
- Target duration: 1200s
- Measured run duration: 1200.848s
- Status: PASS (20min enforced)

## Stability Metrics
| Metric | Value |
|---|---:|
| Request count | 3324 |
| Respond-only p95 | 3667.53 ms |
| HITL resume p95 | 5161.81 ms |
| WS p95 | 1831.12 ms |
| System CPU p95 | 76.54 % |
| RSS slope | 13545.95 B/s |
| RSS delta | 22183936 bytes |

## Budget Evaluation
| Budget | Result |
|---|---|
| respond_only_under_5s | PASS |
| hitl_resume_under_3s | FAIL |
| ws_under_200ms | FAIL |
| cpu_under_80_sustained | PASS |
| memory_slope_flat | PASS |

## Before/After Duration Fix
- before: 571.210s
- after: 1200.848s
- evidence: `artifacts/phase-05/diffs/soak_durationfix_diff.json`
