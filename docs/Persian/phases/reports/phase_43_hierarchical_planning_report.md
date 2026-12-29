# فاز ۴۹ — برنامه‌ریزی سلسله‌مراتبی / بلندافق (Hierarchical / Long-Horizon Planning)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase49 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Optional-by-Default (mode-driven)`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش (canonical): `docs/Persian/phases/reports/phase-49-hierarchical-long-horizon-planning.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/`
- مسیر تحویلی موردنیاز prompt (exact path): `docs/Persian/phases/reports/phase_43_hierarchical_planning_report.md`

## 1) خلاصه Baseline و Gap فاز ۴۹

Baseline شامل لایه‌های Phase43 تا Phase48 بود:
- Phase43: `semantic_success`
- Phase44: `unified_failure_type`
- Phase45: `structured_observation / structure_representation / inferred_schema / drift_report`
- Phase46: `pre_action_state / post_action_state / state_diff_report`
- Phase47: `world_memory / world_model / predictive_planner` (advisory-only)
- Phase48: `adaptive/model-based ranking` با امکان active plan selection (اختیاری)

Gap باقی‌مانده قبل از Phase49:
- decomposition چندسطحی (high/mid/low) به‌صورت first-class وجود نداشت.
- propagation امتیازها در سلسله‌مراتب planning مستند/typed نبود.
- recovery رسمی برای divergence بین simulation و outcome واقعی در runtime وجود نداشت.
- حلقه incremental update برای world-model به‌صورت per-step summary و قابل‌audit در runtime وجود نداشت.

Phase49 این gap را با سه جزء اصلی پر می‌کند:
- `hierarchical_long_horizon_planner.py`
- `simulation_divergence_recovery.py`
- `hierarchical_planning_config.py`

## 2) Architecture Overview (Hierarchical + Long-Horizon + Recovery)

### ماژول‌های جدید
- `src/aria/core/brain/hierarchical_planning_config.py:10` → `HierarchicalScoreWeights`
- `src/aria/core/brain/hierarchical_planning_config.py:21` → `HierarchicalRecoveryThresholds`
- `src/aria/core/brain/hierarchical_planning_config.py:31` → `HierarchicalPlanningConfig`
- `src/aria/core/brain/hierarchical_planning_config.py:49` → `load_hierarchical_planning_config(...)`
- `src/aria/core/brain/hierarchical_long_horizon_planner.py:16` → `generate_hierarchical_long_horizon_plan(...)`
- `src/aria/core/brain/hierarchical_long_horizon_planner.py:209` → `_rank_hierarchical_paths(...)`
- `src/aria/core/brain/hierarchical_long_horizon_planner.py:268` → `_propagate_scores(...)`
- `src/aria/core/brain/hierarchical_long_horizon_planner.py:421` → `_world_model_planner_api_contract(...)`
- `src/aria/core/brain/simulation_divergence_recovery.py:10` → `evaluate_simulation_divergence(...)`
- `src/aria/core/brain/simulation_divergence_recovery.py:107` → `decide_recovery_strategy(...)`
- `src/aria/core/brain/simulation_divergence_recovery.py:162` → `update_incremental_world_model_loop(...)`

### Runtime integration points
#### PlannerNode (hierarchical diagnostics + optional active selection)
- template path integration: `src/aria/core/brain/nodes/planner.py:253`
- LLM path integration: `src/aria/core/brain/nodes/planner.py:387`
- helper builder: `src/aria/core/brain/nodes/planner.py:809`
- hierarchical generator call: `src/aria/core/brain/nodes/planner.py:848`

#### ExecutorNode (runtime divergence + recovery + incremental loop)
- pre-exec hierarchical recovery gate: `src/aria/core/brain/nodes/executor.py:773`
- hand-path phase49 annotation hook: `src/aria/core/brain/nodes/executor.py:932`
- `brain.*` success path hook: `src/aria/core/brain/nodes/executor.py:1449`
- `brain.*` failure path hook: `src/aria/core/brain/nodes/executor.py:1537`
- phase49 annotation helper: `src/aria/core/brain/nodes/executor.py:2713`
- divergence evaluator call: `src/aria/core/brain/nodes/executor.py:2748`
- recovery strategy call: `src/aria/core/brain/nodes/executor.py:2759`
- incremental update loop call: `src/aria/core/brain/nodes/executor.py:2765`
- pre-exec recovery handler: `src/aria/core/brain/nodes/executor.py:2924`

