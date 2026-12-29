# فاز ۵۰ — تقویت World Model چند-نمایی / Cross-View

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase50 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Deterministic`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-50-multi-view-world-model-augmentation.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/`

## 1) خلاصه هدف و دامنه
Phase50 لایه world model فازهای ۴۷–۴۹ را به حالت multi-view / cross-view ارتقا می‌دهد تا:
- state transitionها به تفکیک `view_id` ذخیره شوند
- prediction برای viewهای مختلف تولید شود
- cross-view alignment و confidence در scoring وارد شود
- planner (hierarchical + long-horizon) از این سیگنال‌ها در رتبه‌بندی candidateها استفاده کند
- fallbackهای deterministic برای uncertainty/alignment پایین اعمال شوند

محدودیت‌های رعایت‌شده:
- Kafka envelope/topic schema بدون تغییر
- policy wall / trust gate / exploration logic بدون تغییر
- backward compatibility حفظ شده (disabled/advisory-safe path)

## 2) معماری و پیاده‌سازی (Current Behavior)

### 2.1 ماژول‌های جدید
- `src/aria/world_model/multi_view.py:30`
  - `MultiViewWorldModelConfig`
- `src/aria/world_model/multi_view.py:44`
  - `load_multi_view_world_model_config(...)`
- `src/aria/world_model/multi_view.py:62`
  - `MultiViewWorldModel`
- `src/aria/world_model/multi_view.py:178`
  - `MultiViewWorldModel.predict(view_id, context_snapshot, ...)`

- `src/aria/world_model/cross_view_engine.py:22`
  - `simulate_cross_view(...)`
- `src/aria/world_model/cross_view_engine.py:117`
  - `augment_hierarchical_planning_with_cross_view(...)`

- `src/aria/world_model/scoring_utils.py:10`
  - `aggregate_cross_view_score(...)`
- `src/aria/world_model/scoring_utils.py:62`
  - `degrade_to_local_view(...)`
- `src/aria/world_model/scoring_utils.py:80`
  - `use_single_view_simulation(...)`

- `src/aria/world_model/__init__.py`
  - registry/export برای APIهای Phase50

### 2.2 ادغام در PlannerNode
- import cross-view engine:
  - `src/aria/core/brain/nodes/planner.py:48`
- نگهداری/propagation در `memory_context`:
  - `src/aria/core/brain/nodes/planner.py:299`
  - `src/aria/core/brain/nodes/planner.py:438`
- اجرای augmentation روی hierarchical diagnostics:
  - `src/aria/core/brain/nodes/planner.py:893`
  - `src/aria/core/brain/nodes/planner.py:908`

رفتار:
- planner همچنان plan base را می‌سازد (Phase49 path)
- سپس candidate pathها را با cross-view simulation/score رتبه‌بندی می‌کند
- در mode فعال، می‌تواند plan انتخاب‌شده را با ranking cross-view عوض کند
- diagnostics داخل `memory_context` ذخیره می‌شوند (additive)

### 2.3 ادغام در ExecutorNode
- import APIها:
  - `src/aria/core/brain/nodes/executor.py:83`
- hook Phase50 در hand path:
  - `src/aria/core/brain/nodes/executor.py:939`
- hook Phase50 در `brain.*` success/failure:
  - `src/aria/core/brain/nodes/executor.py:1463`
  - `src/aria/core/brain/nodes/executor.py:1558`
- helperها:
  - `_attach_multi_view_phase50_summaries(...)` در `src/aria/core/brain/nodes/executor.py:2735`
  - `_annotate_execution_result_multi_view_phase50(...)` در `src/aria/core/brain/nodes/executor.py:2845`

رفتار:
- world model چند-نمایی از `memory_context` planner diagnostics/Phase47 world memory seed می‌شود
- transitionهای runtime به تفکیک view ثبت می‌شوند
- `simulate_cross_view(...)` برای runtime summary اجرا می‌شود
- نتایج additive به `ExecutionResult` و `ExecutionRecord` و payload.result اضافه می‌شوند

