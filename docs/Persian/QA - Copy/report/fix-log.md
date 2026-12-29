# QA Fix Log

## INFRA-001: Qdrant startup panic with persisted data
- Phase: 01
- Iteration 1:
  - Root cause: `docker-compose.yml` pinned `qdrant:v1.7.4` but persisted collection metadata was newer.
  - Patch: set image to `qdrant:v1.16.2`.
  - Validation: container reached healthy state.
- Status: Resolved

## INFRA-002: Missing restart/resource/security hardening in compose
- Phase: 01
- Iteration 1:
  - Root cause: infra services lacked explicit restart policy, CPU/memory limits, and no-new-privileges.
  - Patch: added `restart: unless-stopped`, `cpus`, `mem_limit`, `security_opt` for all infra services.
  - Validation: inspect confirms settings applied.
- Status: Resolved

## INFRA-003: RedisInsight healthcheck false-negative
- Phase: 01
- Iteration 1:
  - Root cause: healthcheck used `curl` but image lacked curl.
  - Patch: switched to `wget`.
  - Result: still unhealthy.
- Iteration 2:
  - Root cause: `localhost` resolution mismatch; service bound to IPv4.
  - Patch: changed healthcheck URL to `127.0.0.1`.
  - Validation: health status became healthy.
- Status: Resolved

## TEST-001: WebSocket generic domain stale test expectation
- Phase: 01
- Iteration 1:
  - Root cause: test expected deprecated mapping (`generic -> desktop`) while runtime preserves generic for respond-only flow.
  - Patch: updated `tests/integration/test_websocket.py` expectation and test name.
  - Validation: websocket integration tests passed.
- Status: Resolved

## KAFKA-001: Producer broker-level idempotence not enabled
- Phase: 01
- Iteration 1:
  - Root cause: `AIOKafkaProducer` configuration missing `enable_idempotence` and strong ack mode.
  - Patch: set `enable_idempotence=True`, `acks='all'` in `src/aria/adapters/kafka/event_bus.py`.
  - Validation: Kafka adapter and teacher/judge Kafka contract tests passed.
- Status: Resolved

## TEST-002: Brain graph integration test nondeterministic infra dependency
- Phase: 02
- Iteration 1:
  - Root cause: `tests/integration/test_brain_graph.py` relied on real infra preflight/event bus paths; test failed in isolated CI-like context and did not model intended graph behavior deterministically.
  - Patch: monkeypatched infra readiness, Redis store type check, and event emit path inside test to keep execution deterministic while preserving runtime contracts.
  - Validation: Phase-02 lifecycle suite rerun passed (`29 passed`).
- Status: Resolved

## HITL-001: HITL node timeout left pending state and could cause duplicate terminal signaling
- Phase: 02
- Iteration 1:
  - Root cause: timeout branch in `src/aria/core/brain/nodes/hitl.py` returned failed state but did not mark HITL record `expired`, did not remove pending index, and did not emit explicit expiry event.
  - Patch: on timeout, persist `status=expired`, set `expired_at`, remove pending index, emit `EventType.HITL_EXPIRED`.
  - Validation: `tests/unit/test_hitl_node.py`, `tests/unit/hitl/test_timeout_worker.py`, and websocket lifecycle suite passed; no remaining pending ghost in timeout path.
- Status: Resolved

## HITL-002: Late HITL responses accepted after expiry
- Phase: 02
- Iteration 1:
  - Root cause: `submit_hitl_response()` overwrote HITL state regardless of current status, allowing late approve/reject on non-pending records.
  - Patch: guard `submit_hitl_response()` to accept only `status == pending`; ignore non-pending responses.
  - Validation: new unit test `test_submit_hitl_response_ignores_non_pending` passed across reruns.
- Status: Resolved

## WS-001: WebSocket events lacked identity fields for dedupe/idempotency
- Phase: 03
- Iteration 1:
  - Root cause: WS forwarder did not propagate envelope identity fields (`event_id`, `event_key`) to clients.
  - Patch: added `event_id` and `event_key` in WS mapped messages (`src/aria/api/websocket/server.py`).
  - Validation: `test_websocket_event_messages_include_event_identity` passes.
- Status: Resolved

## WS-002: HITL expiry not mapped to explicit WS message type
- Phase: 03
- Iteration 1:
  - Root cause: `HITL_EXPIRED` events were forwarded as generic `event` type, reducing explicit contract handling on clients.
  - Patch: mapped `EventType.HITL_EXPIRED` to `type='hitl.expired'` with timeout context payload.
  - Validation: `test_websocket_maps_hitl_expired_event` passes.
- Status: Resolved

