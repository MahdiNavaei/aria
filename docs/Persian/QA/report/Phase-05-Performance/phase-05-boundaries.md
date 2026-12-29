# Phase 05 Boundaries

## Decision
- Final release decision: **No-Go**

## Why
- Baseline (run-10) وضعیت: FAIL.
- Budgetهای fail در run-10: `hitl_resume_under_3s, ws_under_200ms`.
- Budgetهای fail در run-50: `hitl_resume_under_3s, respond_only_under_5s, ws_under_200ms`.
- بنابراین envelope فعلی برای load مختلط HITL/WS نیازمند کنترل سخت یا بازطراحی مسیر اجرای HITL است.

## Safe Envelope (Current)
- Respond-only heavy workloads:
  - در tier=50 از 5s عبور می‌کند؛ نیازمند throttle/capacity است.
- HITL-heavy workloads:
  - فعلاً بودجه 3s را پاس نمی‌کند و نیازمند mitigation است.
- Resource stability:
  - CPU sustained: PASS
  - Memory slope: PASS در soak واقعی 20min
- Interpretation: run-10 mixed workload budgets fail؛ صرفاً rollout محدود respond-only با guardrail سخت قابل بررسی است.

## Operational Boundaries
1. اگر WS p95 > 200ms شد، concurrency HITL محدود شود.
2. اگر HITL p95 > 3000ms شد، درخواست‌های جدید HITL queue-throttle شوند.
3. backlog alarm در p95 lag/delay فعال شود.

## Evidence Links
- `artifacts/phase-05/diffs/envelope_table.json`
- `artifacts/phase-05/diffs/breakpoint_analysis.json`
- `artifacts/phase-05/soak-20min/metrics/summary.json`
