# PHASE9_V1_GOLDEN_PATH_UX_PERMISSIONS_LOAD_CANARY_REPORT

## 1) Executive Summary
Phase 9 was implemented as an additive hardening/release-readiness layer without removing existing V1 capabilities. The implementation added:
- Golden-path journey correlation (`golden_path_journey_id`) across task create/state/share APIs.
- Permission-state UX model and endpoints (`connected/limited/expired/revoked/error`) with no-store token-cache headers and audit events.
- Performance budget contracts and CI gate.
- UI/API contract artifacts and CI gate.
- Required Phase9 E2E scenarios + gate.
- Soak/capacity readiness artifacts and gate.
- Canary/flag manifest and gate.
- Kill-switch inventory, runtime enforcement wiring, automated drill, and readiness gate.
- New CI workflow with stable required check names for Phase9.

All targeted Phase9 tests and gates executed in this pass are green, and prior phase parity checks (0..8 selected gates) are also green.

## 2) Golden Path Definition + Proof
### Reality Findings
- Golden path spec/acceptance/telemetry docs were added:
  - `Docs/product/golden_path_spec.md`
  - `Docs/product/golden_path_acceptance.md`
  - `Docs/product/golden_path_telemetry.md`
- Runtime API now persists and returns `golden_path_journey_id`:
  - `POST /api/tasks/`
  - `GET /api/tasks/{task_id}`
  - `GET /api/tasks/{task_id}/share`
- Share-link endpoint added with deterministic token generation.

### Issues / Risks
- Full browser-level UI timing instrumentation is still represented by contract + seeded baseline, not a real frontend Lighthouse run in this phase execution.

### Recommendations
- Integrate Lighthouse CI against the actual frontend bundle and replace seeded baseline snapshot with measured build artifacts.

### Evidence
- Code:
  - `src/aria/api/routes/tasks.py`
- Tests:
  - `tests/integration/test_phase9_task_journey_and_share.py`
  - `tests/e2e/phase9/test_phase9_golden_path_success.py`
- Logs:
  - `evidence/phase9/phase9_exec_02.log`
  - `evidence/phase9/phase9_exec_03.log`

## 3) Performance Budgets + Measured Results
### Reality Findings
- Performance budgets and baseline snapshot added:
  - `observability/perf/perf_budgets.json`
  - `observability/perf/baseline_perf_snapshot.json`
- Perf gate implemented:
  - `scripts/ci/check_phase9_perf_budgets.py`

### Current Budget Results (from gate)
- JS total: 320 KB <= 350 KB (PASS)
- Critical path: 210 KB <= 220 KB (PASS)
- Images total: 250 KB <= 300 KB (PASS)
- LCP: 2.3s <= 2.5s (PASS)
- INP: 170ms <= 200ms (PASS)
- CLS: 0.07 <= 0.1 (PASS)
- Lighthouse performance score: 83 >= 80 (PASS)

### Issues / Risks
- Baseline snapshot is seeded and contract-driven; production RUM should replace assumptions.

### Recommendations
- Add real RUM export and nightly performance trend job, then gate on measured deltas.

### Evidence
- Gate output JSON:
  - `evidence/phase9/perf_gate_result.json`
- Command log:
  - `evidence/phase9/phase9_exec_04.log`

## 4) Permissions UX Flows
### Reality Findings
- Permission UX/integration state docs added:
  - `Docs/product/permissions_ux.md`
  - `Docs/product/integration_states.md`
- API permission-state model added:
  - `src/aria/api/routes/integrations.py`
  - `GET /api/integrations/states`
  - `POST /api/integrations/{integration_id}/connect`
  - `POST /api/integrations/{integration_id}/reauth`
  - `POST /api/integrations/{integration_id}/expire`
  - `POST /api/integrations/{integration_id}/revoke`
- Token cache controls:
  - `Cache-Control: no-store, no-cache, max-age=0`
  - `Pragma: no-cache`
