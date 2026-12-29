# Phase 06 Auto-Triage and Retest

## Policy
- On any failed attempt, triage code + failure signature are generated deterministically.
- Retest is bounded by `retry.max_retries` (default 2).
- Repeated identical failure signature causes immediate stop when `stop_on_repeated_failure=true`.

## Execution Outcome
- Retest diff files generated: `0`
- Triage reports path: `artifacts/triage/reports/`
- Triage diff path: `artifacts/triage/diffs/`
- Retest ledger: `artifacts/retest/runs/phase06_retest_index.json`

## Note
- In this execution all baseline attempts passed, therefore no failure-driven retest was required.
