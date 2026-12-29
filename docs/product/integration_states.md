# Integration States (Phase 9)

## Canonical States
- `connected`: all required scopes available.
- `limited`: partial scopes granted; some features disabled.
- `expired`: token/session expired; reauth required.
- `revoked`: user explicitly disconnected.
- `error`: unexpected connector failure.

## State Contract
Each state payload must include:
- `integration_id`
- `state`
- `reason_code`
- `missing_scopes` (for limited)
- `reauth_required`
- `updated_at`

## UI Expectations
- Connected: full feature surface.
- Limited: explain disabled capabilities + "Grant missing scopes" CTA.
- Expired: reconnect banner and action.
- Revoked: clean disconnect confirmation and reconnect option.
- Error: actionable fallback with retry.