### Flow (Text Diagram)
```text
PlannerNode
  -> build/validate base plan (existing logic)
  -> Phase48 adaptive/model-based diagnostics (existing)
  -> Phase49 hierarchical_long_horizon planner
      -> decompose plan to high/mid/low levels
      -> use world-model + phase48 ranks to score hierarchical paths
      -> propagate scores across hierarchy
      -> build world_model_planner_api contract summary
  -> attach diagnostics to memory_context["hierarchical_planning"]
  -> return selected hierarchical-ranked plan only when enabled+active (otherwise legacy-compatible)

ExecutorNode (per step)
  -> pre-execution hierarchical recovery gate
      -> consumes hierarchical_recovery_hint (if pending)
      -> may early-return replan / wait_human / abort (deterministic)
  -> normal execution pipeline (Phase43..48)
  -> Phase49 annotation
      -> evaluate simulation divergence (predicted vs actual outcome)
      -> choose recovery strategy (threshold-based)
      -> update incremental world-model loop summary
      -> attach hierarchical_planning_summary + simulation_divergence_summary
      -> persist in ExecutionResult / ExecutionRecord / payload.result / memory_context
```

## 3) Contracts & Schemas (Additive Only)

### ExecutionResult additions (Phase49)
- `src/aria/core/schemas/execution.py:397` → `hierarchical_planning_summary: dict[str, Any] | None`
- `src/aria/core/schemas/execution.py:398` → `simulation_divergence_summary: dict[str, Any] | None`

### ExecutionRecord additions (Phase49)
- `src/aria/core/brain/state.py:107` → `hierarchical_planning_summary: dict[str, Any] | None`
- `src/aria/core/brain/state.py:108` → `simulation_divergence_summary: dict[str, Any] | None`

### Coexistence با فازهای قبلی (بدون drift)
Phase49 روی فیلدهای Phase47/48 سوار می‌شود و آن‌ها را حذف/rename نمی‌کند:
- `src/aria/core/schemas/execution.py:396` → `adaptive_decision_summary`
- `src/aria/core/schemas/execution.py:394` → `predicted_trajectory_scores`
- `src/aria/core/schemas/execution.py:395` → `world_model_delta_summary`
- `src/aria/core/brain/state.py:106` → `adaptive_decision_summary`
- `src/aria/core/brain/state.py:104` → `predicted_trajectory_scores`
- `src/aria/core/brain/state.py:105` → `world_model_delta_summary`

### Payload/result propagation (additive only)
- parse-back (synthetic execution result reconstruction):
  - `src/aria/core/brain/nodes/executor.py:3334`
  - `src/aria/core/brain/nodes/executor.py:3337`
- merge into `payload.result`:
  - `src/aria/core/brain/nodes/executor.py:3461`
  - `src/aria/core/brain/nodes/executor.py:3465`

### Learning summary propagation (additive)
Phase49 summary fields به `capability_outcome` اضافه می‌شوند:
- `hierarchical_top_path_id`
- `hierarchical_top_path_score`
- `hierarchical_ranked_path_count`
- `simulation_divergence_score`
- `simulation_divergence_severity`
- `simulation_recovery_action`

ارجاع:
- `src/aria/core/brain/nodes/executor.py:3528`
- `src/aria/core/brain/nodes/executor.py:3544`

