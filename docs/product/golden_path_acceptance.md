# Golden Path Acceptance (Phase 9)

## Required E2E Scenarios
1. Success flow (create -> execute -> report -> share)
2. Error flow (execution failure -> actionable resolution)
3. Integration disconnect during run (state -> reconnect UX)
4. Partial grant at connect (limited mode + guidance)

## Hard Acceptance Criteria
- `golden_path_journey_id` present and correlated with run id.
- Task status transitions are monotonic.
- Share endpoint returns deterministic URL/token and metadata.
- Permission state model matches API contract.
- No silent failure on revoke/expiry.

## Evidence Sources
- `tests/e2e/phase9/*`
- `evidence/phase9/e2e_*.log`
- `evidence/phase9/contract_*.json`
- `evidence/phase9/perf_gate.log`
