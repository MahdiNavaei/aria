# Schema Change Note

Date: `2026-02-21`
Owner: `@aria-data-plane-maintainers`
Affected Subjects: `event envelope trace context processing`

## Summary
- Added strict trace-context sanitization and boundary baggage policy enforcement for Kafka headers/payload handling.

## Consumer Rollout
- **Consumer-first:** deploy consumers with sanitization support before producer-side strict publishing.
- Confirm consumer logs show sanitized invalid trace inputs are handled deterministically.

## Producer Rollout
- After consumer rollout verification, deploy producers with the same sanitization path enabled.
- Keep `KAFKA_ALLOW_LEGACY_ENVELOPE=true` as temporary fallback only if unexpected legacy traffic is observed.

## Verification
- Run `python scripts/schema_check.py --repo-root .`
- Run `python -m pytest tests/unit/events/test_trace_context_sanitization.py tests/integration/test_kafka_trace_context_policy.py -q`
- Confirm no leaked `tracestate` from invalid `traceparent` in consumed events.

## Rollback Plan
- Revert producer deployment and temporarily enable legacy envelope mode while preserving sanitizer code paths.
