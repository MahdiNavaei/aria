# Permissions UX (Phase 9)

## Principles
- Least privilege by default.
- Incremental scopes in context.
- Explain why each permission is requested.
- Handle partial grants without dead-end states.

## Required UX Elements
- "Why we need this permission" panel for each integration action.
- Reauth CTA on `expired` and `limited` states.
- Revoke action with impact explanation.

## Security Handling
- Token responses must not be cached.
- Use `Cache-Control: no-store` and `Pragma: no-cache` on auth/token exchange responses.

## Permission Telemetry
- permission_denied
- partial_grant
- reauth_success
- integration_revoked
