# Phase 02 - Section 5: Orphan Run & Concurrency Audit

Generated: 2026-02-20

## Simulated Scenarios
- Rapid run creation in parallel sessions (25 concurrent `_run_brain_session` calls).
- WS reconnect during active/terminal lifecycle (`test_websocket_reconnect_receives_status_snapshot`).
- HITL timeout vs response race via unit tests (`timeout_worker` + `submit_hitl_response` guard).
- Repeated lifecycle reducer execution to check deterministic terminal handling.

## Detection Targets and Outcomes
| Target | Result |
|---|---|
| Orphaned run objects | Not detected in probe scope |
| Zombie sessions | Not detected (`non_terminal_sessions=[]` in concurrency probe) |
| Stuck transitions | Not detected |
| Race vulnerabilities | `approve vs timeout` and `timeout vs late response` fixed and covered by tests |

## Probe Evidence
- `Docs/Persian/QA/report/phase-02-concurrency-probe.json`
  - sessions: 25
  - terminal_count: 25
  - non_terminal_sessions: []
  - status_counts: completed=25
- `Docs/Persian/QA/report/phase-02-determinism-probe.json`
  - repeated lifecycle/reconnect/race tests: all pass, failed_runs=0

## Code-Level Mitigations
- Late non-pending HITL responses blocked: `src/aria/core/brain/nodes/hitl.py:161`
- Timeout worker enforces pending-only expiry and terminal event: `src/aria/hitl/timeout_worker.py:24`
- WebSocket lifecycle reducer guards out-of-order terminal transitions: `src/aria/api/websocket/server.py:244`

## Residual Risk
- Real browser+network multi-tab race under heavy I/O remains medium risk and should be revalidated in Phase 5 and Phase 8 full-load conditions.
