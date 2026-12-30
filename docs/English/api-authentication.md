# Local API authentication

ARIA's private HTTP routes and WebSocket endpoints require an API key mapped to a principal. There is no default principal and a caller-supplied `user_id` is never used as identity.

## Configure a local owner key

1. Copy `.env.example` to the ignored local `.env` file.
2. Generate a key locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
3. Set `ARIA_API_AUTH_TOKENS` in `.env` to a JSON mapping from principal ID to that key, for example `{"owner":"paste-generated-key-here"}`.
4. If this principal needs global administration, set `ARIA_API_ADMIN_PRINCIPALS=owner` (comma-separated IDs). Admin access is denied by default. MCP control, analytics, audit, replay, metrics, and global artifact/integration governance routes require this explicit setting.
5. Keep the key private. The frontend asks for it in memory and does not write it to browser storage. It sends it as the `X-API-Key` header for HTTP and a WebSocket subprotocol for socket connections.
6. Restart the API, then enter the key in ARIA's local sign-in screen. The API returns the principal ID bound to that key; the UI does not choose an identity.

Additional users need distinct locally configured keys and IDs. Store the environment file with owner-only filesystem permissions. Do not commit it, put keys in URLs, or copy keys into screenshots or logs.

The `/health` liveness probe remains public and returns no user/task data. All other HTTP API routes, including metrics and HITL status, require a configured key. If no valid key is configured, private routes fail closed with HTTP 401. WebSocket connections also fail closed.

Task records and history are partitioned by the configured principal. Access to a task ID owned by another principal returns 404. HITL approvals additionally require the request ID of the still-pending request.

The authenticated `GET /api/auth/me` response includes `user_id` and an
`is_admin` boolean derived from the same configured administrator membership
enforced by protected routes. The UI uses it to distinguish personal tasks,
jobs, HITL, and profile preferences from instance-wide diagnostics,
governance and administrator controls. A missing administrator flag is
treated as non-admin. Client-side navigation restrictions do not replace
server-side checks.

Built-in shared physical desktop and IDE adapters are blocked in scoped API
task runs; local CLI behavior remains configured separately. External
application submission remains blocked, and no UI setting can enable it.