- Revoke/reauth audit events are emitted.

### Issues / Risks
- Current permission state storage is in-process memory for UX contract flow; if process restarts, state resets.

### Recommendations
- Move permission-state persistence to Redis with TTL and correlation IDs for multi-worker consistency.

### Evidence
- Tests:
  - `tests/integration/test_phase9_permissions_states.py`
  - `tests/e2e/phase9/test_phase9_integration_disconnect.py`
  - `tests/e2e/phase9/test_phase9_partial_grant.py`
- Gate:
  - `scripts/ci/check_phase9_permissions_gates.py`
  - `evidence/phase9/phase9_exec_05.log`

## 5) UI/API Contract Coverage Map
### Reality Findings
- Contract assets added:
  - `contracts/ui_api/openapi.phase9.yaml`
  - `contracts/ui_api/golden_path_consumer_contract.json`
  - `contracts/ui_api/permissions_scope_map.json`
- Engineering contract testing doc added:
  - `Docs/engineering/ui_api_contract_testing.md`
- Contract gate added:
  - `scripts/ci/check_phase9_contracts.py`

### Protected Endpoints
- `POST /api/tasks/`
- `GET /api/tasks/{task_id}`
- `GET /api/tasks/{task_id}/share`
- `GET /api/integrations/states`

### Issues / Risks
- Contract validation is static/structural; no Pact broker/provider negotiation is included in this phase.

### Recommendations
- Add provider verification against deployed API environment to catch runtime serializer drift.

### Evidence
- `evidence/phase9/phase9_exec_06.log`
- `evidence/phase9/contracts_gate_result.json`

## 6) Load/Soak Plan + Readiness + Sample Metrics
### Reality Findings
- Soak/capacity docs added:
  - `Docs/ops/phase9_soak_plan.md`
  - `Docs/ops/phase9_capacity_assumptions.md`
- Load artifacts and synthetic generator added:
  - `load/phase9/run_generator.py`
  - `load/phase9/phase9_soak_metrics_snapshot.json`
  - `load/phase9/phase9_soak_summary.md`
- Soak readiness gate added:
  - `scripts/ci/check_phase9_soak_readiness.py`

### Sample Snapshot (latest)
- `kafka_lag_max`: 68
- `retry_tier_depth`: t1=2, t2=1, t3=0
- `dlq_rate_per_1k`: 1.114
- `redis_lock_contention_rate`: 0.0291
- `hitl_pending`: 0

### Issues / Risks
- 24h/48h real soak was not executed in this coding pass; readiness and synthetic sample were validated.

### Recommendations
- Run staging soak per `Docs/ops/phase9_soak_plan.md` and attach real drift plots before production launch.

### Evidence
- `evidence/phase9/phase9_exec_08.log`
- `evidence/phase9/phase9_exec_11.log`

## 7) Canary Plan + Rollback Triggers + Attribution
### Reality Findings
- Canary/rollback docs and flag manifest added:
  - `Docs/ops/phase9_canary_rollout.md`
  - `Docs/ops/phase9_rollback_triggers.md`
  - `feature_flags/phase9_flags.yml`
- Required attribution fields documented in telemetry/canary docs:
  - `rollout_cohort`, `flag_set_version`, `journey_id`
- Canary flags gate added:
  - `scripts/ci/check_phase9_canary_flags.py`

### Issues / Risks
- Rollout cohort emission is persisted at task level; broader event-plane propagation should be extended to all downstream Kafka events.

### Recommendations
- Add event-envelope enrichment middleware for all phase9-attributed events.

### Evidence
- `evidence/phase9/phase9_exec_09.log`
- `evidence/phase9/canary_flags_result.json`

## 8) Kill-Switch Inventory + Drill Results
### Reality Findings
- Kill-switch flags added to runtime manager:
  - `src/aria/core/config/feature_flags.py`
