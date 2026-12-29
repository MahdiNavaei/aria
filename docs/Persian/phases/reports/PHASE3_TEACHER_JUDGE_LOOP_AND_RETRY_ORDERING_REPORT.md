# PHASE3_TEACHER_JUDGE_LOOP_AND_RETRY_ORDERING_REPORT

## 1. Executive Summary
Phase 3 (v2) for Teacher/Judge loop, retry stream, ordered retry, and telemetry hardening is implemented and verified on `D:\Projects\WorkFinder` with additive/non-destructive changes.

Key outcomes:
- Teacher/Judge governance hardened (trigger taxonomy, ladder + mode matrix, connector idempotency, redaction fail-closed).
- Retry stream tiers (`aria.retry.t1/t2/t3`) and runtime headers enforced end-to-end.
- Ordered retry barrier added with Redis-backed state APIs and consumer integration.
- Breaker transition telemetry and measured open duration instrumentation expanded.
- Governance parity checks (Phase0/1/2.5) remained green.

## 2. Scope, Constraints, and Locked Decisions
- Repository: `D:\Projects\WorkFinder`
- Capability policy: no capability removal/disablement.
- Connector mode: `Stub-first + Real Opt-in` (`ARIA_TJ_REAL_CONNECTOR=1` enables real judge adapter path).
- Changes focused on:
  - `src/aria/core/teacher_judge/**`
  - `src/aria/core/reliability/**`
  - `src/aria/adapters/kafka/**`
  - `src/aria/adapters/redis/state_store.py`
  - contracts/tests/docs.

## 3. Grounded Baseline Findings (Before Phase 3 Closure)
- Teacher/Judge modules existed but lacked complete runtime-governed retry/ordering semantics.
- Retry stream separation from DLQ existed conceptually but was incomplete for global retry-attempt semantics.
- Ordered retry barrier behavior was not fully wired in consumer+store for same-key sequencing.
- Phase 3 report and aligned Persian phase docs were not complete.

## 4. D1 Trigger Taxonomy + Severity + Ladder Hardening
Implemented:
- Low-cardinality trigger reason-codes + deterministic evidence refs in:
  - `src/aria/core/teacher_judge/triggers.py`
- Canonical ladder stage model and mode-aware governance in:
  - `src/aria/core/teacher_judge/ladder.py`
- Mode/action policy resolver in:
  - `src/aria/core/teacher_judge/modes.py`

Behavior:
- Two judge rejections enforce deterministic terminal escalation (`ASK_USER` or `SAFE_STOP` by mode policy).
- Runtime budgets exposed via `DecisionLadder.default_state()`.

Evidence tests:
- `tests/unit/teacher_judge/test_triggers_phase3.py`
- `tests/unit/teacher_judge/test_ladder_phase3.py`
- `tests/integration/test_phase3_high_impact_gate_modes.py`

## 5. D2 Feature-Flag + Operating Modes Matrix
Implemented typed config surface:
- `src/aria/config/teacher_judge.py`
- `config/teacher_judge.yaml`
- `src/aria/config/settings.py` env wiring for:
  - `ARIA_MODE`
  - teacher/judge enable+mode+budget flags
  - `LEARNING_APPLY_MODE`
  - ordered retry flags.

Runtime mapping:
- safe: strict confirmation/judge gating.
- normal: guarded defaults.
- autonomous: explicit override-driven relaxation.

Evidence tests:
- `tests/unit/teacher_judge/test_modes_phase3.py`
- `tests/integration/test_phase3_high_impact_gate_modes.py`

## 6. D3 Kafka Contract Runtime Alignment
Topic/runtime alignment completed for retry tiers and teacher/judge/learning:
- `src/aria/core/teacher_judge/kafka_contracts.py`
- `src/aria/adapters/kafka/topics.py`
- `contracts/kafka/topics.yml`
- `contracts/kafka/compatibility_policy.yml`
- `contracts/kafka/schemas/aria.retry.t1/v1/schema.json`
- `contracts/kafka/schemas/aria.retry.t2/v1/schema.json`
- `contracts/kafka/schemas/aria.retry.t3/v1/schema.json`

