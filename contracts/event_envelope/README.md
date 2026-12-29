# Event Envelope Contract

This directory stores the canonical envelope schema used by ARIA runtime events.

- Current version: `v1`
- Canonical strategy: payload carries full context; `traceparent` and `tracestate` are mirrored into Kafka headers.
- Backward compatibility: `produced_at` is retained while `created_at` is mandatory.

## Trace Semantics
Runtime trace handling follows strict sanitization:
- `traceparent` must be valid W3C format (`00-<32hex>-<16hex>-<2hex>`, lowercase, non-zero ids).
- If `traceparent` is invalid:
  - `traceparent` is ignored,
  - `tracestate` is dropped,
  - attached baggage is dropped for safety.

This behavior is implemented in:
- `src/aria/core/events/trace_context.py`
- `src/aria/core/events/envelope_contract.py`

## Baggage Policy
Baggage propagation is policy-controlled via:
- `contracts/trace/baggage-allowlist.yml`

Boundary defaults are conservative (`clear`) and require explicit allowlisting.

Validation entrypoints:

- Runtime: `src/aria/core/events/envelope_contract.py`
- Producer enforcement: `src/aria/adapters/kafka/event_bus.py`
- Consumer enforcement: `src/aria/adapters/kafka/consumer.py`

## Reliability IDs (Phase 2.5)
In strict runtime modes, envelopes are required to carry:
- `operation_id`
- `action_id`
- `idempotency_key`

Normalizer behavior:
- Missing values are derived deterministically when possible.
- In strict mode, unresolved identifiers fail validation.