### Kafka envelope/topic contract safety
فایل‌های envelope/topic mapping تغییر نکردند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_diff_event_contract_paths.txt` (خالی)

## 4) Implementation Summary (Current Behavior)

### 4.1 Hierarchical Long-Horizon Planner (high/mid/low decomposition + score propagation)
`generate_hierarchical_long_horizon_plan(...)` در `src/aria/core/brain/hierarchical_long_horizon_planner.py:16`:
1. plan فعلی را به سه سطح تفکیک می‌کند:
   - `high_level`
   - `mid_level`
   - `low_level`
2. candidate pathها را (با کمک rankهای Phase48/world-model) رتبه‌بندی می‌کند.
3. score propagation بین levelها را محاسبه می‌کند.
4. API summary برای world-model/planner interaction می‌سازد.
5. در `mode=active` می‌تواند `selected_plan` برگرداند (فعال‌سازی واقعی decision-support).

### 4.2 World Model / Planner API (Phase49 explicit interface)
API contract summary به‌صورت artifact و runtime summary تولید می‌شود:
- artifact: `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/world_model_planner_api_samples.json`

مشخصات sample (evidence-backed):
- `interface_version = phase49.hierarchical.world_model_planner_api.v1`
- `long_horizon_steps = 6`
- `max_hierarchical_candidates = 8`
- `phase48_ranked_plan_list_count = 5`
- `phase48_rank_scores_count = 5`

این interface صریحاً schemaهای زیر را مستند می‌کند:
- `simulation_trace_schema`
- `score_propagation_schema`
- planner inputs/outputs summary

### 4.3 Active decision influence (planner side)
برخلاف Phase47 (advisory-only)، در Phase49 لایه hierarchical می‌تواند در حالت فعال روی خروجی planner اثر بگذارد.

Artifact sample:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/hierarchical_long_horizon_planning_samples.json`

نتایج sample (evidence-backed):
- `selected_plan_changed = true`
- decomposition counts:
  - `high_level = 2`
  - `mid_level = 3`
  - `low_level = 5`
- top ranked hierarchical path:
  - `path_id = candidate_seq_6`
  - `score = 2.28`
  - `hierarchical_composite_score = 0.64`
- current plan candidate:
  - `path_id = candidate_current`
  - `score = 1.04`
- rank-report sample:
  - `selected_action = simulate_alternative_path`
  - `score_delta_vs_current = 1.24`
  - `thresholds_triggered = ["alternate_path_delta"]`
  - `candidate_count = 7`
  - `history transition_count = 12`

### 4.4 Simulation divergence detection + recovery strategy (executor side)
Phase49 در executor outcome واقعی را با predictionهای top hierarchical path مقایسه می‌کند.

Artifact sample:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/simulation_divergence_recovery_samples.json`

نمونه divergence report (evidence-backed):
- `prediction_valid = true`
- `prediction_confidence = 0.871`
- `divergence_score = 1.0`
- `divergence_severity = critical`
- `divergence_reasons = [semantic_mismatch, failure_risk_mismatch, effect_mismatch, drift_mismatch]`
- `hierarchical_context_present = true`
- `hierarchical_mode = active`

نمونه recovery strategy (threshold-based, deterministic):
- `selected_recovery_action = abort_task`
- `triggered_thresholds = ["abort_divergence"]`
- `advisory_only = false`

### 4.5 Gradual update loop for world model (incremental per-step summary)
`update_incremental_world_model_loop(...)` در `src/aria/core/brain/simulation_divergence_recovery.py:162` خلاصه incremental loop را در memory_context/runtime نگه می‌دارد.

Artifact sample (same file):
- first update:
  - `update_count = 1`
  - `last_transition_count = 12`
  - `mean_prediction_similarity = 0.88`
  - `divergence_streak = 1`
- second update:
  - `update_count = 2`
  - `last_transition_count = 13`
  - `mean_prediction_similarity = 0.81`
  - `last_divergence_score = 0.33`
  - `mean_divergence = 0.665`
  - `divergence_streak = 0`

این لایه training واقعی QLoRA/gradient نیست؛ یک loop summary/runtime statistics برای incremental adaptation observability است.

### 4.6 Executor integration behavior (precise current behavior)
Phase49 integration در executor این کارها را additively انجام می‌دهد:
1. pre-exec hint مصرف می‌کند (`hierarchical_recovery_hint`) و از مصرف دوباره جلوگیری می‌کند (pending/consumed tracking)
2. execution result را با hierarchical summary annotate می‌کند
3. divergence و recovery strategy را محاسبه و attach می‌کند
4. incremental world-model loop summary را در `memory_context["world_model_incremental_update_loop"]` به‌روزرسانی می‌کند
5. payload/result و execution history را sync می‌کند
6. learning summaries را با فیلدهای Phase49 enrich می‌کند

ارجاعات کلیدی:
- pre-exec gate: `src/aria/core/brain/nodes/executor.py:2924`
- annotation core: `src/aria/core/brain/nodes/executor.py:2713`
- attach to result/history: `src/aria/core/brain/nodes/executor.py:2697`
- memory_context updates (`world_model_incremental_update_loop`, `hierarchical_recovery_hint`):
  - `src/aria/core/brain/nodes/executor.py:2776`
  - `src/aria/core/brain/nodes/executor.py:2782`

## 5) Integration Testing & Recovery Validation (Evidence-backed)

### 5.1 Core Phase43–49 compatibility + Phase49 integration tests
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/pytest_hierarchical_core.log`

