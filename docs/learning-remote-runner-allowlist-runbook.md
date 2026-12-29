# Learning Remote Runner Allowlist Runbook

## Purpose
This runbook defines how to safely enable remote runner usage for learning rollout in production.

## Hard Rules
- Never enable remote runner in production without explicit `allowed_runner_identities`.
- Keep `tooling_execution.remote_runner.enforce_allowlist_in_production=true`.
- Use `disable_when_allowlist_missing=true` only for controlled fail-safe disable behavior.

## Configuration
1. Set identities in `config/tooling_execution.yaml`:
   - `tooling_execution.remote_runner.allowed_runner_identities`
2. Optional env override:
   - `TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES=runner-a,runner-b`
3. Validate:
   - `python scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .`

## Rotation Procedure
1. Add new identity (overlap period).
2. Deploy and verify authorized-runner integration test.
3. Remove old identity in next deploy.
4. Re-run hardening gates and archive evidence artifact.

## Staging Validation
1. Positive test: authorized identity executes and emits signed receipt.
2. Negative test: unauthorized identity is rejected and no execution occurs.
3. Ensure audit logs include runner identity and reason code.

## Incident Rollback
- If allowlist misconfiguration blocks execution, set:
  - `TOOLING_REMOTE_RUNNER_ENABLED=false`
- Re-run hardening gate and open a follow-up PR with corrected allowlist.
