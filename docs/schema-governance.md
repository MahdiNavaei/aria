# Schema Governance

## Purpose
This document defines JSON Schema governance for ARIA Kafka payload contracts and the operational rollout discipline for schema changes.

## Defaults
- Default compatibility: `BACKWARD`
- Sensitive topic compatibility: `BACKWARD_TRANSITIVE`
- Envelope policy: payload-canonical envelope with trace context mirrored in Kafka headers.

## Sensitive Topic Rules
Sensitive topics include HITL actions, judge requests/verdicts, and learning policy patches. Any schema change on sensitive topics must remain backward transitive and include explicit version folder updates.

## Versioning Rules
1. Every topic schema lives under `contracts/kafka/schemas/<topic>/vN/schema.json`.
2. Schema changes require new version folder (`vN+1`) when breaking semantics are introduced.
3. Compatibility checks run in CI via:
   - `scripts/schema_check.py`
   - `scripts/schema_register_dry_run.py`

## Order of Upgrading Clients
For `BACKWARD` and `BACKWARD_TRANSITIVE` compatibility modes, ARIA uses a strict **consumer-first** upgrade order.

Rule:
1. Upgrade all consumers first.
2. Verify consumers can read both old and new schema versions.
3. Only then roll out producers that emit the new schema.

Rationale:
- Backward compatibility guarantees new consumers can read old messages.
- It does **not** guarantee old consumers can parse newly produced messages.

## Practical Rollout Checklist
1. Create/Update schema version folder and run `python scripts/schema_check.py --repo-root .`.
2. Add an upgrade note under `docs/schema-changes/YYYY-MM-DD*.md` using `docs/schema-changes/TEMPLATE.md`.
3. Deploy consumer changes first and verify production-like consume behavior.
4. Run registry dry-run check (`python scripts/schema_register_dry_run.py --repo-root .`).
5. Roll out producer changes only after step 3 and 4 pass.
6. Monitor envelope validation metrics and DLQ signals during rollout.

## CI Enforcement
`scripts/schema_check.py` enforces:
- schema JSON validity,
- topic/policy coverage,
- version bump checks,
- **schema upgrade-order guard**: when schema files change, a `docs/schema-changes/*.md` note with consumer-first rollout sections is mandatory.

This guard is executed by the `phase0/schema_governance_check` required check.

## Runtime Enforcement
- Producer-side envelope validation: `src/aria/adapters/kafka/event_bus.py`
- Consumer-side envelope validation and DLQ routing: `src/aria/adapters/kafka/consumer.py`
- Envelope contract model and trace headers: `src/aria/core/events/envelope_contract.py`
