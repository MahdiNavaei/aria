# Phase 03 MCP Sandbox Safety

## Executed Evidence
- MCP sandbox suite log: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/commands/phase03_mcp_suite.log`
- MCP timeout/cleanup probe log: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/probes/phase03_mcp_timeout_cleanup.log`
- Sandbox/policy snapshot: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/commands/sandbox_runtime_policy.json`
- Suite summary: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/phase03_suite_summary.json`

## Result Summary
- MCP suite result: `8 passed`
- MCP timeout/cleanup probe: `2 passed`
- Source: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/phase03_test_counts.json`

## Invariant Checklist (M1..M5)
- M1 no arbitrary shell (allowlist only): PASS
  - Tests: `tests/unit/core/policy_wall/test_safe_path_and_command_rules.py`
  - Tests: `tests/integration/test_phase5_sandbox_block_and_evidence.py`
  - Policy evidence: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/commands/sandbox_runtime_policy.json` (`policy_wall.allowlist`, blocked command tokens)
- M2 path traversal impossible (`..`, symlink escape): PASS
  - Tests: `tests/unit/qa_phase3/test_phase03_sandbox_rules.py`
  - Tests: `tests/unit/core/hand/test_sandbox_phase5.py`
- M3 restricted write base enforced: PASS
  - Test: `tests/unit/core/hand/test_sandbox_phase5.py::test_phase5_sandbox_blocks_outside_workspace_path`
  - Integration test: `tests/integration/test_phase5_sandbox_block_and_evidence.py`
- M4 no privilege escalation operations: PASS
  - Runtime policy evidence:
    - `tooling_execution_sandbox.no_new_privileges=true`
    - `tooling_execution_sandbox.read_only_rootfs=true`
    - `tooling_execution_sandbox.network_egress_enforced=true`
    - Source: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/commands/sandbox_runtime_policy.json`
- M5 timeout/resource cleanup guard: PASS
  - Test: `tests/unit/mcp/test_client.py::test_tool_timeout_is_typed_and_persisted`
  - Test: `tests/unit/mcp/test_client.py::test_connect_failure_returns_false_and_disconnect_all_cleans_up`
  - Probe evidence: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/probes/phase03_mcp_timeout_cleanup.log`

## Attack Simulation Coverage
- Arbitrary command token injection blocked: `tests/unit/core/policy_wall/test_safe_path_and_command_rules.py`
- Relative traversal and symlink escape blocked: `tests/unit/qa_phase3/test_phase03_sandbox_rules.py`
- Replay path cannot bypass policy wall: `tests/integration/test_phase4_replay_cannot_bypass_policy.py`

## Notes
- Policy posture is deny-by-default with strict allowlist.
- No runtime safety control was weakened.
