# Phase 05 Retest

## Retest Scope
- run-10 baseline بعد از P5-001
- soak-20min بعد از P5-002
- regression test for budget rules

## Commands
1. `python -m pytest tests/unit/scripts/test_phase5_load_generator_budget.py -q`
2. `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\load_generator.py --repo-root . --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\run-10 --label run-10 --mode load --concurrency 10 --total-requests 120 --respond-ratio 0.8 --warmup 5 --seed 5050 --metrics-interval 0.5 --llm-timeout-rate 0 --llm-spike-rate 0.02`
3. `.\.venv\Scripts\python.exe Docs\Persian\QA\report\Phase-05-Performance\scripts\load_generator.py --repo-root . --out-root Docs\Persian\QA\report\Phase-05-Performance\artifacts\phase-05\soak-20min --label soak-20min --mode soak --concurrency 10 --duration-seconds 1200 --respond-ratio 0.8 --warmup 5 --seed 5050 --metrics-interval 1.0 --llm-timeout-rate 0 --llm-spike-rate 0.02`

## Retest Results
| Target | Before | After | Status |
|---|---|---|---|
| run-10 exit | non-zero | non-zero | FAIL |
| run-10 budget_eval | mixed fail | remaining fail: hitl_resume_under_3s, ws_under_200ms | FAIL |
| soak duration | 571.21s | 1200.85s | PASS |

## Evidence
- `artifacts/phase-05/diffs/run10_budgetfix_diff.json`
- `artifacts/phase-05/diffs/soak_durationfix_diff.json`
- `artifacts/phase-05/run-10/logs/load_command.log`
- `artifacts/phase-05/soak-20min/logs/load_command.log`