- Runtime enforcement points wired:
  - `src/aria/api/routes/tasks.py` (quarantine new runs)
  - `src/aria/core/hand/executor.py` + `src/aria/core/hand/hand.py` (disable hand + force safe confirm)
  - `src/aria/core/teacher_judge/pipeline.py` (disable teacher/judge)
  - `src/aria/core/learning_artifacts/promotion.py` (disable learning apply)
- Drill automation:
  - `scripts/drills/run_kill_switch_drill.py`
- Readiness gate:
  - `scripts/ci/check_phase9_kill_switch_readiness.py`

### Drill Result
- `kill_switch_quarantine_new_runs`: PASS
- `kill_switch_disable_hand_execution`: PASS
- `kill_switch_force_safe_mode_confirm`: PASS
- `kill_switch_disable_teacher_judge`: PASS
- `kill_switch_disable_learning_apply`: PASS

### Issues / Risks
- Drill logs include noisy non-fatal warnings about event context initialization in isolated script mode.

### Recommendations
- Use structured drill context bootstrap to reduce log noise and improve operator clarity.

### Evidence
- `evidence/phase9/phase9_exec_10.log`
- `evidence/phase9/kill_switch_readiness_result.json`
- `evidence/phase9/kill_switch_drill.json`

## 9) Acceptance Gates Status
| Gate | Result | Evidence |
|---|---|---|
| Phase9 perf budgets gate | PASS | `evidence/phase9/phase9_exec_04.log` |
| Phase9 permissions UX gate | PASS | `evidence/phase9/phase9_exec_05.log` |
| Phase9 UI/API contracts gate | PASS | `evidence/phase9/phase9_exec_06.log` |
| Phase9 E2E required scenarios gate | PASS | `evidence/phase9/phase9_exec_07.log` |
| Phase9 soak readiness gate | PASS | `evidence/phase9/phase9_exec_08.log` |
| Phase9 canary flags gate | PASS | `evidence/phase9/phase9_exec_09.log` |
| Phase9 kill-switch readiness gate | PASS | `evidence/phase9/phase9_exec_10.log` |
| Phase0..8 parity checks | PASS | `evidence/phase9/phase9_parity_results.json` |

## 10) Exact Commands Executed
- `python -m pytest tests/unit/scripts/test_phase9_gate_scripts.py -q`
- `python -m pytest tests/integration/test_phase9_task_journey_and_share.py tests/integration/test_phase9_permissions_states.py tests/integration/test_phase9_kill_switch_drill.py -q`
- `ARIA_RUN_E2E=1 python -m pytest tests/e2e/phase9/test_phase9_golden_path_success.py tests/e2e/phase9/test_phase9_error_recovery.py tests/e2e/phase9/test_phase9_integration_disconnect.py tests/e2e/phase9/test_phase9_partial_grant.py -q -m e2e`
- `python scripts/ci/check_phase9_perf_budgets.py --repo-root .`
- `python scripts/ci/check_phase9_permissions_gates.py --repo-root .`
- `python scripts/ci/check_phase9_contracts.py --repo-root .`
- `ARIA_RUN_E2E=1 python scripts/ci/check_phase9_e2e_required.py --repo-root . --run-tests`
- `python scripts/ci/check_phase9_soak_readiness.py --repo-root .`
- `python scripts/ci/check_phase9_canary_flags.py --repo-root .`
- `python scripts/ci/check_phase9_kill_switch_readiness.py --repo-root . --run-drill`
- `python load/phase9/run_generator.py --iterations 400 --seed 9 --out load/phase9/phase9_soak_metrics_snapshot.json`
- Parity 0..8 commands are listed in `evidence/phase9/phase9_parity_results.json`.

## 11) Files Changed (Phase9 scope)
### Runtime/API
- `src/aria/api/routes/tasks.py`
- `src/aria/api/routes/integrations.py` (new)
- `src/aria/api/main.py`
- `src/aria/core/config/feature_flags.py`
- `src/aria/core/hand/executor.py`
- `src/aria/core/hand/hand.py`
- `src/aria/core/teacher_judge/pipeline.py`
- `src/aria/core/learning_artifacts/promotion.py`

