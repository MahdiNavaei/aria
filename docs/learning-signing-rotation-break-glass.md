# Learning Signing Rotation and Break-Glass Policy

## Scope
Applies to artifact signing/verification in learning promotion pipelines.

## Supported Signing Sources
- Self-managed key references
- Key URI schemes compatible with cosign-style key management:
  - `awskms://`, `gcpkms://`, `azurekms://`, `hashivault://`, `k8s://`, `file://`, `env://`

## Required Production Controls
- `learning_artifacts.signing.enabled=true`
- `learning_artifacts.signing.required_in_production=true`
- `ARIA_SIGNING_KEY_REF` and `ARIA_LEARNING_SIGNING_SECRET` must be present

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
- CI is blocked by default unless:
  - `ARIA_LEARNING_BREAK_GLASS_DRILL=1`
- Max TTL enforced (`learning_artifacts.break_glass.max_ttl_minutes`).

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