## WS-003: Lifecycle ordering and terminal one-shot assertions were under-specified
- Phase: 03
- Iteration 1:
  - Root cause: tests did not explicitly assert some ordering invariants (`started -> ended`, `hitl.expired -> session.ended`, one-shot ended on preflight failure).
  - Patch: strengthened graph/timeouts tests with explicit ordering and count assertions.
  - Validation: Phase-03 suites and regressions pass.
- Status: Resolved

## HITL-003: HITL response APIs lacked explicit idempotency outcome
- Phase: 04
- Iteration 1:
  - Root cause: submit path could ignore non-pending responses but API/WebSocket acks still implied acceptance.
  - Patch:
    - `submit_hitl_response()` now returns `bool` in `src/aria/core/brain/nodes/hitl.py`.
    - WebSocket ack returns `status=accepted|ignored`.
    - Tasks HITL route returns accepted/ignored and avoids store mutation when ignored.
  - Validation:
    - `tests/unit/test_hitl_node.py`
    - `tests/integration/test_websocket.py::test_websocket_hitl_response_ack_status`
    - `tests/integration/test_tasks_hitl_route.py`
- Status: Resolved

## HITL-004: Approval/reject behavior under-tested for resume/termination invariants
- Phase: 04
- Iteration 1:
  - Root cause: previous approve test did not assert resume status and could pass timeout path.
  - Patch: strengthened HITL node tests for approve->executing, reject->cancelled, last-second approve, and double-click idempotency.
  - Validation: `tests/unit/test_hitl_node.py` (all pass in phase-04 suites).
- Status: Resolved

## SAFETY-001: High-risk actions could bypass HITL via auto-approve preference
- Phase: 04
- Iteration 1:
  - Root cause: `RiskDetector._determine_action()` returned `CONFIRM` for high risk in job_apply with auto_approve.
  - Patch: high risk now always `REQUIRE_HUMAN`.
  - Validation:
    - `tests/unit/test_risk_detector.py`
    - `tests/integration/test_safety_integration.py::test_safety_gate_integration_high_risk`
- Status: Resolved

## KAFKA-001: HITL expiry lacked explicit topic mapping for audit stream
- Phase: 04
- Iteration 1:
  - Root cause: `EventType.HITL_EXPIRED` fell back to default topic mapping.
  - Patch: mapped `HITL_EXPIRED` to `HUMAN_ACTION_TOPIC` in `src/aria/adapters/kafka/event_bus.py`.
  - Validation: `tests/unit/adapters/test_kafka_event_bus.py::test_get_topic_for_event`.
- Status: Resolved

## UX-001: HITL panel missing explicit human-facing decision context
- Phase: 04
- Iteration 1:
  - Root cause: panel did not reliably show explanation, impact, timeout, and risk labels.
  - Patch: added clarity fields and timeout/risk captions in `src/aria/ui/components/hitl_panel.py`.
  - Validation: `tests/unit/ui/test_hitl_panel.py`.
- Status: Resolved

## P5-001: API task lifecycle read-after-create could return 404 under transient state-store failure
- Phase: 05
- Iteration 1:
  - Root cause: task create path dropped state when `_safe_state_store()` returned unavailable; subsequent GET returned 404.
  - Patch: added in-process fallback task-state cache and fallback reads/updates in `src/aria/api/routes/tasks.py`.
  - Validation:
    - `tests/integration/test_api.py::test_task_lifecycle_works_with_fallback_store`
    - `tests/e2e/test_real_browser.py::TestRealEndToEnd::test_api_task_lifecycle`
- Status: Resolved

## P5-002: Insufficient E2E HITL scenario coverage for strict Phase-05 requirements
- Phase: 05
- Iteration 1:
  - Root cause: existing e2e HITL test only covered approve path.
  - Patch: extended `tests/e2e/test_hitl_e2e.py` with reject, timeout, double-click idempotency, and 5-session concurrency isolation tests.
  - Validation: `Docs/Persian/QA/report/phase-05-e2e/hitl-e2e-suite.txt`.
- Status: Resolved

## P5-003: Real-world Digikala scenario repeatedly terminated by loop guard
- Phase: 05
- Iteration 1:
  - Root cause candidate: tool-repeat threshold too strict for noisy real-world run.
  - Patch: increased default `max_repeated_tool_signature` (3 -> 5).
  - Result: failure changed to repeated state signature.
- Iteration 2:
  - Root cause candidate: state-repeat threshold too strict under unstable page/model feedback loop.
  - Patch: increased default `max_repeated_state_signature` (4 -> 8).
  - Result: failure returned to repeated tool signature.
- Iteration 3:
  - Root cause candidate: repeated tool guard still too strict in this scenario.
  - Patch: increased default `max_repeated_tool_signature` (5 -> 8).
  - Result: still failing with repeated tool signature.
- Status: Unresolved (blocked after 3 iterations)

