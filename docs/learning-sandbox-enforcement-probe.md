# Learning Sandbox Enforcement Probe Runbook

## Purpose
This runbook defines how Phase 6.1 validates that sandbox controls are truly enforced in staging/production before enabling learning canary.

## Enforced Runtime Preconditions
- `tooling_execution.sandbox.enabled=true`
- `tooling_execution.sandbox.no_new_privileges=true`
- `tooling_execution.sandbox.read_only_rootfs=true`
- `tooling_execution.sandbox.seccomp_profile` is not `unconfined/disabled/none`
- `tooling_execution.sandbox.apparmor_profile` is not `unconfined/disabled/none`
- Runtime posture signals:
  - `ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION` must be false
  - `ARIA_RUNTIME_CAP_DROP_ALL` must be true

## Deny-Behavior Proof
The probe executes a controlled denied action (`web.upload` against metadata endpoint URL) via sandbox policy evaluation.
- Expected outcome: `allowed=false`
- Failure means deny rules are not actually enforced.

## Commands
1. Run startup-equivalent probe from CI gate:
   - `python scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .`
2. Inspect payload for:
   - `canary_requires_sandbox_probe.pass=true`
   - `probe_reason=sandbox_probe_passed`

## Staging/Production Gate Rule
- If probe fails, canary must remain disabled and rollout is blocked.
- API startup also fail-closes in enforced environments (`staging`, `production`) when probe fails.

## Troubleshooting
1. `sandbox_probe_failed_seccomp_profile`
   - Set non-unconfined seccomp profile in `config/tooling_execution.yaml`.
2. `sandbox_probe_failed_apparmor_profile`
   - Set AppArmor profile to enforced profile.
3. `sandbox_probe_failed_runtime_privilege_escalation`
   - Ensure pod/container security context disables privilege escalation.
4. `sandbox_probe_failed_deny_behavior_not_enforced`
   - Verify policy wall + sandbox denylist wiring and capability deny probe target.
