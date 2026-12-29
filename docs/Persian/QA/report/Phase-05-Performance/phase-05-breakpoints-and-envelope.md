# Phase 05 Breakpoints And Envelope

## Envelope Table
| Scenario | Concurrency | Respond p95 (ms) | Respond p99 (ms) | HITL p95 (ms) | WS p95 (ms) | CPU p95 | Mem slope (B/s) | Error % | Budget Pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| run-10 | 10 | 3656.62 | 3901.69 | 6173.47 | 1456.95 | 71.59% | 75704.46 | 0.00% | FAIL |
| run-50 | 50 | 15094.42 | 16242.64 | 27864.67 | 11155.20 | 74.59% | 69712.20 | 0.00% | FAIL |
| soak-20min | 10 | 3667.53 | 4191.87 | 5161.81 | 1831.12 | 76.54% | 13545.95 | 0.00% | FAIL |

## Breakpoint
- first failure tier: `run-10`
- failed budgets: `hitl_resume_under_3s, ws_under_200ms`.
- supporting metrics:
  - run10 hitl p95 ms: 6173.47 ms
  - run10 ws p95 ms: 1456.95 ms
  - run50 hitl p95 ms: 27864.67 ms
  - run50 ws p95 ms: 11155.20 ms

## تحلیل ریشه‌ای
- CPU bottleneck primary signal نیست (CPU p95 زیر 80%).
- عامل غالب: queueing/tail amplification در HITL resume و WS delivery.
- LLM latency spread در tierهای بالاتر tail را تشدید می‌کند.

## پیشنهاد عملیاتی
- اعمال سقف concurrency برای HITL-heavy flows.
- queue separation: پیام‌های terminal با priority بالاتر.
- admission control برای sessionهای HITL وقتی lag WS از threshold عبور می‌کند.
- backlog SLO alert: اگر WS p95 > 200ms برای 3 window متوالی، auto-throttle.
