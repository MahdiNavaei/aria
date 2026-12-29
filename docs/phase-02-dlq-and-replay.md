# Phase 2 DLQ and Replay

## DLQ Strategy
- Topic: existing unified `dlq.v1`.
- Producer path: `EventConsumer._send_to_dlq`.
- Payload model includes:
  - full original envelope
  - failure classification
  - error type + redacted summary + fingerprint
  - normalized payload digest for grouping
  - retry history
  - handler version

## Quarantine Strategy
- Run-level quarantine state in Redis cache:
  - key: `reliability:quarantine:<run_id>`
  - records failure count, quarantine flag, reason, timestamps.
- Behavior:
  - repeated failures mark run as quarantined.
  - quarantined runs are routed to DLQ until cleared.
  - success path clears quarantine state.

## Replay Procedure
- CLI: `python scripts/replay_cli.py`
- Safety gate (mandatory):
  - `--confirm` is required for `--apply` mode.
- Modes:
  - `--mode dry-run`: validate envelope + inspect ledger, no side-effect.
  - `--mode shadow`: simulate replay path, no side-effect.
  - `--mode apply --confirm`: publish replay event with guardrails.

## Safe Replay Rules
- Replay does not bypass idempotency:
  - same logical operation key remains deduped.
- Duplicate replay attempts of same operation do not re-apply side-effects.
- Irreversible actions are denied by default unless `--allow-irreversible` is explicitly provided.
- Replay is operator-initiated and explicit.

## Phase 2.5 Hardening Addendum (Updated)
- DLQ payload now carries `failure_class`, `reason_code`, stable fingerprint, `payload_digest`, and build/consumer metadata.
- Fingerprint includes normalized payload digest (volatile/high-cardinality fields removed) to improve triage grouping quality.
- Added `scripts/dlq_stats.py` for triage grouping and JSON export.
- Replay CLI hardened with `dry-run`, `shadow`, `apply --confirm`, irreversible guard, and per-tenant throttling.
- Added integration proof for rebalance-style duplicate delivery to ensure no duplicate side-effect after commit boundary.