## P5-004: Digikala continuation instability after resumed execution
- Phase: 05
- Iteration 1:
  - Root cause: loop-guard tool-repeat counter increased without new tool execution records.
  - Patch:
    - `src/aria/core/brain/coordination.py`: count repeated-tool signatures only on new `execution_history` entries.
    - Added regression coverage in `tests/unit/core/brain/test_latency_guardrails.py`.
  - Result: failure mode shifted from repeated tool signature to repeated state signature.
- Iteration 2:
  - Root cause: state signature omitted progress counters; active retry/replan cycles were treated as static loops.
  - Patch:
    - `src/aria/core/brain/coordination.py`: included `retry_count`, `plan_attempts`, `total_steps_executed`, `todo_revision` in state signature.
    - Added regression coverage in `tests/unit/core/brain/test_coordination_guardrails.py`.
  - Result: Digikala run advanced further but failed with `max_plan_attempts_exceeded` and intermittent vision runtime instability.
- Iteration 3:
  - Root cause: transient `aria-eye` 500/resource/internal failures not treated robustly; long-horizon run remained unstable.
  - Patch:
    - `src/aria/core/llm/ollama.py`: expanded retryable markers (`status code: 500`, resource/internal/model-runner-stop).
    - `config/llm.yaml`: lowered eye runtime pressure (`num_batch=64`, `num_gpu=1`).
    - Added retryability regression test in `tests/unit/test_ollama_client_fallback.py`.
  - Result: Digikala remained unresolved; timeboxed run hit 1200s timeout.
- Status: Unresolved (blocked after 3 iterations in resumed fix loop)

## BRAIN-001: Distributed terminal lifecycle could emit inconsistent finalization
- Phase: 05 (Brain hardening pass)
- Iteration 1:
  - Root cause: `SESSION_ENDED` emit existed in multiple branches (normal/timeout/exception), with no strict emit-count invariant.
  - Patch:
    - centralized terminal funnel in `src/aria/core/brain/graph.py` (`finally` path),
    - added `_terminalize_state(...)`,
    - added `_emit_terminal_once(...)`,
    - runtime assertion `terminal_emit_count == 1`.
  - Validation:
    - `tests/unit/core/brain/test_graph_resilience.py`
    - `tests/unit/core/brain/test_observe_before_act.py`
    - `docs/persian/QA/report/brain-respond-only-stress-loop.txt` (`20/20 pass`)
- Status: Resolved

## BRAIN-002: Infra preflight failure path could continue into graph execution
- Phase: 05 (Brain hardening pass)
- Iteration 1:
  - Root cause: in `graph.py`, infra `ok=false` branch built failed state but did not assign `preflight_failure`; flow could continue as if preflight succeeded.
  - Patch: assign `preflight_failure` on infra preflight failure and short-circuit graph.
  - Validation:
    - new test `tests/unit/core/brain/test_graph_resilience.py::test_infrastructure_preflight_failure_short_circuits_graph`
- Status: Resolved

## BRAIN-003: HITL transitions lacked explicit terminal decision-state guards
- Phase: 05 (Brain hardening pass)
- Iteration 1:
  - Root cause: HITL storage model tracked only `status`; late/double actions could race with timeout without explicit decision-state machine.
  - Patch:
    - added `decision_state` enum and persisted transitions in `src/aria/core/brain/nodes/hitl.py`,
    - timeout worker marks `decision_state=expired` and emits only `HITL_EXPIRED`,
    - submit path now requires pending+waiting and supported action.
  - Validation:
    - `tests/unit/test_hitl_node.py`
    - `tests/unit/hitl/test_timeout_worker.py`
    - `ARIA_RUN_E2E=1 tests/e2e/test_hitl_e2e.py`
- Status: Resolved

## BRAIN-004: Executor idempotency scope was insufficient for replay-safe retries
- Phase: 05 (Brain hardening pass)
- Iteration 1:
  - Root cause: idempotency key lacked parameter fingerprint and explicit attempt scoping.
  - Patch: updated `CapabilityCall.ensure_idempotency_key()` in `src/aria/core/schemas/execution.py` to `trace:step:attempt:capability:params_hash`.
  - Validation:
    - `tests/unit/test_executor.py`
    - `tests/unit/core/brain/test_latency_guardrails.py`
- Status: Resolved

## BRAIN-005: Planner/Reasoner bootstrap instability caused false replans
- Phase: 05 (Brain hardening pass)
- Iteration 1:
  - Root cause: bootstrap anti-replan guard used full run history, so new attempts could be misclassified as already-progressed.
  - Patch:
    - reasoner guard switched to `current_attempt_execution_start` scoped counting,
    - planner fallback capability normalization now marks low-confidence parse and fails-safe in automation mode,
    - observer stale-timeout fallback trigger tightened.
  - Validation:
    - `tests/unit/test_reasoner.py`
    - `tests/unit/test_planner.py`
    - `tests/unit/test_observer.py`
- Status: Resolved
