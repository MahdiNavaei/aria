# Security Model

## Implemented
- Permission tiers are defined in `src/aria/core/security/permissions.py` as:
  - `READ_ONLY`
  - `SUGGEST`
  - `EXECUTE_WITH_CONFIRM`
  - `AUTONOMOUS`
- Per-user profile + per-run override exists in `PermissionProfile` and is resolved from metadata via `profile_from_metadata`.
- Scoped permissions per tool family are implemented:
  - web: `allowed_domains` / `deny_domains`
  - app/windows: `allowed_apps` / `deny_apps`
  - filesystem: `allowed_paths` / `deny_paths` + `allow_write`/`allow_delete`
- Preflight checker (`PermissionPreflightChecker`) blocks with explicit codes:
  - `permission_denied`
  - `scope_violation`
  - `budget_exhausted`
- Action preview (`ActionPreview`) is emitted for high-impact actions with:
  - action type
  - target
  - change summary
  - risk level
- Confirmation gate is enforced for:
  - high-impact actions in `EXECUTE_WITH_CONFIRM`
  - irreversible actions (forced confirmation regardless of tier)
  - ambiguous actions (`ambiguous_action=true`)
- Budget gate is enforced at preflight when budget metadata indicates exhaustion.
- Rollback hooks (`RollbackManager`) are implemented:
  - file write: backup + restore
  - delete: quarantine + restore

## Runtime Enforcement
- `src/aria/core/hand/executor.py` applies preflight before execution.
- Runtime guard now blocks unexpected tool output when `expected_output_keys` is declared in metadata and required keys are missing.
- On runtime guard failure, rollback is attempted and reflected in error details (`rollback_applied`).

## Tests
- `tests/unit/core/security/test_permissions.py`
  - tier gating
  - scope violation
  - high-impact preview + confirmation gate
  - ambiguity gate
  - budget-exhausted preflight
  - rollback manager restore
  - rollback on failed write
  - runtime unexpected output guard + rollback
