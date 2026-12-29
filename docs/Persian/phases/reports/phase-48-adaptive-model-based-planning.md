# فاز ۴۸ — برنامه‌ریزی تطبیقی و مدل‌مبنا (Adaptive & Model-Based Decision Making)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase48 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Optional-by-Default`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-48-adaptive-model-based-planning.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/`

## 1) خلاصه Baseline و Gap فاز ۴۸

Baseline شامل فازهای ۴۳ تا ۴۷ بود:
- Phase43: `semantic_success`
- Phase44: `unified_failure_type`
- Phase45: `structured_observation / structure_representation / inferred_schema / drift_report`
- Phase46: `pre_action_state / post_action_state / state_diff_report`
- Phase47: `world_memory / world_model / predictive_planner` (advisory-only)

Gap باقی‌مانده:
- world-model و predictive planner فقط advisory بودند و روی انتخاب plan/step به‌صورت فعال اثر نمی‌گذاشتند.
- Planner رتبه‌بندی candidate plans را قبل از return نداشت.
- Executor تصمیم تطبیقی چندسیگناله برای branch/replan/wait/abort نداشت.

Phase48 این gap را با یک لایه deterministic و model-based پر می‌کند، با این قیدها:
- `disabled` به‌صورت پیش‌فرض (backward-compatible)
- Kafka envelope schema unchanged
- replay/golden determinism preserved

## 2) Architecture Overview (Adaptive + Model-Based, Optional)

### ماژول‌های جدید
- `src/aria/core/brain/adaptive_planning_config.py:10` → `AdaptivePlanningWeights`
- `src/aria/core/brain/adaptive_planning_config.py:22` → `AdaptivePlanningThresholds`
- `src/aria/core/brain/adaptive_planning_config.py:32` → `AdaptivePlanningConfig`
- `src/aria/core/brain/adaptive_planning_config.py:48` → `load_adaptive_planning_config(...)`
- `src/aria/core/brain/adaptive_decision_policy.py:23` → `RankedCandidate`
- `src/aria/core/brain/adaptive_decision_policy.py:43` → `RankReport`
- `src/aria/core/brain/adaptive_decision_policy.py:61` → `evaluate_plan_candidates(...)`
- `src/aria/core/brain/model_based_planner.py:19` → `simulate_and_score(...)`
- `src/aria/core/brain/model_based_planner.py:36` → `generate_and_rank_plans(...)`

### Flow (Text Diagram)
```text
PlannerNode
  -> build plan (existing template/LLM path, unchanged core policy)
  -> _build_adaptive_decision_diagnostics(...)
      -> load adaptive config
      -> model_based_planner.generate_and_rank_plans(...)
      -> world-model simulation + adaptive ranking
      -> returns selected_plan (only if active+enabled) + diagnostics
  -> memory_context["adaptive_decision"] = diagnostics
  -> return best ranked plan (active mode) OR original plan (disabled/advisory)

ExecutorNode (per step)
  -> _build_adaptive_pre_execution_decision(...)
      -> evaluate_plan_candidates(...) روی current/alternate candidates
  -> _adaptive_policy_gate_update(...)
      -> may return replan / wait_human / abort_task early
  -> optional alternate branch capability/params apply (validated)
  -> normal execution pipeline (existing semantics/unified/structural/state-diff/world-model)
  -> attach adaptive_decision_summary to ExecutionResult + ExecutionRecord + payload + learning summaries
```

### نکته معماری مهم
- برخلاف Phase47، این فاز در حالت `active` می‌تواند **plan selection** را تغییر دهد (semi-model-based / active influence).
- در حالت `disabled` یا `advisory` رفتار legacy حفظ می‌شود.

## 3) Contracts & Schemas (Additive Only)

### ExecutionResult / ExecutionRecord
- `ExecutionResult.adaptive_decision_summary` افزوده شد:
  - `src/aria/core/schemas/execution.py:396`
- `ExecutionRecord.adaptive_decision_summary` افزوده شد:
  - `src/aria/core/brain/state.py:106`

### Coexistence با Phase47 fields (بدون حذف/rename)
- `predicted_trajectory_scores` و `world_model_delta_summary` حفظ و propagate می‌شوند:
  - `src/aria/core/schemas/execution.py:394`
  - `src/aria/core/schemas/execution.py:395`
  - `src/aria/core/brain/state.py:104`
  - `src/aria/core/brain/state.py:105`

