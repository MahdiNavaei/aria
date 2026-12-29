# HITL UX/Notification Summary

## Backend

### WebSocket Event

- When HITL is created, the event consumer emits `hitl.pending_created` with:
  - `request_id`, `reason`, `severity`, `task_id`
- Handled when `EventType.HUMAN_ACTION_RECEIVED` payload contains `request_id`

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/hitl/pending_count` | Returns `{ count: number }` |
| GET | `/api/hitl/latest_pending` | Returns `{ pending: { request_id, reason, severity, task_id } \| null }` |

### Redis HITL Pending Index

- `hitl_pending_add(session_id)` when HITL is created
- `hitl_pending_remove(session_id)` when response is submitted
- `hitl_pending_smembers()` for count and latest

## Frontend

### Global Sticky Banner

- Shown when `hitlRequests.length > 0`
- Text: "Approval required: <reason>. Open HITL Center."
- Button: "Review now" → `/hitl`

### Sidebar Badge

- HITL nav item shows badge count when `hitlCount > 0`

### Task Status

- Status "blocked" displays as "Waiting for approval" in StatusBadge

### Polling

- `useHitlPending` fetches `/api/hitl/pending_count` and `/api/hitl/latest_pending` on mount and every 5s
- Ensures banner/badge show correct state before WebSocket events

## Tests

| Test | Location | Result |
|------|----------|--------|
| `test_hitl_pending_count` | `tests/integration/test_hitl_api.py` | PASSED |
| `test_hitl_latest_pending` | `tests/integration/test_hitl_api.py` | PASSED |
| HitlBanner store test | `frontend/tests/hitl-banner.test.mjs` | PASSED |