Headers standardized:
- `aria_original_event_ts_ms`
- `aria_retry_tier`
- `aria_retry_attempt`
- `aria_order_key`

Evidence tests:
- `tests/unit/scripts/test_phase3_schema_topic_alignment.py`
- `tests/integration/test_phase3_retry_stream_vs_dlq.py`

## 7. D4 Redaction + Minimum-Necessary Context Gate
Rule-driven redaction and fail-closed validation:
- `contracts/teacher_judge/redaction_rules.yml`
- `src/aria/core/teacher_judge/redaction.py`
- `src/aria/core/teacher_judge/adapters.py`

Enforcement:
- If request redaction validation fails, adapter builders fail closed.
- Mini pipeline returns safe fallback (`ask_user_redaction_validation_failed`) on adapter redaction errors.

Evidence tests:
- `tests/unit/teacher_judge/test_redaction_rules_phase3.py`
- `tests/unit/teacher_judge/test_adapters_redaction.py`

## 8. D5 Connectors: Read-Only, Cost-Aware, Idempotent
Hardening:
- Connector response dedupe cache (idempotency-key based) in:
  - `src/aria/core/teacher_judge/adapters.py`
- Default execution path is stub-based; real connector is explicit opt-in:
  - `src/aria/core/teacher_judge/pipeline.py`

Guarantees:
- Connectors remain critique/verdict emitters only.
- No Brain mutation/planning delegation to connectors.

Evidence tests:
- `tests/unit/teacher_judge/test_connector_idempotency_phase3.py`
- `tests/e2e/test_phase3_teacher_judge_stub_to_real_optin.py`
- `tests/integration/test_phase3_teacher_timeout_ladder_fallback.py`

## 9. D6 Learning Artifact Pipeline (Judge-Gated + Rollbackable)
Implemented/extended:
- Candidate trilogy and mode-specific behavior in:
  - `src/aria/core/teacher_judge/learning.py`
- Apply modes:
  - `off`
  - `shadow`
  - `manual_pr`
  - `auto_flagged_rollout`
- Rollout events enriched with explicit reason codes.

Evidence tests:
- `tests/unit/teacher_judge/test_learning_apply_modes_phase3.py`
- `tests/integration/test_phase3_replay_no_double_learning_apply.py`

## 10. D7 IRREVERSIBLE_WRITE + Replay Safety
Replay-safety guarantees:
- Learning apply uses deterministic `stable_id` and index-based idempotent replay behavior.
- Replays of accepted artifacts do not double-apply outputs.
- Existing reliability/effect-ledger gates remain active and unchanged.

Evidence:
- `tests/integration/test_phase3_replay_no_double_learning_apply.py`
- Governance parity script:
  - `scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`

## 11. D8 Retry Stream vs DLQ (Tiered Retry Topics)
Implemented end-to-end in consumer:
- `src/aria/adapters/kafka/consumer.py`
- `src/aria/core/reliability/retry_stream.py`

Behavior:
- Unrecoverable (`VALIDATION/POLICY`) -> `dlq.v1`
- Transient -> tiered retry topics.
- Global retry-attempt propagated via headers; no reset-to-1 bug on re-consume.
- Success on retry topics emits tombstone.

Reference doc:
- `Docs/phase-03-retry-stream.md`

Evidence tests:
- `tests/unit/core/reliability/test_retry_stream_classifier.py`
- `tests/unit/core/reliability/test_retry_stream_tier_headers.py`
- `tests/integration/test_phase3_retry_stream_vs_dlq.py`

## 12. D9 Ordered Retry (order_key Barrier)
Implemented:
- Ordered barrier primitive:
  - `src/aria/core/reliability/ordered_retry.py`
- Redis state methods (in-memory + redis store):
  - `src/aria/adapters/redis/state_store.py`
    - `mark_order_key_in_retry`
    - `is_order_key_in_retry`
    - `append_order_key_pending_event`
    - `order_key_pending_count`
    - `drain_order_key_pending`
    - `clear_order_key_retry`
