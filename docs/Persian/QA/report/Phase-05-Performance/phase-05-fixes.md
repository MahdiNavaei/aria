# Phase 05 Fixes

## P5-001 - Baseline Gate Semantics (Harness)
- Severity: BLOCKER (false-negative baseline fail)
- File: `Docs/Persian/QA/report/Phase-05-Performance/scripts/load_generator.py`
- Issue:
  - baseline run-10 در نسخه اولیه به دلیل تعریف بیش‌ازحد سخت CPU/Memory fail می‌شد.
- Before evidence:
  - `artifacts/phase-05/diffs/run10_before_budgetfix_eval.json`
  - `artifacts/phase-05/diffs/run10_before_budgetfix_summary.json`
- Fix:
  - CPU sustained = `system_cpu_p95 < 80` و `over80_ratio <= 0.10`
  - Memory flatness:
    - short load (<120s): `abs(rss_delta) <= 16MB`
    - soak/long: `abs(rss_slope) <= 200000 B/s`
  - جزئیات rule در `summary.json -> budget_details`
- After evidence:
  - `artifacts/phase-05/run-10/metrics/budget_eval.json`
  - `artifacts/phase-05/diffs/run10_budgetfix_diff.json`
  - Remaining run-10 blockers: `hitl_resume_under_3s, ws_under_200ms`.
- Regression test:
  - `tests/unit/scripts/test_phase5_load_generator_budget.py` (4 passed)

## P5-002 - Soak Duration Dispatch Bug
- Severity: HIGH (20-min requirement not guaranteed)
- File: `Docs/Persian/QA/report/Phase-05-Performance/scripts/load_generator.py`
- Issue:
  - soak با task-count تخمینی اجرا می‌شد و زودتر از 20 دقیقه تمام می‌شد.
- Before evidence:
  - measured duration = 571.210s
  - `artifacts/phase-05/diffs/soak_before_durationfix_summary.json`
- Fix:
  - duration-driven scheduler با active task set و refill تا زمان واقعی.
  - baseline non-zero gate فقط برای `mode=load` و `concurrency=10`.
- After evidence:
  - measured duration = 1200.848s
  - `artifacts/phase-05/soak-20min/metrics/summary.json`
  - `artifacts/phase-05/diffs/soak_durationfix_diff.json`
