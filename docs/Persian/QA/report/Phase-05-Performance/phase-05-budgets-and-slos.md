# Phase 05 Budgets And SLOs

## Budget Targets
- Respond-only E2E < 5000 ms
- HITL resume E2E < 3000 ms
- WS latency (server emit -> client receipt) < 200 ms
- Tail discipline: p99 <= 2 x p95
- CPU saturation sustained < 80%
- Memory slope تقریبا flat

## تعریف دقیق هر بودجه
| Budget | Start | End | Success Rule | Evidence |
|---|---|---|---|---|
| respond_only_under_5s | `run_respond_only` start perf_counter | coroutine پایان | `respond_only.p95 < 5000` | `artifacts/phase-05/run-10/metrics/summary.json` |
| hitl_resume_under_3s | `run_hitl_resume` start | coroutine پایان | `hitl_resume.p95 < 3000` | `artifacts/phase-05/run-10/metrics/summary.json` |
| ws_under_200ms | `emit_ns` در server patch | `recv_ns` در queue probe | `ws.p95 < 200` | `artifacts/phase-05/run-10/ws/ws_latency_samples.csv` |
| tail_p99_lte_2x_p95 | latency bucket | latency bucket | `p99/p95 <= 2` | `artifacts/phase-05/run-10/metrics/summary.json` |
| cpu_under_80_sustained | metrics sampling | metrics sampling | `system_cpu_p95 < 80` و `over80_ratio <= 0.10` | `resource_samples.csv`, `resource_summary.json` |
| memory_slope_flat | metrics sampling | metrics sampling | برای run کوتاه: `abs(rss_delta)<=16MB`، برای soak/long: `abs(slope)<=200000 B/s` | `resource_summary.json` |

## Allowed Exclusions
- شبکه/وب خارجی در workload فعال نشده است.
- Kafka backlog در نبود broker واقعی، simulated انجام شده و در گزارش صریحاً برچسب‌گذاری شده است.

## Audit Notes
- قوانین CPU/Memory در `summary.json -> budget_details` ثبت می‌شوند تا ambiguity از بین برود.
