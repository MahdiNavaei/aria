# Phase 01 Mandatory Issue Resolution

Date: 2026-02-20

## Fixed issues

1. Qdrant startup failure on persisted data
- Root cause: compose pinned `qdrant:v1.7.4` while persisted volume schema was newer.
- Fix: upgrade compose image to `qdrant:v1.16.2`.
- Validation: `docker compose ps` healthy.

2. Infrastructure hardening gaps in compose
- Root cause: no explicit restart policy/resource limits/security options.
- Fix: added `restart: unless-stopped`, CPU/memory limits, and `no-new-privileges:true` for infra services.
- Validation: inspect summary confirms applied settings.

3. RedisInsight false unhealthy state
- Root cause: healthcheck used `curl` (missing in image) and `localhost` resolution mismatch.
- Fix: switched healthcheck to `wget` and `127.0.0.1`.
- Validation: service health transitioned to `healthy`.

4. WebSocket regression test contract mismatch
- Root cause: stale test expected `generic -> desktop`, runtime preserves `generic` for respond-only.
- Fix: updated test expectation/name in `tests/integration/test_websocket.py`.
- Validation: regression suite passed.

5. Kafka producer idempotency gap
- Root cause: producer config lacked broker-level idempotence.
- Fix: enabled `enable_idempotence=True` and `acks='all'`.
- Validation: Kafka adapter + teacher/judge Kafka tests passed.

## Regression validation

- Targeted reruns passed.
- Consolidated regression suite passed: `63/63`.

## Evidence files

- `phase-01-kafka-tests-rerun.txt`
- `phase-01-regression-suite.txt`
- `phase-01-compose-ps-final.txt`
- `phase-01-container-summary-after-fix.json`
