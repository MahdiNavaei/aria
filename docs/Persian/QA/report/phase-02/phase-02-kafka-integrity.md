# Phase 02 - Kafka Integrity

## 1) Evidence Inputs

Primary Kafka artifacts:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/configs/kafka_runtime_config.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/configs/event_bus_runtime_config.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/configs/producer_semantics.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/topic-dumps/topic_specs.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/topic-dumps/event_type_topic_map.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/lag/lag_snapshot.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/kafka/dlq/dlq_contract.json`
- Hash ledger: `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_rerun_summary.json`

Test evidence logs:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_unit.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_kafka.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_kafka_dlq_rerun.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_unit_dlq.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_topic_ownership.log`

## 2) Runtime Config Baseline

| Config | Observed Value | Evidence |
|---|---|---|
| Producer idempotence | `enable_idempotence=true` | `producer_semantics.json` + `src/aria/adapters/kafka/event_bus.py:113` |
| Producer ack policy | `acks=all` | `producer_semantics.json` + `src/aria/adapters/kafka/event_bus.py:114` |
| Publish retry default | `3` | `producer_semantics.json` + `src/aria/adapters/kafka/event_bus.py:230` |
| Strict envelope mode | `envelope_strict_mode=true` | `kafka_runtime_config.json` |
| Legacy envelope acceptance | `allow_legacy_envelope=false` | `kafka_runtime_config.json` |
| Auto offset reset | `earliest` | `kafka_runtime_config.json` |

Topic inventory summary:
- `topic_count=23`
- `dlq_topic=dlq.v1`
- Evidence: `topic_specs.json`

## 3) Deterministic Simulation/Test Matrix

| Test / Check | Result | Evidence |
|---|---|---|
| Unit: publish retry + idempotent event key | PASS | `tests/unit/adapters/test_kafka_event_bus.py`, log `phase02_suite_unit.log` |
| Integration: envelope roundtrip + trace context | PASS | `tests/integration/test_kafka_envelope_roundtrip.py`, `tests/integration/test_kafka_trace_context_policy.py`, log `phase02_suite_integration_kafka.log` |
| Integration: duplicate delivery after rebalance | PASS | `tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py`, log `phase02_suite_integration_kafka.log` |
| Integration: retry-stream vs DLQ + poison routing + replay no double effect | PASS | `phase02_suite_integration_kafka_dlq_rerun.log` |
| Unit: DLQ payload enrichment contract | PASS | `tests/unit/core/reliability/test_dlq_router.py`, log `phase02_suite_unit_dlq.log` |
| Governance: topic ownership / no undeclared topic writes | PASS | `scripts/ci/check_topic_ownership.py`, log `phase02_topic_ownership.log` |

## 4) Kafka Invariants (K1..K6)

| Invariant | Result | Evidence |
|---|---|---|
| K1 Producer idempotency enabled or deterministic dedupe exists | PASS | `enable_idempotence=true`; dedupe by `event_key` in `src/aria/adapters/kafka/event_bus.py:215`; unit test `test_publish_to_topic_is_idempotent_by_event_key` |
| K2 Retry safety (no duplicate downstream side effects) | PASS | Publish retry loop in `src/aria/adapters/kafka/event_bus.py:230`; consumer retry/DLQ routing in `src/aria/adapters/kafka/consumer.py:549`; dedupe side-effect tests in `phase02_suite_integration_kafka.log` |
| K3 No duplicate consumption side effects for same idempotency key | PASS | `tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py` asserts side-effect counter `==1`; log `phase02_suite_integration_kafka.log` |
| K4 No ghost topic writes (allowed producers/topics only) | PASS | Static event->topic map in `event_type_topic_map.json`; ownership validation output `{ "pass": true, "missing_topics": [] }` in `phase02_topic_ownership.log` |
| K5 Correlation integrity (`correlation_id`, `run_id`, trace headers) | PASS | `tests/integration/test_kafka_envelope_roundtrip.py` + `test_kafka_trace_context_policy.py`; strict-mode reject and lenient-mode sanitize behavior validated |
| K6 DLQ/quarantine correctness with enriched context | PASS | `_send_to_dlq` + `build_dlq_event` code paths (`src/aria/adapters/kafka/consumer.py:510`, `src/aria/core/reliability/dlq_router.py:176`); integration + unit DLQ tests and logs |

## 5) Findings and Fixes in this Workstream

- `P2-002` (MEDIUM): batch-order flake in DLQ replay test due global circuit-breaker state leakage.
  - Before: `phase02_suite_integration_kafka_dlq.log` (1 failed).
  - After: `phase02_suite_integration_kafka_dlq_rerun.log` (3 passed) after deterministic reset in test setup.

## 6) Recommendations (Non-Blocking)

1. Replace `lag_snapshot.json` deterministic placeholder with a bounded live lag probe in CI environments where Kafka is available.
2. Add producer-identity allowlist assertion at runtime (not only mapping/ownership checks) for stricter K4 defense-in-depth.
3. Keep `phase02_suite_integration_kafka_dlq_rerun.log` in CI as a grouped anti-flake gate.

## 7) Verdict

Kafka integrity result: **PASS**.
All mandatory Kafka invariants `K1..K6` are evidenced with config snapshots, code-path references, and deterministic tests.