### Payload contract (additive only)
- `adaptive_decision_summary` به `payload.result` از طریق merge helper اضافه می‌شود:
  - `src/aria/core/brain/nodes/executor.py:3200`
- sample before/after payload:
  - `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/brain_step_completed_payload_before_after_sample.json`

### Kafka envelope safety
فایل‌های envelope/topic mapping unchanged:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/git_diff_event_contract_paths.txt` (خالی)

## 4) Implementation Summary (Current Behavior)

### A) Design Overview (Decision Logic + Weighting Schema)

#### Adaptive Decision Policy (deterministic multi-signal ranking)
`evaluate_plan_candidates(...)` در `src/aria/core/brain/adaptive_decision_policy.py:61` بر اساس ترکیب وزن‌دار سیگنال‌ها رتبه‌بندی می‌کند:
- `semantic_success_likelihood`
- `unified_failure_risk`
- `environment_effect_score`
- `structural_drift_risk` (به‌صورت stability = `1 - risk`)
- `observable_effect_confidence`
- `observable_state_diff_significance` (به‌صورت stability = `1 - significance`)
- `memory_similarity` (از world memory history stats)

تابع ترکیب امتیاز:
- `src/aria/core/brain/adaptive_decision_policy.py:247` → `_composite_score(...)`

#### Decision Actions (phase48)
خروجی `RankReport.selected_action` یکی از موارد زیر است:
- `commit_current_step`
- `simulate_alternative_path`
- `retry_action_with_exploration`
- `replan`
- `wait_for_human_approval`
- `abort_task`

قواعد threshold (deterministic):
- `abort_risk`
- `wait_human_risk`
- `replan_risk`
- `exploration_retry_risk_min`
- `alternate_path_min_score_delta`

### B) Model-Based Planner (active ranking via world model simulation)
`generate_and_rank_plans(...)` در `src/aria/core/brain/model_based_planner.py:36`:
1. candidate action-sequences را از plan فعلی + predictive planner می‌سازد
2. هر candidate را با world model simulate می‌کند
3. `score_predicted_outcomes(...)` را روی trajectory اعمال می‌کند
4. predictive rows را به adaptive policy می‌دهد
5. best candidate را انتخاب می‌کند (فقط در `mode=active`)

Single-sequence simulation helper:
- `src/aria/core/brain/model_based_planner.py:19` → `simulate_and_score(...)`

### C) PlannerNode Integration (active influence + diagnostics)
Planner integration points:
- `src/aria/core/brain/nodes/planner.py:734` → `_build_adaptive_decision_diagnostics(...)`
- `src/aria/core/brain/nodes/planner.py:765` → `generate_and_rank_plans(...)`
- template path memory_context attach:
  - `src/aria/core/brain/nodes/planner.py:289`
- LLM path memory_context attach:
  - `src/aria/core/brain/nodes/planner.py:412`

Behavior:
- `memory_context["adaptive_decision"]` شامل full diagnostics می‌شود:
  - `ranked_plan_list`
  - `rank_scores`
  - `simulation_trace_summaries`
  - rank report + weights/thresholds
- در `active` mode و score-delta کافی، planner می‌تواند `selected_plan` را برگرداند.

### D) ExecutorNode Integration (pre-execution adaptive gate + branching)
Executor integration points:
- pre-exec decision build:
  - `src/aria/core/brain/nodes/executor.py:2756` → `_build_adaptive_pre_execution_decision(...)`
  - `src/aria/core/brain/nodes/executor.py:2830` → `evaluate_plan_candidates(...)`
- gate update / early decisions:
  - `src/aria/core/brain/nodes/executor.py:2884` → `_adaptive_policy_gate_update(...)`
- main call-path hook:
  - `src/aria/core/brain/nodes/executor.py:706`
  - `src/aria/core/brain/nodes/executor.py:725`
- optional branch application + validation:
  - `src/aria/core/brain/nodes/executor.py:758`
  - `src/aria/core/brain/nodes/executor.py:762`

Adaptive summary propagation:
- attach to `ExecutionResult` / `ExecutionRecord`:
  - `src/aria/core/brain/nodes/executor.py:2643`
- parse-back from payload (synthetic reconstruction):
  - `src/aria/core/brain/nodes/executor.py:3080`
- payload merge:
  - `src/aria/core/brain/nodes/executor.py:3200`
- learning summary additive fields:
  - `src/aria/core/brain/nodes/executor.py:3257`
  - `src/aria/core/brain/nodes/executor.py:3260`

### E) Config (weights / horizon / thresholds / cutoffs)
Config loader and schema:
- `src/aria/core/brain/adaptive_planning_config.py:32`
- `src/aria/core/brain/adaptive_planning_config.py:48`

Fields added for Phase48:
- signal weights
- `simulation_horizon`
- thresholds (`replan/wait/abort/exploration/alternate-path-delta`)
- `max_plan_alternatives`
- `top_n_candidates`
- executor branching/wait/replan/abort toggles

## 5) Simulation, Ranking, and Decision Evidence (Artifact-backed)

### C) Simulation & Ranking Evidence
#### Sample model-based ranking (active mode)
Artifact:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/adaptive_model_based_ranking_samples.json`

