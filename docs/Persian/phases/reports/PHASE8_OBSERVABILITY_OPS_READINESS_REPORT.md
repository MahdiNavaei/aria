# PHASE8_OBSERVABILITY_OPS_READINESS_REPORT

## Executive Summary
Phase 8 observability and ops-readiness deliverables are implemented and validated for ARIA with evidence-backed gates.

Delivered:
- Unified telemetry contract for trace/metric/log correlation.
- Grafana-ready dashboard pack (6 dashboards).
- SLO-oriented alert pack with page/ticket severity and runbook linkage.
- Ops playbooks (triage, quarantine/replay, incident template, soak plan).
- CI gate scripts + workflow required checks for Phase 8.
- Phase8 test slices (unit + integration) and evidence bundle outputs.

Status: `PASS` for mandatory Phase 8 unit/integration/gate checks executed in this environment.

## D0) Baseline Inventory (Current State)
### Runtime/stack signals found in repo
- OTel/trace/baggage policy and envelope propagation already exist from earlier phases:
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/core/events/trace_context.py`
  - `src/aria/core/events/baggage_policy.py`
  - `src/aria/adapters/kafka/{event_bus.py,consumer.py}`
- Reliability metrics surface exists and is extended in Phase 8:
  - `src/aria/core/reliability/metrics.py`
- Teacher/Judge runtime pipeline exists and now emits OTel-aligned GenAI metrics:
  - `src/aria/core/teacher_judge/pipeline.py`
- Existing CI governance already present for previous phases; Phase8 checks are additive.

### Monitoring assets status before/after Phase8
- Before: partial metrics/tracing surfaces, no dedicated Phase8 ops gate or full dashboard/runbook pack.
- After: dedicated observability docs, dashboards, alerts, runbooks, soak schema/sample, CI checks, and evidence bundle.

## D1) Unified Telemetry Contract (Trace/Metric/Log Correlation)
### Implemented artifacts
- `Docs/observability/telemetry-contract.md`
- `scripts/ci/check_telemetry_contract.py`

### Code instrumentation updates
- `src/aria/core/reliability/metrics.py`
  - Added:
    - `aria_reliability_retry_stream_routed_total{tier,route,reason}`
    - `aria_reliability_ordered_retry_barrier_events_total{action}`
    - `aria_reliability_quarantine_events_total{reason_code,state}`
    - `aria_teacher_judge_calls_total{role,outcome,mode}`
    - `aria_teacher_judge_cost_usd_total{role,provider,model}`
    - `aria_gen_ai_client_operation_duration_seconds{provider,model,operation,component}`
    - `aria_gen_ai_client_token_usage_total{provider,model,token_type,component}`
  - Added helpers:
    - `record_retry_stream_route`
    - `record_ordered_retry_barrier_event`
    - `record_quarantine_event`
    - `record_teacher_judge_call`
    - `record_genai_operation`
- `src/aria/adapters/kafka/consumer.py`
  - Emits retry/quarantine/barrier metrics on runtime routes.
- `src/aria/core/reliability/ordered_retry.py`
  - Emits barrier metrics on ack/drain operations.
- `src/aria/core/teacher_judge/pipeline.py`
  - Emits teacher/judge call counts and GenAI duration/token/cost-aligned telemetry.

### Correlation/log contract
Required fields documented and validated in contract doc:
- `trace_id`, `span_id`, `run_id`, `step_id`, `event_id`, `component`, `error_type`, `quarantine_reason`.

### Exemplar note
- Contract includes exemplar guidance and retention note.
- Backend-side exemplar enablement remains deployment-specific (not hardcoded in app runtime).

## D2) Dashboards (Grafana-ready)
### Dashboard files
- `observability/dashboards/aria-overview-golden-signals.json`
- `observability/dashboards/aria-kafka-health.json`
- `observability/dashboards/aria-redis-hitl-health.json`
- `observability/dashboards/aria-reliability-replay-quarantine.json`
- `observability/dashboards/aria-teacher-judge-observability.json`
- `observability/dashboards/aria-tool-adapter-sandbox.json`

### What each answers
- **Overview (Golden Signals):** آیا کاربر الان خطا/تاخیر را حس می‌کند؟
- **Kafka Health:** lag کجاست، DLQ spike چرا رخ داده، ordered-retry hotspot کدام است؟
- **Redis & HITL:** آیا lock contention/latency باعث backlog یا timeout anomaly شده؟
- **Reliability/Replay/Quarantine:** replay جواب داده یا quarantine رشد کرده و recovery نداده؟
- **Teacher/Judge:** latency/token/cost drift یا collapse در پذیرش verdict داریم؟
- **Tool/Adapter & Sandbox:** breaker/sandbox block/trust decisions کجا شکست می‌خورند؟

Reference doc:
- `Docs/observability/dashboards.md`

## D3) Alerting (SLO-oriented + actionable)
### Alert rules
- `observability/alerts/phase8_alerts.yml`

### Implemented alerts with severity + runbook
- `AriaRunCompletionSLOBurn` (`page`) -> `Docs/ops/runbooks/run-completion-slo-burn.md`
- `AriaUserLatencyP95High` (`ticket`) -> `Docs/ops/runbooks/high-latency.md`
- `AriaKafkaConsumerLagHigh` (`ticket`) -> `Docs/ops/runbooks/kafka-lag.md`
- `AriaDLQSpikeSustained` (`page`) -> `Docs/ops/runbooks/dlq-spike.md`
- `AriaRetryBarrierPressure` (`ticket`) -> `Docs/ops/runbooks/ordered-retry-pressure.md`
- `AriaBreakerStuckOpen` (`page`) -> `Docs/ops/runbooks/breaker-stuck-open.md`
- `AriaRedisLatencySpike` (`ticket`) -> `Docs/ops/runbooks/redis-latency.md`
- `AriaHITLPendingTooLong` (`page`) -> `Docs/ops/runbooks/hitl-pending-backlog.md`
- `AriaTeacherJudgeLatencyDrift` (`ticket`) -> `Docs/ops/runbooks/teacher-judge-latency.md`
- `AriaJudgeAcceptRateCollapse` (`page`) -> `Docs/ops/runbooks/judge-accept-rate-collapse.md`
- `AriaTeacherCallExplosion` (`ticket`) -> `Docs/ops/runbooks/teacher-call-explosion.md`
- `AriaPotentialSecretLeakPattern` (`page`) -> `Docs/ops/runbooks/secret-leak-response.md`

Routing/incident policy docs:
- `Docs/ops/alerting.md`
- `Docs/ops/incident-template.md`

## D4) Run Debugging Playbook
Delivered runbooks:
- `Docs/ops/run-debugging-playbook.md`
- `Docs/ops/quarantine-and-replay.md`
- `Docs/ops/incident-template.md`

Playbook includes:
- rapid incident classification,
- first dashboard open order,
- why/why-not + deterministic replay path,
- quarantine vs retry decision,
- DLQ drill-down + replay workflow,
- safe-stop/kill-switch checklist,
- post-incident evidence requirements.

## D5) Soak Monitoring Plan (24h/48h)
Delivered:
- `Docs/ops/soak-plan.md`
- `observability/soak/soak_report.schema.json`
- `observability/soak/soak_report.sample.json`

Coverage:
- load profiles (steady + burst),
- Kafka lag envelope,
- Redis contention expectations,
- Teacher/Judge token/cost drift thresholds,
- hourly on-call checklist,
- escalation triggers,
- structured soak report format.

## D6) Acceptance Gates (CI Required Checks)
### New scripts
- `scripts/ci/check_telemetry_contract.py`
- `scripts/ci/check_phase8_ops_gates.py`

### New workflow
- `.github/workflows/phase8_observability_ops_gates.yml`
  - `phase8/ops_readiness_gates`
  - `phase8/ops_tests`

### Required-check registry updated
- `Docs/ci-required-checks.md`
  - Added Phase8 stable check names and troubleshooting entries.
  - Added workflow source path for Phase8 workflow.

## Tests and Commands (Executed Evidence)
### Commands executed
1. Compile sanity:
```powershell
.\.venv\Scripts\python.exe -m py_compile src\aria\core\reliability\metrics.py src\aria\core\teacher_judge\pipeline.py src\aria\adapters\kafka\consumer.py scripts\ci\check_telemetry_contract.py scripts\ci\check_phase8_ops_gates.py tests\unit\scripts\test_phase8_ops_gate_scripts.py tests\unit\core\reliability\test_phase8_metrics.py tests\integration\test_phase8_trace_context_kafka_boundary.py tests\integration\test_phase8_metric_emission_sanity.py
```
Result: `PASS`.

2. Unit tests:
```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\scripts\test_phase8_ops_gate_scripts.py tests\unit\core\reliability\test_phase8_metrics.py -q
```
Result: `4 passed`.

3. Integration tests:
```powershell
.\.venv\Scripts\python.exe -m pytest tests\integration\test_phase8_trace_context_kafka_boundary.py tests\integration\test_phase8_metric_emission_sanity.py -q
```
Result: `2 passed`.

4. Telemetry contract gate:
```powershell
.\.venv\Scripts\python.exe scripts\ci\check_telemetry_contract.py --repo-root .
```
Result: `pass=true`.

5. Phase8 ops gate:
```powershell
.\.venv\Scripts\python.exe scripts\ci\check_phase8_ops_gates.py --repo-root .
```
Result: `pass=true`.

6. Prometheus lint tool check (environment):
```powershell
promtool check rules observability/alerts/phase8_alerts.yml
```
Result: `PROMTOOL_NOT_FOUND` in this workstation environment.
Mitigation: YAML parse + schema/link validation enforced by `check_phase8_ops_gates.py`; add `promtool` in CI image for syntax lint parity.

### Evidence files generated
- `observability/evidence/phase8/telemetry_contract_check.json`
- `observability/evidence/phase8/gate_summary.json`
- `observability/evidence/phase8/alert_lint.json`
- `observability/evidence/phase8/dashboard_checksums.json`
- `observability/evidence/phase8/phase8_unit_tests.log`
- `observability/evidence/phase8/phase8_integration_tests.log`
- `observability/evidence/phase8/telemetry_contract_check.log`
- `observability/evidence/phase8/phase8_gate_check.log`
- `observability/evidence/phase8/sample_metrics_snapshot.json`
- `observability/evidence/phase8/sample_trace_context_event.json`

## Tradeoffs / Known Gaps / Follow-ups
1. `promtool` lint is not available locally in this environment.
   - Follow-up: include `promtool` in CI runtime and enforce `promtool check rules` as an extra Phase8 gate step.
2. Exemplar retention policy is documented but backend-dependent.
   - Follow-up: enforce exemplar sampling/retention policy in deployment manifests (collector/tempo).
3. Dashboard/alert expressions rely on exporter metric availability (`kafka_consumergroup_lag`, `redis_commands_duration_seconds_*`, `logql_secret_pattern_matches_total`).
   - Follow-up: deployment checklist should verify exporter wiring before enabling page-level routing.
4. Optional E2E observability smoke (trace->log->dashboard end-to-end) is not included in mandatory local Phase8 matrix.
   - Follow-up: add env-gated e2e workflow to assert panel query non-empty against seeded telemetry.

## Final Status
Phase8 observability and ops-readiness scope is implemented with passing mandatory checks in this repo state.

Linked sync report:
- `PHASE8_DOC_SYNC_REPORT.md`
