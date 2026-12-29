# Section 10 - Performance Measurement

Generated: 2026-02-20

## Budget Probe Evidence
- `Docs/Persian/QA/report/phase-05-e2e/performance-budget-probe.txt`
- `Docs/Persian/QA/report/phase-05-e2e/performance-budget-probe-post-fix.txt`

## Budget Checks
- Respond-only < 5s: PASS (0.85s)
- HITL resume < 3s: PASS (0.92s)
- Web extraction < 60s: PASS in controlled browser navigation probe (2.93s)

## Additional Runtime Observation
- `phase5-test-suite-run.txt` includes one slow browser-adapter interaction test (379s) outside the strict budget probes above.
- Post-fix probe confirms no respond-only/HITL regression; browser navigation case was skipped in that rerun, so direct post-fix web probe comparison is unavailable.

## Verdict
PASS with warning (real-world Digikala extraction remains blocked; see section 6)
