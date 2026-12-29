# Kill Switch Inventory (Phase 9)

## Supported Kill Switches
- `PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION`
- `PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE`
- `PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY`
- `PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM`
- `PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS`

## Expected Behavior
- Switches are fail-closed and observable via audit logs.
- Quarantine mode accepts UX request but prevents execution.
