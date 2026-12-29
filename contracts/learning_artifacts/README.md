# Learning Artifacts Contracts (Phase 6)

This folder defines governance contracts for rollbackable/auditable learning artifacts.

## Files
- `promotion_policy.yml`: canonical state machine + promotion/rollback gates.
- `retention_policy.yml`: tiered evidence retention policy (hot/warm/archive).
- `artifact_manifest.schema.json`: JSON Schema for `artifacts/manifest.json`.

## Guarantees
- Production default keeps auto-apply disabled.
- PolicyPatch promotion requires judge + regression + canary.
- Rollback triggers are explicitly configured and auditable.
- Retention policy enforces deterministic digest + audit metadata persistence.