## 3) API Documentation (Phase50)

### 3.1 `world_model.predict(view_id, context_snapshot) -> predicted_future_states`
مرجع:
- `src/aria/world_model/multi_view.py:178`

ورودی‌ها:
- `view_id`: یکی از viewهای پیکربندی‌شده (مثلاً `local_agent`, `global_state`, `external_observer`, `latent_system`)
- `context_snapshot`: snapshot خلاصه state برای همان view
- اختیاری: horizon / related_views

خروجی (رفتار فعلی):
- `future_state_vectors` برای همان view
- `cross_view_alignment_vectors` برای peer viewها
- `prediction_confidence_score`
- `prediction_uncertainty_score`
- `cross_view_alignment_score`
- `world_model_summary`

نکته رفتاری:
- implementation deterministic و frequency-based است (بدون LLM training/runtime randomness)

### 3.2 `simulate_cross_view(...) -> CrossViewSimulationResult`
مرجع:
- `src/aria/world_model/cross_view_engine.py:22`

ورودی‌ها:
- `base_context`
- `view_list`
- `horizon`
- world model config / thresholds / weights (indirect via config + helper utilities)

خروجی (رفتار فعلی):
- `predicted_trajectories_per_view`
- `alignment_scores_between_views`
- `cross_view_alignment_score`
- `prediction_confidence_score`
- `prediction_uncertainty_score`
- `local_view_score`, `global_view_score`
- `worst_case_outcome_score`, `average_prediction_outcome_score`
- `single_view_mode`
- `fallback`
- `telemetry_events`

### 3.3 Scoring Functions
مرجع:
- `src/aria/world_model/scoring_utils.py:10`
- `src/aria/world_model/scoring_utils.py:62`
- `src/aria/world_model/scoring_utils.py:80`

توابع:
- `aggregate_cross_view_score(...)`
  - weighted aggregation برای local/global/alignment/worst-case/average + confidence/uncertainty penalties
- `degrade_to_local_view(...)`
  - fallback وقتی `cross_view_alignment_score < threshold`
- `use_single_view_simulation(...)`
  - fallback وقتی confidence پایین است

## 4) قراردادها و Propagation (Additive-Only)

### 4.1 Schema extensions
- `ExecutionResult` fields:
  - `src/aria/core/schemas/execution.py:399` → `multi_view_prediction_summary`
  - `src/aria/core/schemas/execution.py:400` → `cross_view_score_summary`
- `ExecutionRecord` fields:
  - `src/aria/core/brain/state.py:109` → `multi_view_prediction_summary`
  - `src/aria/core/brain/state.py:110` → `cross_view_score_summary`

### 4.2 Payload parse-back / merge
- parse-back synthetic reconstruction:
  - `src/aria/core/brain/nodes/executor.py:3617`
- payload merge into `payload.result`:
  - `src/aria/core/brain/nodes/executor.py:3753`
- learning summary propagation (cross-view planner scores):
  - `src/aria/core/brain/nodes/executor.py:3849`

### 4.3 Kafka contract safety
فایل‌های Kafka envelope/topic mapping تغییر نکردند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/git_diff_event_contract_paths.txt` (خالی)

## 5) Multi-View Design Summary (Evidence-Backed)

### 5.1 تعریف viewها در implementation فعلی
از sample و config:
- `local_agent`
- `global_state`
- `external_observer`
- `latent_system`

شواهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/cross_view_planner_samples_phase50.json`

### 5.2 Continuous Update Loop (Per-View)
رفتار فعلی:
- بعد از هر execution event، transitionها به تفکیک view در store چند-نمایی به‌روزرسانی می‌شوند
- replay batchها و training payload summaryها قابل تولید هستند

شاهد sample:
- `replay_batches_summary` در
  - `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json`

## 6) Fallback Strategies (Implemented + Tested)

