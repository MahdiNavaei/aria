# Phase 03 Threat Model

## Evidence Artifacts
- Trust boundaries: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/trust-boundaries.mmd`
- Asset inventory: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/asset_inventory.json`
- STRIDE matrix: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/threat-model/stride_matrix.json`
- Collected artifact hashes: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/phase03_artifact_manifest.json`

## Assets
From `asset_inventory.json`:
- Tenant-scoped memory and idempotency keys
- Redis session/HITL states
- Kafka lifecycle/reliability events
- WebSocket lifecycle frames
- Learning artifacts and policy patches
- MCP/sandbox command surface
- Trace and correlation identifiers

## Trust Boundaries
- `User/UI -> API -> WS/HITL`
- `API -> Redis`
- `API -> Kafka`
- `Brain -> Hand -> MCP`
- `Eye (untrusted web content) -> Brain (trusted planner boundary)`
- `Teacher/Judge -> Learning artifact promotion`

## Attack Surface Map
- REST routes (`src/aria/api/routes/tasks.py`, `src/aria/api/routes/hitl.py`)
- WS channel subscribe/bind (`src/aria/api/websocket/server.py`)
- Redis state transitions and pending indexes (`src/aria/adapters/redis/state_store.py`)
- HITL timeout worker (`src/aria/hitl/timeout_worker.py`)
- MCP/tool execution policy (`src/aria/core/hand/sandbox.py`)
- Prompt/input action firewalls (`src/aria/core/policy_wall/*.py`)
- Learning promotion/governance (`src/aria/core/learning_artifacts/*.py`)

## STRIDE Severity Summary
- High: spoofing (`ws/session binding`)
- High: tampering (`policy patches`)
- Medium: repudiation (`missing trace ids`)
- High: information disclosure (`cross-tenant ws leakage`)
- High: denial of service (`hitl timeout races`)
- High: elevation of privilege (`mcp command escalation`)

## Stop-The-Bleeding Controls (Runtime-Enforced)
- Fail-closed policy wall mode (`policy_wall.mode=strict`):
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/injection/tool/policy_wall_ruleset.json`
- Sandbox no-new-privileges/read-only-rootfs/network egress controls:
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/mcp/commands/sandbox_runtime_policy.json`
- Backend HITL timeout with terminal expiration path:
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/hitl/logs/phase03_hitl_suite.log`
- Tenant WS enforcement gate (`4403` on mismatch):
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_ws_tenant_after.log`

## Risk Ranking After Phase 03
- BLOCKER: none
- HIGH open: none
- Residual risk (tracked): strict tenant WS isolation depends on deployment flag `WS_ENFORCE_TENANT_ISOLATION`; operational default should remain enabled in staging/prod.
