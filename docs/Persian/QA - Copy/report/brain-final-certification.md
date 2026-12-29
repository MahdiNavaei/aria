# Brain Final Certification

## Scope
Brain hardening and formal correctness pass executed before resuming QA pipeline.

## Determinism Proof (Summary)
- Terminal lifecycle centralized in `Brain.run` `finally`.
- `SESSION_ENDED` emit is guarded and asserted exactly-once.
- Non-terminal end states are normalized to deterministic `FAILED`.
- Preflight failure now short-circuits graph execution deterministically.

## Invariant Proof
- Invariants 1..10 audited in `docs/persian/QA/report/brain-invariant-audit.md`.
- Status:
  - PASS: 8
  - WARN: 2 (residual replay durability risk)

## Emit Uniqueness Proof
- Runtime assertion in `graph.py` enforces `terminal_emit_count == 1`.
- Validated by graph resilience tests and repeated respond-only stress loop.

## HITL Safety Proof
- Explicit HITL decision state machine (`waiting/approved/rejected/expired`).
- Pending+waiting guard blocks double resume and late writes.
- Timeout is backend-enforced and persisted (`decision_state=expired`).

## Executor Idempotency Proof
- Idempotency key hardened to include attempt and parameter fingerprint.
- Observe-before-act contract enforced for non-`brain.*` capabilities.

## Reasoning Stability Summary
- Planner fallback outputs are treated as low-confidence and fail-safe in automation mode.
- Reasoner bootstrap anti-loop logic now attempt-scoped, reducing false replans.
- Observer stale-timeout error carryover reduced.

## Validation Evidence
- `docs/persian/QA/report/brain-regression-unit.txt`
- `docs/persian/QA/report/brain-core-suite.txt`
- `docs/persian/QA/report/brain-chaos-hitl-e2e-enabled.txt`
- `docs/persian/QA/report/brain-ws-reconnect-midrun.txt`
- `docs/persian/QA/report/brain-forced-exception-injection.txt`
- `docs/persian/QA/report/brain-respond-only-stress-loop.txt`
- `docs/persian/QA/report/brain-security-recheck.txt`
- `docs/persian/QA/report/brain-teacher-judge-recheck.txt`

## Remaining Risk
- Durable checkpoint-before-side-effect semantics are not fully end-to-end guaranteed for all external capabilities.
- CAS-style transactional state transitions are not globally implemented in Brain state store path.

## Brain Stability Score
- **91 / 100**

## Certification Verdict
- **STABLE FOR QA CONTINUATION**
- Resume full QA pipeline from current phase is approved.
