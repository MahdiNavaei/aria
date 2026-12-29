# Phase 10 Real Users E2E Plan

## Cohorts
1. Internal dogfood
2. Friendly users
3. Limited public canary

## Required scenarios
1. Golden path success
2. Error recovery (tool failure/timeout)
3. Integration disconnect/revoked permissions
4. Partial scope grant

## Permission simulator
Use `POST /api/integrations/{integration_id}/simulate-state` in dev/staging to validate UX states without modifying real accounts.

## Execution command
```powershell
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests/e2e/phase9/test_phase9_golden_path_success.py tests/e2e/phase9/test_phase9_error_recovery.py tests/e2e/phase9/test_phase9_integration_disconnect.py tests/e2e/phase9/test_phase9_partial_grant.py -q -m e2e
```