Observed sample outputs (deterministic):
- `selected_action = simulate_alternative_path`
- `selected_candidate_id = candidate_seq_4`
- `current_candidate_id = candidate_current`
- `top_score = 1.95`
- `current_score = 1.15`
- `score_delta_vs_current = 0.8`
- `thresholds_triggered = ["alternate_path_delta"]`

Sample ranked result shows planner current (`web.navigate`) vs world-model candidate (`web.agent`) with history-derived `memory_similarity` influencing rank.

#### Raw simulation sample (single sequence)
Artifact:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/simulation_raw_samples_phase48.json`

Observed sample outputs:
- `horizon = 2`
- predicted semantic success likelihood: `0.75`
- predicted failure risk: `0.25`
- predicted effect score: `0.75`
- composite score: `0.725`

### D) Decision Logs / Threshold Triggers
Artifact:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/adaptive_decision_reasoning_samples.json`

Included decision cases:
1. Alternative path preferred (`simulate_alternative_path`)
2. Human approval threshold hit (`wait_for_human_approval`)
3. Abort threshold hit (`abort_task`)

Observed sample values:
- `ranking_prefer_alternative`: `top_score = 3.074`, `current_score = 0.85`, delta `2.224`
- `wait_for_human_threshold`: `thresholds_triggered = ["wait_human_risk"]`
- `abort_threshold`: `thresholds_triggered = ["abort_risk"]`

## 6) Testing Matrix & Compliance Checks

### Unit + Integration + Regression (core Phase43–48 compatibility)
Log:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/pytest_adaptive_model_based_core.log`

Result:
- `71 passed`

Includes Phase48 coverage for:
- adaptive decision policy ranking determinism and thresholds
- model-based planner ranking/selection and disabled compatibility
- planner adaptive integration (`disabled` and `active` modes)
- executor adaptive branching and pre-execution replan triggers
- contract defaults/additive propagation
- compatibility with Phases 43–47 regression stack

Key test refs:
- `tests/unit/core/brain/test_adaptive_decision_policy_phase48.py:13`
- `tests/unit/core/brain/test_adaptive_decision_policy_phase48.py:47`
- `tests/unit/core/brain/test_model_based_planner_phase48.py:30`
- `tests/unit/core/brain/test_planner_adaptive_phase48.py:18`
- `tests/unit/core/brain/test_planner_adaptive_phase48.py:41`
- `tests/unit/core/brain/test_executor_hardening.py:639`
- `tests/unit/core/brain/test_executor_hardening.py:734`
- `tests/unit/core/hand/test_contracts_adaptive_phase48.py:8`

### Idempotency / Telemetry / Adapter / Evidence contracts
Log:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/pytest_idempotency_kafka_contracts.log`

Result:
- `7 passed`

### Replay hashing + Golden traces
Log:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/pytest_replay_golden.log`

Result:
- `9 passed`

### Kafka contract / Legacy consumer compatibility
Log:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/pytest_legacy_consumers.log`

Result:
- `2 passed`

