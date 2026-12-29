# Phase 06 Validator Contracts

## Artifact Validator
- Exists + minimum size checks
- JSON schema sanity checks on required fields
- Output evidence: `artifacts/validators/artifact/*.json`

## Kafka Trace Validator
- Envelope integrity (`event_type`, `run_id`, `correlation_id`, `tenant_id`, `idempotency_key`, `timestamp`)
- Required event sequence and uniqueness checks
- Output evidence: `artifacts/validators/kafka/*.json`

## WS Event Validator
- Required WS lifecycle sequence
- Must-appear-before-terminal checks
- Duplicate terminal prevention checks
- Output evidence: `artifacts/validators/ws/*.json`

## DB State Validator
- Required terminal fields
- Tenant consistency checks
- Cross-layer alignment to Kafka/WS terminal events
- Output evidence: `artifacts/validators/db/*.json`
