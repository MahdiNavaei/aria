# Section 14 - Regression Test Suite

Generated: 2026-02-20

## Executed Suite
- `Docs/Persian/QA/report/phase-05-e2e/phase5-test-suite-run.txt`
- Result: 23 passed

## Included Coverage
- Smoke lifecycle
- HITL approve/reject/timeout
- API task lifecycle
- WS reconnect and heartbeat
- Desktop artifact write/read
- Postcondition artifact guards
- Concurrency HITL overlap
- Budget probe and freeze probe

## Additional Runs
- Baseline broad e2e: `baseline-e2e-run.txt` (1 failed, 6 passed, 5 skipped)
- Digikala focused retries:
  - `digikala-real-e2e-run.txt`
  - `digikala-real-e2e-run-fix-1.txt`
  - `digikala-real-e2e-run-fix-2.txt`
  - `digikala-real-e2e-run-fix-3.txt`
  - `digikala-real-e2e-run-fix-4.txt`
  - `digikala-real-e2e-run-fix-5.txt`
  - `digikala-real-e2e-run-fix-6-timeboxed.txt`
- Post-fix regression validations:
  - `loop-guard-and-ollama-fix-validation.txt`
  - `final-validation-after-fixes-2.txt`

## Verdict
PARTIAL PASS (blocked by unresolved real-world Digikala extraction failure)
