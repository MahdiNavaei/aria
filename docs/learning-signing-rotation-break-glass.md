# Learning Signing Rotation and Break-Glass Policy

## Scope
Applies to artifact signing/verification in learning promotion pipelines.

## Supported Signing Sources
- Self-managed key reference plus the configured environment HMAC secret. The optional key URI must be `env://<configured signing secret environment variable name>` or unset.
- File, KMS, vault and Kubernetes URI schemes were previously listed as compatible identifiers but no corresponding signing provider is implemented. They now fail closed; an environment HMAC signature must not be presented as remote-provider signing. No configured key URI is echoed in error details.

## Required Production Controls
- `learning_artifacts.signing.enabled=true`
- `learning_artifacts.signing.required_in_production=true`
- `ARIA_SIGNING_KEY_REF` and `ARIA_LEARNING_SIGNING_SECRET` must be present.
- Production aliases, staging and unrecognized environment names are protected; only explicit `local`, `dev`, `development`, `test`, and `testing` allow local drills. Disabled/optional signing and auto-apply flags cannot relax protected promotion controls.
- Every canary, staged and final transition rechecks the current protection and signing state. Staged/final must verify the original persisted signature; cannot silently re-sign.

## Rotation Plan
1. Create new key material and reference.
2. Update key reference in staging, run phase6.1 gates.
3. Verify signatures on a canary artifact.
4. Promote key reference to production.
5. Re-sign active artifacts if required by policy.
6. Revoke old key and archive audit records.

## Break-Glass (Emergency Only)
- Enable only with all of:
  - `ARIA_LEARNING_BREAK_GLASS=1`
  - `ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT=<RFC3339 UTC>`
  - `ARIA_LEARNING_BREAK_GLASS_REASON=<ticket/incident reference>`
  - `ARIA_LEARNING_BREAK_GLASS_OPERATOR=<identified operator>`
- CI is blocked by default unless:
  - `ARIA_LEARNING_BREAK_GLASS_DRILL=1`
- Max TTL enforced (`learning_artifacts.break_glass.max_ttl_minutes`).
- Controlled unsigned drills remain available in explicit local/test environments. Break-glass is not authority to introduce an unsigned artifact into a protected canary/staged/final rollout. Emergency rollback is a separate existing control; this change adds no new execution permission. Release artifact attestations are separate from runtime learning HMAC; the Phase4/5 configured-key-reference gate is not proof of actual runtime key material or signing.

## Mandatory Audit Outputs
- JSONL audit log:
  - `outputs/master_pipeline_evidence/phase6_1_break_glass_audit.jsonl`
- Evidence manifest:
  - `outputs/master_pipeline_evidence/phase6_1_break_glass_manifest.json`

## Validation Commands
- Strict check:
  - `python scripts/ci/check_phase6_learning_gates.py --repo-root .`
- Production hardening check:
  - `python scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .`