- Consumer wiring for redirect/ack/clear semantics:
  - `src/aria/adapters/kafka/consumer.py`

Evidence tests:
- `tests/unit/core/reliability/test_ordered_retry_barrier.py`
- `tests/integration/test_phase3_ordered_retry_preserves_order.py`

## 13. D10 Breaker Telemetry + D11 OTel Messaging Finalization
Breaker telemetry hardening:
- State transition recording + event-code logging:
  - `src/aria/adapters/kafka/consumer.py`
- Metrics:
  - `breaker_state_changes_total`
  - `breaker_open_duration_seconds`
  - `breaker_failure_rate`
  - bulkhead metrics
  - in `src/aria/core/reliability/metrics.py`

OTel stability remained intact:
- Semconv opt-in behavior and span-link handling preserved and extended by tests.

Evidence tests:
- `tests/unit/core/reliability/test_breaker_transition_events.py`
- `tests/integration/test_phase3_breaker_telemetry_events.py`
- `tests/unit/core/reliability/test_otel_messaging.py`
- `tests/unit/core/reliability/test_otel_messaging_phase3.py`

## 14. Verification Evidence, Gate Parity, Risks, and Next Actions
### 14.1 Executed Commands and Results
1. `.\.venv\Scripts\python.exe -m pytest tests/unit/teacher_judge tests/unit/core/reliability tests/unit/scripts/test_phase3_schema_topic_alignment.py -q`
   - Result: `91 passed`
2. `.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase3_teacher_judge_loop_on_demand.py tests/integration/test_phase3_high_impact_gate_modes.py tests/integration/test_phase3_replay_no_double_learning_apply.py tests/integration/test_phase3_retry_stream_vs_dlq.py tests/integration/test_phase3_ordered_retry_preserves_order.py tests/integration/test_phase3_teacher_timeout_ladder_fallback.py tests/integration/test_phase3_breaker_telemetry_events.py -q`
   - Result: `8 passed`
3. `$env:ARIA_TJ_REAL_CONNECTOR='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase3_teacher_judge_stub_to_real_optin.py -q -m e2e`
   - Result: `2 passed`
4. Governance parity:
   - `.\.venv\Scripts\python.exe scripts/schema_check.py --repo-root .`
   - `.\.venv\Scripts\python.exe scripts/ci/check_topic_ownership.py --repo-root .`
   - `.\.venv\Scripts\python.exe scripts/capability_smoke_check.py --repo-root .`
   - `.\.venv\Scripts\python.exe scripts/ci/check_capability_presence.py --repo-root .`
   - `.\.venv\Scripts\python.exe scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`
   - `.\.venv\Scripts\python.exe scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence`
   - Result: all pass

### 14.2 Hard Acceptance Gates Status
- Teacher/Judge read-only boundary: PASS
- Brain remains sole mutation owner: PASS
- Trigger ladder budget + reject cutoff deterministic behavior: PASS
- Retry stream vs DLQ separation with canonical headers: PASS
- Ordered retry preserves same-key ordering: PASS
- No duplicate learning apply on replay: PASS
- Breaker transition telemetry emitted: PASS
- OTel semconv/links behavior verified: PASS
- Phase0/1/2.5 gate parity maintained: PASS

### 14.3 Persian Docs Sync
Updated:
- `Docs/Persian/phases/phase-01-events-data.md`
- `Docs/Persian/phases/phase-07-learning.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-18-deterministic-replay.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`
- `Docs/Persian/phases/PHASE3_DOC_SYNC_REPORT.md`

### 14.4 Remaining Risks / Follow-ups (Phase 4 Input)
1. Real teacher/judge connector latency/cost drift under sustained load.
2. Ordered retry queue pressure for hot `order_key` partitions.
3. Tombstone compaction behavior differences across local Redpanda vs production Kafka.
4. Full traffic replay with chaos injection in Phase 4 production-like environment.