### Syntax / compile sanity
Log:
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/py_compile_phase48.log`

## 7) Determinism, Replay, and Non-Changes (Compliance Summary)

### Determinism verification
- adaptive decision policy deterministic (stable sort + pure weighted scoring)
- model-based planner deterministic (world-model + predictive planner + stable ranking)
- sample decision artifacts reproducible under same inputs

### Replay / Golden outcome
- replay hashing suite passed unchanged
- golden traces suite passed (no unexpected contract/order drift)

### Kafka envelope safety
- envelope/topic schema unchanged (diff file empty)

### Legacy compatibility
- legacy consumers (`learning`, `websocket`) passed with additive payload fields

### What is NOT changed (intentional)
- planner core replan policy (default path unchanged when adaptive disabled)
- policy wall / trust gate / judge logic
- exploration logic
- Kafka envelope schema / topic mapping
- idempotency semantics
- runtime side effects beyond normal execution path

## 8) Static Impact Analysis & Diff Evidence

### Static impact / line refs
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/static_impact_executionresult_callsites.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/static_adapter_execute_inventory.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_executor_planner_injection_points.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_adaptive_config.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_adaptive_policy.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_model_based_planner.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_executor_planner_schema_state.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_schema_state.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_line_refs_tests.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_contract_model_lines.txt`

### Diff / git evidence
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/git_diff_stat_phase48.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/git_diff_phase48.patch`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/phase48_touched_files.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/git_status_short.txt`
- `docs/Persian/phases/reports/artifacts/phase-48-adaptive-model-based-planning/artifact_file_index.txt`

## 9) Phase48 Fix Observed During Validation (شفاف‌سازی)

در حین تست‌های Phase48 یک regression کوچک در `PlannerNode` کشف و اصلاح شد:
- `adaptive_diag` در template path قبل از مقداردهی در return استفاده می‌شد.
- همچنین در `max_plan_attempts` branch ارجاع اشتباه به `plan` تعریف‌نشده وجود داشت.

این موارد با patch حداقلی در `src/aria/core/brain/nodes/planner.py` اصلاح شد و سپس تست‌های Phase48 دوباره اجرا شدند.

## 10) Artifacts Written (Required Output Inventory)

### Report file
- `docs/Persian/phases/reports/phase-48-adaptive-model-based-planning.md`

### Required evidence artifacts (Phase48)
- test logs (`pytest_*`, `py_compile_phase48.log`)
- diagnostic ranking samples (`adaptive_model_based_ranking_samples.json`)
- decision reasoning samples (`adaptive_decision_reasoning_samples.json`)
- simulation raw samples (`simulation_raw_samples_phase48.json`)
- payload additive sample (`brain_step_completed_payload_before_after_sample.json`)
- diff/static/line-ref artifacts (listed above)

## 11) فایل‌های تغییرکرده در Phase48 (Implementation Scope)

### Modified
- `src/aria/core/schemas/execution.py`
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/executor.py`
- `tests/unit/core/brain/test_executor_hardening.py`

### New
- `src/aria/core/brain/adaptive_planning_config.py`
- `src/aria/core/brain/adaptive_decision_policy.py`
- `src/aria/core/brain/model_based_planner.py`
- `tests/unit/core/brain/test_adaptive_decision_policy_phase48.py`
- `tests/unit/core/brain/test_model_based_planner_phase48.py`
- `tests/unit/core/brain/test_planner_adaptive_phase48.py`
- `tests/unit/core/hand/test_contracts_adaptive_phase48.py`

## نتیجه نهایی Phase48

فاز ۴۸ با موفقیت در scope تعریف‌شده اجرا شد:
- Adaptive Decision Policy چندسیگناله و deterministic اضافه شد.
- Model-Based Planner با world-model simulation برای ranking plan alternatives اضافه شد.
- Planner در حالت `active` می‌تواند plan را بر اساس ranking world-model تغییر دهد (semi-model-based active influence).
- Executor تصمیم تطبیقی pre-execution (branch/replan/wait/abort) را به‌صورت additive و optional دریافت می‌کند.
- `ExecutionResult` / `ExecutionRecord` / payload / learning summaries به‌صورت additive گسترش یافتند.
- replay hashing / golden traces / Kafka envelope safety / idempotency / legacy compatibility حفظ شدند (evidence-backed).
