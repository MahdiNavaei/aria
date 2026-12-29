# Phase 05 LLM Variance

## Raw Evidence
- `artifacts/phase-05/run-10/traces/llm_calls.csv`
- `artifacts/phase-05/run-50/traces/llm_calls.csv`
- `artifacts/phase-05/soak-20min/traces/llm_calls.csv`
- Rollup: `artifacts/phase-05/diffs/llm_variance_rollup.json`
- Window stats: `artifacts/phase-05/diffs/llm_window_variance.json`

## Summary
| Scenario | calls | error_rate | p50 | p95 | p99 | max |
|---|---:|---:|---:|---:|---:|---:|
| run-10 | 108 | 0.00% | 2069.43 ms | 3262.43 ms | 3428.65 ms | 3655.27 ms |
| run-50 | 212 | 0.00% | 7630.79 ms | 14653.79 ms | 15804.81 ms | 16257.60 ms |
| soak-20min | 2662 | 0.00% | 1610.39 ms | 3204.97 ms | 3730.80 ms | 4409.32 ms |

## Variance Indicators (Coefficient of Variation)
- run-10 CV: 0.4165
- run-50 CV: 0.5515
- soak-20min CV: 0.5367

## تحلیل
- با افزایش concurrency، latency LLM رشد معنادار دارد.
- این رشد با افزایش HITL tail و WS tail در tierهای بالاتر هم‌بستگی دارد.

## پیشنهاد
- throttle روی مسیر HITL-heavy در concurrency بالا
- queue priority برای terminal WS events
- بررسی caching پاسخ‌های تکراری respond-only
