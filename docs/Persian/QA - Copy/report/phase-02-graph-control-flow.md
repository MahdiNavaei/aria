# Phase 02 - Section 1: Graph Control Flow Exhaustive Analysis

Generated: 2026-02-20

## Scope
- `src/aria/core/brain/graph.py`
- graph routing guards and terminal emission paths

## Path Enumeration
| Path ID | Entry Condition | Route | Terminal Mechanism | Verified |
|---|---|---|---|---|
| P1 | `task_status in {completed, failed, cancelled}` | `should_continue -> end` | `SESSION_ENDED` emit in `Brain.run` | Yes |
| P2 | `task_status == waiting_human` and not automation | `should_continue -> hitl` | HITL branch then terminal status | Yes |
| P3 | `hitl_request` exists and not automation | `should_continue -> hitl` | HITL branch then terminal status | Yes |
| P4 | `plan is None` | `should_continue -> planner` | planner -> observer/reasoner/... -> end | Yes |
| P5 | `plan.is_complete` | `should_continue -> end` | `SESSION_ENDED` emit | Yes |
| P6 | no observation | `should_continue -> observer` | observer -> reasoner/executor -> end | Yes |
| P7 | default non-terminal | `should_continue -> reasoner` | reasoner/executor loops -> end | Yes |
| P8 | `after_reasoner` terminal status | `after_reasoner -> end` | `SESSION_ENDED` emit | Yes |
| P9 | `after_reasoner` waiting/hitl | `after_reasoner -> hitl` | HITL node resolves to terminal/non-terminal | Yes |
| P10 | `after_reasoner` no plan | `after_reasoner -> planner` | planner path to terminal | Yes |
| P11 | `after_reasoner` default | `after_reasoner -> executor` | executor path to terminal | Yes |
| P12 | preflight/state-store failure | preflight failure state | now forced to `SESSION_ENDED` emit | Yes |
| P13 | runtime timeout/exception | outer `except` paths | now forced to `SESSION_ENDED` emit | Yes |

## Unreachable Code Analysis
- No unreachable branch found in `should_continue` and `after_reasoner` routing guards.
- Guard normalization (`_guarded_should_continue`, `_guarded_after_reasoner`) prevents invalid branch keys and routes to deterministic fallback.

## Early-Return Detection Report
- Historical risk: preflight failures and outer exception paths could return failed state before terminal event emission.
- Fix applied in `src/aria/core/brain/graph.py`:
  - `preflight_failure` state is collected and normalized into terminal emit path (lines around `preflight_failure` and `SESSION_ENDED`).
  - Added `session_ended_emitted` guard to avoid missing terminal emit and avoid duplicate terminal emission in timeout/exception fallback paths.
- Evidence lines: `src/aria/core/brain/graph.py:322`, `src/aria/core/brain/graph.py:332`, `src/aria/core/brain/graph.py:476`, `src/aria/core/brain/graph.py:536`, `src/aria/core/brain/graph.py:563`.

## Lifecycle Coverage Percentage
- Enumerated control-flow families: 13
- Verified families with terminal lifecycle emit: 13
- Coverage: **100%**

## Validation Evidence
- Failure-before-fix evidence: `Docs/Persian/QA/report/phase-02-test-run-baseline.txt`
- Post-fix suite: `Docs/Persian/QA/report/phase-02-test-run-final.txt` (30 passed)
- New failure-path regression tests: `tests/unit/core/brain/test_graph_resilience.py:59`