### 6.1 Fallback Rule A — Degrade to local view
قانون:
- اگر `cross_view_alignment_score < threshold`
- planner/scoring path می‌تواند `degrade_to_local_view(...)` اعمال کند

مرجع:
- `src/aria/world_model/scoring_utils.py:62`

پوشش تست:
- `tests/phase_50_multi_view/test_score_propagation.py`
- `tests/phase_50_multi_view/test_planner_integration_phase50.py`

### 6.2 Fallback Rule B — Single-view simulation
قانون:
- اگر `prediction_confidence_score < threshold`
- `use_single_view_simulation(...)` فعال می‌شود

مرجع:
- `src/aria/world_model/scoring_utils.py:80`

شاهد sample (fallback واقعی در sample):
- `single_view_mode = true`
- `fallback.type = "use_single_view_simulation"`
- `fallback.reason = "prediction_confidence_below_threshold"`
- فایل:
  - `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json`

## 7) Validation Matrix (الزامی)

### 7.1 Category Coverage Matrix (Prompt Minimums)

| Category | Minimum | Implemented | Status | Evidence |
|---|---:|---:|---|---|
| Multi-View API | 6 | 6 | PASS | `tests/phase_50_multi_view/test_multi_view_api.py` |
| Cross-View Simulation | 8 | 8 | PASS | `tests/phase_50_multi_view/test_cross_view_simulation.py` |
| Score Propagation | 5 | 5 | PASS | `tests/phase_50_multi_view/test_score_propagation.py` |
| Planner Integration | 10 | 10 | PASS | `tests/phase_50_multi_view/test_planner_integration_phase50.py` |
| Regression (Phase 49 coexistence) | 5 | 6 | PASS | `tests/phase_50_multi_view/test_regression_phase49_coexistence_phase50.py` |

شواهد شمارش:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_tests.txt`

### 7.2 Test Execution Summary (Test Name | Status | Duration | Notes)

| Test Name | Status | Duration | Notes |
|---|---|---|---|
| `pytest_multi_view_world_model.log` | PASS | `5.34s` | Multi-View API + Cross-View Simulation + Score Propagation (`19 passed`) |
| `pytest_cross_view_planner.log` | PASS | `8.35s` | Planner Integration + Phase49 Regression Coexistence (`16 passed`) |
| `pytest_phase50_core_regression.log` | PASS | `8.96s` | Phase43–50 compatibility regression (`116 passed`) |
| `pytest_idempotency_kafka_contracts.log` | PASS | `1.83s` | Idempotency + telemetry + adapter/evidence contracts (`7 passed`) |
| `pytest_replay_golden.log` | PASS | `5.34s` | Replay hashing + golden traces (`9 passed`) |
| `pytest_legacy_consumers.log` | PASS | `5.67s` | Learning/WebSocket legacy consumer compatibility (`2 passed`) |
| `py_compile_phase50.log` | PASS | `N/A` | Syntax compile sanity (`PY_COMPILE_PASS`) |

Evidence paths:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_multi_view_world_model.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_cross_view_planner.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_phase50_core_regression.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_idempotency_kafka_contracts.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_replay_golden.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/pytest_legacy_consumers.log`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/py_compile_phase50.log`

## 8) View Quality Table (الزامی)
نمونه زیر از artifact کنترل‌شده Phase50 است (هدف: اثبات correctness/determinism لایه، نه benchmark production).

| View Type | Example Context | Prediction Quality | Confidence |
|---|---|---|---|
| `local_agent` | `web.agent` flow (`s0`, affordance=`search`) | `cross_view_alignment=1.0`, `mean_prediction_similarity=1.0` | `prediction_confidence=0.0` |
| `global_state` | aggregated `web` snapshot (`global:web`) | `cross_view_alignment=1.0`, `mean_prediction_similarity=1.0` | `prediction_confidence=0.0` |
| `external_observer` | projected external observer trajectory | aligned in sample pairwise matrix | inherited low-confidence sample mode |
| `latent_system` | latent projection view | aligned in sample pairwise matrix | inherited low-confidence sample mode |

شواهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json`