نتیجه:
- `81 passed`

پوشش شامل:
- Phase43 semantic outcome compatibility
- Phase44 unified failure classifier compatibility
- Phase45 structural intelligence compatibility
- Phase46 observable state diff compatibility
- Phase47 world model integration compatibility
- Phase48 adaptive/model-based planner compatibility
- Phase49 hierarchical planner + divergence recovery + executor/planner integration

ارجاع تست‌های Phase49:
- `tests/unit/core/brain/test_hierarchical_long_horizon_planner_phase49.py:26`
- `tests/unit/core/brain/test_hierarchical_long_horizon_planner_phase49.py:34`
- `tests/unit/core/brain/test_simulation_divergence_recovery_phase49.py:11`
- `tests/unit/core/brain/test_planner_hierarchical_phase49.py:18`
- `tests/unit/core/brain/test_planner_hierarchical_phase49.py:37`
- `tests/unit/core/brain/test_executor_hierarchical_phase49.py:31`
- `tests/unit/core/hand/test_contracts_hierarchical_phase49.py:8`

### 5.2 Idempotency / Telemetry / Adapter / Evidence contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/pytest_idempotency_kafka_contracts.log`

نتیجه:
- `7 passed`

### 5.3 Replay hashing + golden traces
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/pytest_replay_golden.log`

نتیجه:
- `9 passed`

### 5.4 Legacy consumer compatibility (learning/websocket)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/pytest_legacy_consumers.log`

نتیجه:
- `2 passed`

### 5.5 Syntax compile sanity
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/py_compile_phase49.log`

نتیجه:
- `PASS`

## 6) Prompt Deliverables Mapping (Phase49)

### A) API documentation for world model ↔ hierarchical planner
تحویل‌شده از طریق:
- گزارش فعلی (بخش 2 و 4.2)
- artifact نمونه API:
  - `world_model_planner_api_samples.json`

### B) Simulation feedback system documentation
تحویل‌شده از طریق:
- گزارش فعلی (بخش 4.3 و 4.4)
- artifactها:
  - `hierarchical_long_horizon_planning_samples.json`
  - `simulation_divergence_recovery_samples.json`

### C) Fallback and recovery strategies report
تحویل‌شده از طریق:
- گزارش فعلی (بخش 4.4 و 4.5)
- runtime code refs:
  - `src/aria/core/brain/simulation_divergence_recovery.py:107`
  - `src/aria/core/brain/nodes/executor.py:2924`

### D) Full integration test report
تحویل‌شده از طریق:
- بخش 5 گزارش
- لاگ‌های pytest در artifact directory

### E) Final report in prompt-specified path
تحویل‌شده با mirror فایل:
- `docs/Persian/phases/reports/phase_43_hierarchical_planning_report.md`

## 7) Determinism, Replay, and Contract Safety

### 7.1 Determinism guarantees (current implementation)
- hierarchical planning decomposition/ranking deterministic است (stable sorting + deterministic hashes/score propagation).
- divergence evaluator/recovery strategy rule-based و بدون randomness است.
- incremental world-model loop summary purely accumulative و deterministic است.

شواهد:
- core tests پاس (`pytest_hierarchical_core.log`)
- replay/golden suites پاس (`pytest_replay_golden.log`)

### 7.2 Kafka envelope/topic schema safety
- envelope/topic mapping files unchanged.
- artifact diff خالی:
  - `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_diff_event_contract_paths.txt`

### 7.3 Payload growth is additive-only
نمونه before/after payload:
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/brain_step_completed_payload_before_after_sample.json`

