# PHASE8_DOC_SYNC_REPORT

## Summary
This report maps Phase8 code/asset changes to synchronized documentation updates.

## Code/Asset -> Docs Mapping
| Code / Asset Change | Docs Updated | Reason | Evidence |
|---|---|---|---|
| `src/aria/core/reliability/metrics.py` (new reliability/genai metrics) | `Docs/observability/telemetry-contract.md`, `Docs/observability/dashboards.md`, `Docs/ops/slo.md` | Explain metric taxonomy, labels, SLO tie-in, and dashboard queries | `tests/unit/core/reliability/test_phase8_metrics.py`, `observability/evidence/phase8/sample_metrics_snapshot.json` |
| `src/aria/core/teacher_judge/pipeline.py` (teacher/judge telemetry emission) | `Docs/observability/telemetry-contract.md`, `Docs/ops/soak-plan.md` | Document cost/latency drift tracking and budget monitoring | `tests/integration/test_phase8_metric_emission_sanity.py` |
| `src/aria/adapters/kafka/consumer.py` + trace propagation path | `Docs/observability/telemetry-contract.md`, `Docs/ops/run-debugging-playbook.md`, `Docs/ops/quarantine-and-replay.md` | Ensure Kafka boundary observability and triage workflow are explicit | `tests/integration/test_phase8_trace_context_kafka_boundary.py` |
| `observability/dashboards/*.json` (6 dashboards) | `Docs/observability/dashboards.md` | Explain panel intent and navigation order | `observability/evidence/phase8/dashboard_checksums.json` |
| `observability/alerts/phase8_alerts.yml` | `Docs/ops/alerting.md`, `Docs/ops/runbooks/*.md` | Alert severity/routing/runbook linkage and operator actionability | `observability/evidence/phase8/alert_lint.json` |
| `observability/soak/soak_report.schema.json` + sample | `Docs/ops/soak-plan.md` | Enforce structured 24h/48h soak reporting | `scripts/ci/check_phase8_ops_gates.py` output (`soak` check pass) |
| `scripts/ci/check_telemetry_contract.py` | `Docs/observability/telemetry-contract.md` | Contract is now CI-enforced, not narrative-only | `observability/evidence/phase8/telemetry_contract_check.json` |
| `scripts/ci/check_phase8_ops_gates.py` + workflow | `Docs/ci-required-checks.md` | Register stable required checks and troubleshooting notes | `tests/unit/scripts/test_phase8_ops_gate_scripts.py` |

## Persian Docs Synced
Updated aligned phase docs:
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-32-observability-completion.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## Notes
- Sync kept additive and backward-compatible.
- No runtime capability was removed/disabled.
