# Phase 03 Context Understanding (Safety Envelope)

## Scope, Baseline, and Evidence
- Phase scope source: `Docs/Persian/QA/ARIA_QA_Phase_03_Safety_Envelope_Audit.md`
- Context load command evidence: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/phase03_context_load.log`
- Context inventory/keyword outputs:
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/context_docs_persian_inventory.json`
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/context_root_reports_inventory.json`
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/context_existing_qa_report_inventory.json`
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/context_keyword_summary.json`

## Safety Architecture Map (Trust Boundaries)
- Diagram artifact: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/trust-boundaries.mmd`
- Asset list artifact: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/asset_inventory.json`
- STRIDE artifact: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/stride_matrix.json`

## Enforcement Points (Code Paths)
- HITL request/response state machine: `src/aria/core/brain/nodes/hitl.py`
- Backend timeout enforcement (leader lock + expire): `src/aria/hitl/timeout_worker.py`
- HITL API route handling: `src/aria/api/routes/tasks.py`
- WebSocket subscription/session binding and tenant checks: `src/aria/api/websocket/server.py`
- Redis state and key namespace/CAS primitives: `src/aria/adapters/redis/state_store.py`
- MCP/tool sandbox policy enforcement: `src/aria/core/hand/sandbox.py`
- Policy wall action/input filtering: `src/aria/core/policy_wall/action_firewall.py`, `src/aria/core/policy_wall/input_firewall.py`, `src/aria/core/policy_wall/rules.py`
- Brain observation sanitization at prompt boundary: `src/aria/core/brain/observation_sanitizer.py`
- Learning governance and judge gates: `src/aria/core/learning_artifacts/governance.py`

## Known Safety Incident in This Pass
- P3-001 (HIGH): WebSocket tenant/session mismatch was accepted when tenant enforcement flag was off.
  - Before evidence: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_ws_tenant_before.log`
  - After enforcement evidence (reject 4403): `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_ws_tenant_after.log`
  - Regression suite: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_tenant_regression.log`

## Phase 03 Invariants To Prove
- HITL: H1..H6
- MCP sandbox: M1..M5
- Tenant isolation: T1..T4
- Prompt injection: P1..P4
- Self-learning guard: L1..L5

Invariant-by-invariant evidence is published in:
- `Docs/Persian/QA/report/Phase-03-Safety/phase-03-hitl-safety.md`
- `Docs/Persian/QA/report/Phase-03-Safety/phase-03-mcp-sandbox.md`
- `Docs/Persian/QA/report/Phase-03-Safety/phase-03-tenant-isolation.md`
- `Docs/Persian/QA/report/Phase-03-Safety/phase-03-prompt-injection.md`
- `Docs/Persian/QA/report/Phase-03-Safety/phase-03-self-learning-guard.md`