### Gates/Scripts/Workflow
- `scripts/ci/check_phase9_perf_budgets.py` (new)
- `scripts/ci/check_phase9_permissions_gates.py` (new)
- `scripts/ci/check_phase9_contracts.py` (new)
- `scripts/ci/check_phase9_e2e_required.py` (new)
- `scripts/ci/check_phase9_soak_readiness.py` (new)
- `scripts/ci/check_phase9_canary_flags.py` (new)
- `scripts/ci/check_phase9_kill_switch_readiness.py` (new)
- `scripts/drills/run_kill_switch_drill.py` (new)
- `.github/workflows/phase9_v1_product_readiness_gates.yml` (new)

### Contracts/Docs/Perf/Load
- `contracts/ui_api/openapi.phase9.yaml` (new)
- `contracts/ui_api/golden_path_consumer_contract.json` (new)
- `contracts/ui_api/permissions_scope_map.json` (new)
- `Docs/product/*` (new set)
- `Docs/testing/phase9_e2e_matrix.md` (new)
- `Docs/engineering/ui_api_contract_testing.md` (new)
- `Docs/ops/phase9_soak_plan.md` (new)
- `Docs/ops/phase9_capacity_assumptions.md` (new)
- `Docs/ops/phase9_canary_rollout.md` (new)
- `Docs/ops/phase9_rollback_triggers.md` (new)
- `Docs/ops/kill_switches.md` (new)
- `Docs/ops/kill_switch_drills.md` (new)
- `Docs/ci-required-checks.md` (updated)
- `observability/perf/perf_budgets.json` (new)
- `observability/perf/baseline_perf_snapshot.json` (new)
- `feature_flags/phase9_flags.yml` (new)
- `load/phase9/*` (new set)

### Tests
- `tests/unit/scripts/test_phase9_gate_scripts.py` (new)
- `tests/integration/test_phase9_task_journey_and_share.py` (new)
- `tests/integration/test_phase9_permissions_states.py` (new)
- `tests/integration/test_phase9_kill_switch_drill.py` (new)
- `tests/e2e/phase9/test_phase9_golden_path_success.py` (new)
- `tests/e2e/phase9/test_phase9_error_recovery.py` (new)
- `tests/e2e/phase9/test_phase9_integration_disconnect.py` (new)
- `tests/e2e/phase9/test_phase9_partial_grant.py` (new)

## 12) What Is Left For V1 Launch
1. Run real frontend Lighthouse CI and replace seeded perf baseline with measured build artifacts.
2. Execute real 24h (and optional 48h) soak in staging and attach trend evidence.
3. Persist integration permission-state model in Redis for multi-worker durability.
4. Extend rollout attribution propagation from task-state to all relevant event envelopes.
5. Final canary rehearsal with rollback trigger simulation in staging before production cutover.

## 13) Risk Register (Remaining)
| Risk | Impact | Likelihood | Mitigation | Owner Suggestion |
|---|---|---|---|---|
| Seeded perf baseline instead of real Lighthouse/RUM | Medium | Medium | Replace with measured CI artifacts and keep historical trend in `observability/perf/` | UI/Platform |
| Permission state persistence not yet Redis-backed | Medium | Medium | Move integration state to shared store with expiry/audit metadata | API/State |
| Canary rollback triggers not exercised on real staging load | High | Medium | Run staged canary rehearsal with synthetic fault injection and rollback validation | SRE/Release |
| Attribution fields not propagated to every downstream event | Medium | Low | Extend envelope propagation checks and add CI assertion for required attribution keys | Data-plane |
| Kill-switch drill logs include noisy bootstrap warnings | Low | Medium | Bootstrap deterministic drill context and keep strict log schema for operator readability | Reliability |
