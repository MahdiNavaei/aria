# Phase 05 Summary

## Overall
- Baseline (run-10): FAIL
- Stress (run-50): FAIL
- Soak-20min: FAIL (duration=1200.85s)

## Budget Matrix
| Budget | run-10 | run-50 | soak-20min |
|---|---|---|---|
| respond_only_under_5s | PASS | FAIL | PASS |
| hitl_resume_under_3s | FAIL | FAIL | FAIL |
| ws_under_200ms | FAIL | FAIL | FAIL |
| tail_p99_lte_2x_p95 | PASS | PASS | PASS |
| cpu_under_80_sustained | PASS | PASS | PASS |
| memory_slope_flat | PASS | PASS | PASS |

## Key Breakpoint
- `run-10` اولین tier با نقض بودجه است.
- Evidence: `artifacts/phase-05/diffs/breakpoint_analysis.json`

## Fixes Applied
- P5-001 baseline budget semantics hardening
- P5-002 soak duration scheduler fix

## Final Recommendation
- No-Go برای workload مختلط (respond+HITL) تا زمان اصلاح مسیر HITL/WS.