## 9) Observability & Logging

### 9.1 Telemetry events (structured logs)
در Phase50 این event names داخل cross-view telemetry summaryها/logs emit می‌شوند:
- `MULTI_VIEW_PREDICTION_STARTED`
- `MULTI_VIEW_PREDICTION_COMPLETED`
- `CROSS_VIEW_SCORE_EMITTED`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/cross_view_planner_samples_phase50.json`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json`

### 9.2 Prompt-required log mirrors
فایل‌های mirror شده در ریشه:
- `logs/pytest_multi_view_world_model.log`
- `logs/pytest_cross_view_planner.log`

## 10) Sample Cross-View Simulation Comparison Charts (ASCII)

### 10.1 Sample score snapshot (from artifact)
```text
local_view_score             0.45  █████████
global_view_score            0.45  █████████
cross_view_alignment_score   1.00  ████████████████████
prediction_confidence_score  0.00
final_score                  0.27  █████
fallback                     use_single_view_simulation (confidence low)
```

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/multi_view_prediction_samples_phase50.json` (`aggregated_score`, `simulate_cross_view`)

### 10.2 Planner cross-view top-path comparison (sample)
```text
Rank  Path ID          CrossView Final  Alignment  Confidence  Fallback
1     candidate_seq_7  0.27             1.00       0.00        single_view
2     candidate_current0.27             1.00       0.00        single_view
3     candidate_seq_1  0.27             1.00       0.00        single_view
```

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/cross_view_planner_samples_phase50.json`

## 11) Static Impact / Diff Evidence

### 11.1 Static traceability artifacts
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_executor_planner_schema_state.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_multi_view.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_cross_view_engine.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_scoring_utils.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_line_refs_tests.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_executor_planner_injection_points.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_world_model_module_inventory.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/phase50_test_inventory.txt`

### 11.2 Diff / git evidence
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/git_diff_stat_phase50.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/git_diff_phase50.patch`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/git_status_short.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/artifact_file_index.txt`

## 12) سازگاری، Determinism، و Scope Safety
- Kafka envelope/topic schema unchanged: PASS
- Replay hashing + golden traces: PASS
- Idempotency/telemetry/adapter/evidence contracts: PASS
- Legacy learning/websocket consumers: PASS
- Phase49 coexistence regression tests: PASS

نکته مهم:
- این فاز scoring/planning runtime را با سیگنال‌های cross-view غنی می‌کند، اما تغییرات آن additive و کنترل‌شده است و safety/trust/policy لایه‌ها را دست نمی‌زند.

## 13) Deliverables Checklist (Prompt)
- [x] `src/aria/world_model/multi_view.py`
- [x] `src/aria/world_model/cross_view_engine.py`
- [x] `src/aria/world_model/scoring_utils.py`
- [x] `src/aria/world_model/__init__.py`
- [x] Planner integration (`src/aria/core/brain/nodes/planner.py`)
- [x] Executor integration (`src/aria/core/brain/nodes/executor.py`)
- [x] Tests under `tests/phase_50_multi_view/*`
- [x] Evidence logs under `docs/Persian/phases/reports/artifacts/phase-50-multi-view-world-model-augmentation/`
- [x] `logs/pytest_multi_view_world_model.log`
- [x] `logs/pytest_cross_view_planner.log`
- [x] Final report at `docs/Persian/phases/reports/phase-50-multi-view-world-model-augmentation.md`

## نتیجه نهایی Phase50
Phase50 با موفقیت در scope تعریف‌شده اجرا شد:
- world model چند-نمایی (multi-view) و cross-view simulation پیاده‌سازی شد
- scoring و fallbackهای cross-view به planner/executor ادغام شدند
- telemetry/observability برای view-tagged predictions و score propagation ثبت می‌شود
- contracts به‌صورت additive گسترش یافتند
- replay / Kafka contract / idempotency / legacy compatibility حفظ شد (evidence-backed)
