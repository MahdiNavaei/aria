# Schema Change Note — 2026-02-21 (Phase 2.5 Reliability IDs)

## Summary
`contracts/event_envelope/v1/event_envelope.schema.json` now requires:
- `operation_id`
- `action_id`
- `idempotency_key`

This change supports deterministic replay/idempotency semantics under at-least-once delivery.

## Consumer Rollout
Upgrade consumers before producers. Consumer-first rollout is mandatory for BACKWARD/BACKWARD_TRANSITIVE governance:
1. Deploy consumers that can read/normalize these fields.
2. Validate ingestion on staging with strict envelope validation.
3. Confirm no DLQ increase from legacy messages.

## Producer Rollout
After consumer rollout verification:
1. Deploy producers with explicit IDs.
2. Enable strict-mode enforcement in test/dev.
3. Roll to production gradually with envelope warnings monitored.

## Verification
Run:
```powershell
python scripts/schema_check.py --repo-root .
python -m pytest tests/unit/events/test_envelope_contract.py -q
python -m pytest tests/integration/test_kafka_envelope_roundtrip.py -q
```

