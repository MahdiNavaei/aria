# Phase 3 Retry Stream

## Purpose
Phase 3 introduces a governed retry stream separated from DLQ:

- `aria.retry.t1`
- `aria.retry.t2`
- `aria.retry.t3`

This flow is only for transient failures. Validation/policy failures route directly to `dlq.v1`.

## Routing Contract

1. Consumer classifies failure type.
2. Transient failures route to tiered retry topics.
3. Headers are canonicalized:
   - `aria_original_event_ts_ms`
   - `aria_retry_tier`
   - `aria_retry_attempt`
   - `aria_order_key` (when ordering is required)
4. Retry delay uses `aria_original_event_ts_ms` to preserve original age.
5. Tier exhausted routes to `dlq.v1`.
6. Successful processing from retry topics emits tombstone records for compaction-friendly cleanup.

## Ordered Retry
When `teacher_judge.retry.ordered.enabled=true`, same `order_key` events are serialized:

1. First failing event marks the order-key retry barrier.
2. Following same-key events are redirected to retry stream until barrier drains.
3. Barrier clears after successful ack/drain.

## Safety and Determinism

- Retry stream never replaces idempotency or effect ledger checks.
- DLQ remains the terminal sink for unrecoverable failures.
- Retries are classified with low-cardinality reason codes.

