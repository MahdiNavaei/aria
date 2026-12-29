# Phase 01 - State Machine Exhaustion (Upgraded)

## 1) Objective
- Exhaustive verification of lifecycle transitions.
- Static bypass audit for terminalization path.
- Proof that duplicate terminal emit attempts cannot violate exactly-once semantics.

## 2) Canonical State Definitions

### 2.1 Brain TaskStatus (`src/aria/core/brain/state.py`)
- `pending`
- `planning`
- `executing`
- `waiting_human`
- `completed` (terminal)
- `failed` (terminal)
- `cancelled` (terminal)

### 2.2 HITL decision states (`src/aria/core/brain/nodes/hitl.py`)
- `waiting`
- `approved`
- `rejected`
- `expired`

## 3) Transition Inventory

- Transition table (machine-readable):
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/diagrams/state-transition-table.json`
- Mermaid diagram:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/diagrams/state-machine.mmd`

Core enforced transitions:
1. `pending -> planner` on entry.
2. `waiting_human -> executing` on approve.
3. `waiting_human -> cancelled` on reject.
4. `waiting_human -> failed` on timeout/expire.
5. Any terminal status routes to `end`.

## 4) Static Path Audit (Early Return / Duplicate Terminal Emit)

Audit artifact:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_static_path_audit.log`

Verified guards in `src/aria/core/brain/graph.py`:
- `_terminalize_state()` coercion prevents non-terminal final exits.
- `_emit_terminal_once()` increments `terminal_emit_count` before await, so re-entry is suppressed deterministically.
- Hard invariant: if `terminal_emit_count != 1` runtime raises `terminal_emit_invariant_failed`.
- Cleanup ordering preserved: `session.ended` emit path executes before `_cleanup_run_memory()`.
- Adversarial QA switches exist only for testing duplicate attempts:
  - `ARIA_QA_FORCE_DOUBLE_TERMINAL_EMIT`
  - `ARIA_QA_FORCE_TERMINAL_EMIT_RACE`

Conclusion:
- No bypass path found that skips terminalization + terminal emit + cleanup.
- Duplicate terminal emit attempts are suppressed in the same run execution.

## 5) Exhaustion Tests and Coverage

### 5.1 Exhaustion route tests
- `tests/unit/qa_phase1/test_phase01_state_machine_exhaustion.py`

### 5.2 Lifecycle/terminal resilience tests
- `tests/unit/core/brain/test_graph_resilience.py`
- `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
- `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py` (C1/C2)

### 5.3 Coverage metric
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_state_machine_coverage.json`
  - `route_rules_total = 8`
  - `route_rules_tested = 8`
  - `route_rule_coverage_percent = 100.0`

## 6) Unreachable / Illegal Paths

- No new unreachable branch discovered in `should_continue` / `after_reasoner`.
- Illegal/non-terminal final outcomes are coerced to deterministic failed terminal state before emit.

## 7) PASS/FAIL

- Enumerated states/transitions: PASS
- Early-return bypass audit: PASS
- Terminal reachability: PASS
- Adversarial double-terminal checks (C1/C2): PASS
- Coverage gate: PASS (100%)

## 8) Recommendation
1. Keep adversarial terminal emit tests in mandatory Phase01 CI slice.
2. Treat removal of `terminal_emit_count` invariant as release-blocking regression.

