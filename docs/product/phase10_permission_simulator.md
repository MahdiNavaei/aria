# Phase10 Permission Simulator (Dev/Staging)

## Endpoint
`POST /api/integrations/{integration_id}/simulate-state`

## Purpose
Simulate integration permission states (`connected`, `limited`, `expired`, `revoked`, `error`) without touching real user accounts.

## Safety
- Disabled in production.
- Gated by feature flag `PHASE10_PERMISSION_SIMULATOR_ENABLED`.
- Responses are no-store/no-cache.

## Example
```json
{
  "state": "revoked",
  "reason_code": "qa_revoked_simulation",
  "missing_scopes": ["mcp:read"],
  "granted_scopes": [],
  "reauth_required": true
}
```