مشاهده sample:
- payload `after` شامل فیلدهای جدید Phase49 است:
  - `hierarchical_planning_summary`
  - `simulation_divergence_summary`
- فیلدهای legacy حذف/rename نشده‌اند.

## 8) Static Impact Analysis & Diff Evidence

### Static analysis artifacts
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/static_impact_executionresult_callsites.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/static_adapter_execute_inventory.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_executor_planner_injection_points.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_contract_model_lines.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_line_refs_hierarchical_config.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_line_refs_hierarchical_planner.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_line_refs_divergence_recovery.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_line_refs_executor_planner_schema_state.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_line_refs_tests.txt`

### Diff / git evidence artifacts
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_diff_stat_phase49.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_diff_phase49.patch`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_touched_files.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/phase49_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/git_status_short.txt`
- `docs/Persian/phases/reports/artifacts/phase-49-hierarchical-long-horizon-planning/artifact_file_index.txt`

## 9) Risk Assessment (Current Phase49 behavior)

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- summaryهای hierarchical/divergence به `payload.result` اضافه شدند.
- کنترل‌شده با summary-only payload (نه full raw traces).

2. **Planner behavior drift**
- تغییر رفتار planner فقط در صورت `enabled + active` اعمال می‌شود.
- مسیر disabled/backward-compatible با تست پوشش داده شده است.

3. **False recovery triggers**
- recovery strategy صرفاً threshold-based است و روی `prediction_confidence` + `divergence_score` + severities تکیه دارد.
- مسیرهای pre-exec gate deterministic و traceable هستند.

4. **Contract drift برای consumerهای قدیمی**
- همه فیلدها additive هستند.
- legacy consumer tests پاس شده‌اند.

### موارد عمداً خارج از scope
- تغییر policy wall / trust gate / judge logic
- تغییر exploration logic
- تغییر Kafka envelope schema / topic mapping
- تغییر idempotency semantics
- runtime side effects اضافی برای simulation (simulation pure و offline است)

## 10) فایل‌های تغییرکرده در Phase49 (Implementation scope)

### Modified
- `src/aria/core/schemas/execution.py`
  - افزودن فیلدهای Phase49 به `ExecutionResult`
- `src/aria/core/brain/state.py`
  - افزودن فیلدهای Phase49 به `ExecutionRecord`
- `src/aria/core/brain/nodes/planner.py`
  - integration لایه hierarchical/long-horizon در planner (diagnostics + optional active selection)
- `src/aria/core/brain/nodes/executor.py`
  - pre-exec recovery gate + divergence/recovery/incremental-loop annotation + payload/history/learning propagation
- `tests/unit/core/brain/test_executor_hardening.py`
  - regression coverage برای coexistence فازهای قبلی با Phase49

### New
- `src/aria/core/brain/hierarchical_planning_config.py`
- `src/aria/core/brain/hierarchical_long_horizon_planner.py`
- `src/aria/core/brain/simulation_divergence_recovery.py`
- `tests/unit/core/brain/test_hierarchical_long_horizon_planner_phase49.py`
- `tests/unit/core/brain/test_simulation_divergence_recovery_phase49.py`
- `tests/unit/core/brain/test_planner_hierarchical_phase49.py`
- `tests/unit/core/brain/test_executor_hierarchical_phase49.py`
- `tests/unit/core/hand/test_contracts_hierarchical_phase49.py`

## 11) نتیجه نهایی Phase49

فاز ۴۹ با موفقیت در scope تعریف‌شده اجرا شد:
- hierarchical/long-horizon decomposition (high → mid → low) به runtime/planner اضافه شد
- world-model/planner API به‌صورت صریح و artifact-backed تعریف و مستند شد
- simulation score propagation در سلسله‌مراتب planning پیاده‌سازی شد
- divergence recovery strategies و incremental world-model update loop به executor اضافه شد
- integration tests + replay/golden + idempotency + legacy consumer compatibility پاس شدند
- Kafka envelope/topic schema unchanged باقی ماند (evidence-backed)
