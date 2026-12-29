# Integration Security Checklist (Phase 4)

## Scope
This checklist applies to integration boundaries: MCP, web/desktop adapters, Gmail/Telegram style connectors, and subprocess/tool execution boundaries.

## Mandatory Controls
1. Least privilege scope declaration for each integration.
2. Explicit connect/disconnect/revoke flow.
3. Secrets loaded through provider interface (`SecretProvider`) and never committed in plaintext.
4. Correlated audit entries for connect, permission denied, and high-impact actions.
5. Policy wall checks before execution and fail-closed behavior on errors.
6. Redaction gate before externalization (Kafka/logs/teacher-judge payloads).

## MCP Controls (Implemented)
- API route gates unknown servers via policy wall.
- Connect/disconnect/call events are written to security audit log.
- Permission-denied and protocol failures emit audit entries with run/step/trace hints.

## Secret Handling
- Use `get_secret_provider()` for environment-first lookup in runtime integrations.
- Rotate or revoke using `SecretsManager` lifecycle methods.
- Do not place credentials in prompts, logs, events, or screenshots.

## Revoke Procedure
1. Revoke tokens in upstream provider dashboard.
2. Run `SecretsManager.revoke_secret(...)` or `revoke_all(...)`.
3. Disconnect integration sessions (`/api/mcp/disconnect/{server}`).
4. Verify audit trail contains revoke/disconnect events.

## Evidence Requirements for PR Review
- Unit tests for permission denied + audit emission.
- Integration tests that show policy wall blocks unknown integration endpoints.
- CI gate outputs from `check_phase4_security_gates.py` attached as artifact.

