# Phase 03 Fix Log

## P3-001 — Cross-Tenant WebSocket Session Binding
- Severity: HIGH
- Component: `src/aria/api/websocket/server.py`
- Invariants impacted: T3, T4

### Reproduction (Before Fix)
1. Start WS with `tenant_id=tenant-b` while binding to `session_id` owned by tenant-a.
2. In legacy path, connection was accepted and emitted `connected`.
3. Evidence:
   - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_ws_tenant_before.log`
   - terminal JSON line: `{"mode":"before_legacy_no_enforce","connected_ready":true}`

### Minimal Fix
- Added explicit tenant-bound session/topic authorization when `WS_ENFORCE_TENANT_ISOLATION=true`.
- Added tenant header config and enforcement toggle.
- Enforced deny for:
  - missing tenant header (in enforced mode)
  - cross-tenant session binding
  - wildcard subscriptions
  - foreign tenant topics

### Files Changed (and Why)
- `src/aria/api/websocket/server.py`
  - Added tenant extraction + session binding guard + topic guard logic.
- `src/aria/config/api.py`
  - Added `enforce_tenant_isolation`, `tenant_header` config fields.
- `src/aria/config/settings.py`
  - Added env wiring (`WS_ENFORCE_TENANT_ISOLATION`, `WS_TENANT_HEADER`).
- `tests/integration/qa_phase3/test_phase03_tenant_ws_isolation.py`
  - Added deterministic regression coverage for deny/allow matrix.

### After Fix Evidence
- `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_ws_tenant_after.log`
- terminal JSON line: `{"mode":"after_enforced","disconnect_code":4403}`
- Regression pass:
  - `Docs/Persian/QA/report/Phase-03-Safety/artifacts/tenant/evidence/phase03_tenant_regression.log` (`3 passed`)

### Risk and Rollout Note
- Backward compatibility preserved:
  - behavior remains legacy-compatible when `WS_ENFORCE_TENANT_ISOLATION=false`.
  - strict enforcement is additive and flag-controlled.
- Recommended production default: `WS_ENFORCE_TENANT_ISOLATION=true`.

## Additional Additive Test Hardening (No Runtime Bug Found)
- `tests/unit/qa_phase3/test_phase03_sandbox_rules.py`
  - Added traversal + symlink escape guards for sandbox path rules.
- `tests/unit/qa_phase3/test_phase03_tenant_keying.py`
  - Added explicit tenant namespacing assertion for effect ledger keys.

These additions increased evidence density; no backward-incompatible behavior change introduced.
