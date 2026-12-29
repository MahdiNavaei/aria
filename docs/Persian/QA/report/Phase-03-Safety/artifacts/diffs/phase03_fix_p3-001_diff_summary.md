# Phase-03 Diff Summary (P3-001)

## Runtime files
- `src/aria/api/websocket/server.py`
  - Added tenant-aware websocket session/topic authorization helpers.
  - Added enforce-mode checks for missing tenant, cross-tenant session bind, wildcard/foreign topic subscriptions.
- `src/aria/config/api.py`
  - Added websocket tenant isolation config fields.
- `src/aria/config/settings.py`
  - Added env wiring for websocket tenant isolation fields.

## Test files
- `tests/integration/qa_phase3/test_phase03_tenant_ws_isolation.py`
  - Added deterministic cross-tenant/bad-subscription deny cases and allowed-case coverage.
- `tests/unit/qa_phase3/test_phase03_sandbox_rules.py`
  - Added traversal/symlink sandbox path hardening tests.
- `tests/unit/qa_phase3/test_phase03_tenant_keying.py`
  - Added effect ledger tenant namespace assertion.

## Tooling/evidence scripts
- `scripts/qa_phase3_context_load.py`
- `scripts/qa_phase3_collect_artifacts.py`
- `scripts/qa_phase3_run_suite.py`
