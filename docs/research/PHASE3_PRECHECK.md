# Phase 3 Precheck

Date: 2026-08-11. Checkpoint commit: `053710169b1fbc648a4d3855fc9e6784743dca05`.

## Executed checks

- `python -m research.ist2026.scripts.verify_artifact`: passed.
- `pytest research/ist2026/tests tests/unit/core/test_replay.py tests/unit/core/hand/test_runtime_output_workspace_scope.py -q`: 24 passed, 0 failed.
- Phase 1 valid records remain available through the existing artifact verifier; self-referential-hash records remain in `integrity_exclusions.json`.
- Phase 2 runtime raw file remains `research/ist2026/artifacts/raw/phase2_hand_runtime.jsonl`.

## Architecture audit

| Subsystem | Current evidence | Phase 3 implication |
|---|---|---|
| Model proposal | `aria.core.llm.get_llm_client()` / `OllamaClient` | Use supported ARIA client rather than direct HTTP. |
| Hand path | `HandExecutor.execute(CapabilityCall)` | Production adapter experiments must enter here. |
| Policy / sandbox | `ActionFirewall` and `SandboxPolicyEnforcer` | Workspace root is mandatory for local effects. |
| RBAC/permissions | `PermissionPreflightChecker` | Scopes and authorization metadata must be recorded. |
| HITL | executor emits scoped HITL requests; `phase2_approved` is consumed | Scripted approver can only be labelled research ground truth. |
| Trust | `ToolTrustRegistry` uses `mcp_server`; `TrustGate.check_execution` is always invoked | Scope audit required before Trust comparison. |
| Evidence | Hand builds evidence packs and producer instrumentation | Separate runtime evidence from harness records. |
| Replay | injected step reexecutor prevents expected→actual copying | production traces still need fault benchmark. |
| Browser | `BrowserAdapter` exists but no local fixture validation yet | remaining blocker. |
| Git | no dedicated local Git capability adapter | remaining implementation work. |
