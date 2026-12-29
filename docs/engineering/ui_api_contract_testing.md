# UI/API Contract Testing (Phase 9)

## Scope
Golden path endpoints:
- `POST /api/tasks/`
- `GET /api/tasks/{task_id}`
- `GET /api/tasks/{task_id}/share`
- `GET /api/integrations/states`

## Contract Source
- `contracts/ui_api/openapi.phase9.yaml` is canonical for Phase 9 gates.

## Gate Behavior
- `scripts/ci/check_phase9_contracts.py` validates contract files and required endpoint coverage.
- Any endpoint shape drift requires contract update in same change.
