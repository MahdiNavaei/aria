# فاز ۵۱ — موتور یادگیری هیوریستیک و Policy برای Planner

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase51 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Deterministic (default advisory)`
- تاریخ اجرا: `2026-02-25`
- مسیر گزارش: `docs/Persian/phases/reports/phase-51-planner-heuristic-policy-learning-engine.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/`

## 1) Baseline و Gap فاز ۵۱

قبل از این فاز، ARIA لایه‌های زیر را داشت:
- Phase43: `semantic_success`
- Phase44: `unified_failure_type`
- Phase45: `structural_intelligence`
- Phase46: `observable state diff`
- Phase47: `world model` + `predictive planner` (advisory)
- Phase48: `adaptive/model-based decision policy`
- Phase49: `hierarchical long-horizon planning`
- Phase50: `multi-view / cross-view world model augmentation`

شکاف باقی‌مانده:
- planner diagnostics و world-model scoring وجود داشت، اما یک **موتور policy learning** که وزن‌های تصمیم‌گیری planner را بر اساس:
  - feedback شبیه‌سازی،
  - feedback معلم/QLoRA،
  - runtime outcomes
  به‌روزرسانی کند، وجود نداشت.
- حلقه‌ی learning بین planner و executor برای policy weights به‌صورت first-class و deterministic ثبت/propagate نمی‌شد.

Phase51 این شکاف را با `PolicyLearningEngine` و integration در `PlannerNode` / `ExecutorNode` پر می‌کند.

## 2) Architecture Overview (Additive, Deterministic)

### ماژول‌های جدید
- `src/aria/core/brain/policy_learning_config.py:10` → `PolicyLearningSources`
- `src/aria/core/brain/policy_learning_config.py:19` → `PolicyLearningThresholds`
- `src/aria/core/brain/policy_learning_config.py:28` → `PolicyLearningConfig`
- `src/aria/core/brain/policy_learning_config.py:47` → `load_policy_learning_config(...)`
- `src/aria/core/brain/policy_learning_engine.py:55` → `PolicyLearningEngine`
- `src/aria/core/brain/policy_learning_engine.py:64` → `prepare_preplan_context(...)`
- `src/aria/core/brain/policy_learning_engine.py:147` → `finalize_planner_cycle(...)`
- `src/aria/core/brain/policy_learning_engine.py:467` → `_rank_planner_candidates_with_learned_policy(...)`
- `src/aria/core/brain/policy_learning_engine.py:546` → `_update_policy_weights(...)`
- `src/aria/core/brain/policy_learning_engine.py:810` → `finalize_execution_feedback(...)`

### Runtime integration points

#### PlannerNode
- pre-plan policy-learning context:
  - `src/aria/core/brain/nodes/planner.py:251`
  - `src/aria/core/brain/nodes/planner.py:413`
- adaptive diagnostics now consume policy-learning weight overrides:
  - `src/aria/core/brain/nodes/planner.py:255`
  - `src/aria/core/brain/nodes/planner.py:417`
  - `src/aria/core/brain/nodes/planner.py:868`
  - `src/aria/core/brain/nodes/planner.py:924`
- finalize planner-cycle policy-learning summary:
  - `src/aria/core/brain/nodes/planner.py:270`
  - `src/aria/core/brain/nodes/planner.py:432`
  - `src/aria/core/brain/nodes/planner.py:831`

#### ExecutorNode
- hand path annotation:
  - `src/aria/core/brain/nodes/executor.py:948`
- `brain.*` success path annotation:
  - `src/aria/core/brain/nodes/executor.py:1478`
- `brain.*` failure path annotation:
  - `src/aria/core/brain/nodes/executor.py:1579`
- executor-side Phase51 helper:
  - `src/aria/core/brain/nodes/executor.py:2790`
- payload parse-back and additive merge:
  - `src/aria/core/brain/nodes/executor.py:3696`
  - `src/aria/core/brain/nodes/executor.py:3836`
- learning summary propagation (`capability_outcome`):
  - `src/aria/core/brain/nodes/executor.py:3857`
  - `src/aria/core/brain/nodes/executor.py:3938`

### Flow (text)
```text
PlannerNode
  -> load PolicyLearningConfig from state/user_preferences
  -> PolicyLearningEngine.prepare_preplan_context(...)
     - collect teacher feedback signals
     - collect QLoRA runs signals
     - collect recent runtime outcomes
     - TD-like weight update (guarded)
  -> pass adaptive_weight_overrides into adaptive planner diagnostics
  -> run existing world-model/adaptive/hierarchical diagnostics (unchanged core policy path)
  -> PolicyLearningEngine.finalize_planner_cycle(...)
     - integrate simulation feedback + ranking + confidence propagation
  -> store summary in memory_context["planner_policy_learning"]

ExecutorNode (after existing Phase43-50 annotations)
  -> PolicyLearningEngine.finalize_execution_feedback(...)
     - summarize runtime outcome from execution_result payload
     - update policy weights (TD-like) with guardrails
  -> attach planner_policy_learning_summary to ExecutionResult + ExecutionRecord
  -> propagate to payload.result + learning summaries
```

## 3) Contracts & Schema Extensions (Additive)

### ExecutionResult
- `src/aria/core/schemas/execution.py:401`
  - `planner_policy_learning_summary: dict[str, Any] | None = None`

### ExecutionRecord
- `src/aria/core/brain/state.py:111`
  - `planner_policy_learning_summary: dict[str, Any] | None = None`

### Backward compatibility
- فیلدها optional/additive هستند.
- parse-back در Executor برای replay/synthetic payload اضافه شده و field قدیمی را rename/remove نمی‌کند:
  - `src/aria/core/brain/nodes/executor.py:3696`
  - `src/aria/core/brain/nodes/executor.py:3698`

## 4) Implementation Details (Current Behavior)

### 4.1 PolicyLearningConfig
`PolicyLearningConfig` و زیرمدل‌ها منابع و guardrailها را کنترل می‌کنند:
- منابع قابل استفاده:
  - `simulation_feedback`
  - `teacher_feedback`
  - `qlora_feedback`
  - `runtime_outcomes`
- پارامترهای learning:
  - `learning_rate`
  - `td_discount`
  - `reward_momentum`
- guardrails:
  - `divergence_guard_threshold`
  - `freeze_update_if_low_confidence_and_high_divergence`
  - `safe_bias_divergence_threshold`

ارجاعات:
- `src/aria/core/brain/policy_learning_config.py:10`
- `src/aria/core/brain/policy_learning_config.py:19`
- `src/aria/core/brain/policy_learning_config.py:28`
- `src/aria/core/brain/policy_learning_config.py:33`
- `src/aria/core/brain/policy_learning_config.py:34`
- `src/aria/core/brain/policy_learning_config.py:35`

### 4.2 Planner pre-plan policy learning
`prepare_preplan_context(...)` به‌صورت deterministic سیگنال‌ها را جمع می‌کند:
- lessonهای retrieved / teacher feedback (inline + file)
- QLoRA runs file
- recent runtime outcomes از state/execution history
- confidence aggregation
- reward aggregation
- TD-like weight update (guarded)

خروجی این مرحله شامل:
- `policy_state`
- `adaptive_weight_overrides`
- `teacher_feedback_summary`
- `qlora_feedback_summary`
- `runtime_feedback_summary`
- `confidence_propagation`
- `reward_signal`
- `td_update`

ارجاع:
- `src/aria/core/brain/policy_learning_engine.py:64`

### 4.3 Planner cycle finalization (simulation/world-model feedback loop)
`finalize_planner_cycle(...)` سیگنال‌های simulation/world-model/adaptive/hierarchical را روی preplan context اعمال می‌کند و summary نهایی planner را می‌سازد:
- `simulation_feedback_summary`
- `policy_ranked_paths`
- `policy_score_logs`
- `policy_recommendation`
- `world_model_feedback_loop`
- `policy_fingerprint`

این summary در `memory_context["planner_policy_learning"]` ذخیره می‌شود و پایه‌ی executor feedback loop می‌شود.

ارجاع:
- `src/aria/core/brain/policy_learning_engine.py:147`

### 4.4 Planner adaptive override integration (Phase51 → Phase48 bridge)
Phase51 وزن‌های یادگرفته‌شده را فقط به‌صورت additive وارد adaptive diagnostics می‌کند:
- `policy_learning_context["adaptive_weight_overrides"]`
- ثبت diagnostic flag:
  - `policy_learning_weight_overrides_applied`

ارجاعات:
- `src/aria/core/brain/nodes/planner.py:868`
- `src/aria/core/brain/nodes/planner.py:872`
- `src/aria/core/brain/nodes/planner.py:924`

### 4.5 Executor feedback loop (planner policy learning runtime close-loop)
`_annotate_execution_result_planner_policy_learning_phase51(...)` در executor:
1. config را می‌خواند
2. summary موجود planner را از memory_context می‌گیرد
3. runtime outcome را از payload execution_result خلاصه می‌کند
4. `finalize_execution_feedback(...)` را اجرا می‌کند
5. summary به‌روزشده را در:
   - `memory_context["planner_policy_learning"]`
   - `memory_context["planner_policy_learning_runtime"]`
   - `ExecutionResult.planner_policy_learning_summary`
   - `ExecutionRecord.planner_policy_learning_summary`
   ذخیره می‌کند.

ارجاعات:
- `src/aria/core/brain/nodes/executor.py:2790`
- `src/aria/core/brain/nodes/executor.py:2801`
- `src/aria/core/brain/nodes/executor.py:2814`
- `src/aria/core/brain/nodes/executor.py:2821`

### 4.6 Payload + learning propagation
- `payload.result` به‌صورت additive فیلد جدید را دریافت می‌کند:
  - `planner_policy_learning_summary`
  - `src/aria/core/brain/nodes/executor.py:3836`
- parse-back replay/synthetic نیز field را reconstruct می‌کند:
  - `src/aria/core/brain/nodes/executor.py:3696`
- `capability_outcome` summary مقادیر Phase51 را اضافه می‌کند (reward/confidence/TD/guardrail):
  - `src/aria/core/brain/nodes/executor.py:3938`

## 5) Evidence Artifacts (Phase51)

### Sample outputs (engine + payload propagation)
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/policy_learning_engine_samples.json`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/planner_policy_learning_advisory_sample.json`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/brain_step_completed_payload_before_after_sample.json`

### Static impact / line refs / injection points
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/static_impact_executionresult_callsites.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_line_refs_core.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_line_refs_policy_learning_engine.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_executor_planner_injection_points.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_line_refs_tests.txt`

### Diff / traceability
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_diff_stat_phase51.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_diff_phase51.patch`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/phase51_touched_files.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_diff_event_contract_paths.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_status_short.txt`

نکته:
- `git diff` فایل‌های untracked را پوشش نمی‌دهد؛ برای همین `phase51_git_status_subset.txt` و `phase51_touched_files.txt` جداگانه ثبت شده‌اند.

## 6) Test Matrix (Evidence-backed)

### 6.1 Targeted Phase51 tests
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/pytest_phase51_targeted.log`

نتیجه:
- `18 passed`

پوشش:
- integration teacher feedback / QLoRA file signals
- simulation feedback propagation
- TD-like policy update and divergence guardrails
- planner integration and adaptive override visibility
- executor feedback-loop propagation to payload/history/memory_context
- additive contract defaults

### 6.2 Core Phase43–51 compatibility regression
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/pytest_phase51_core_regression.log`

نتیجه:
- `127 passed`

پوشش:
- Phase43–49 unit suites
- Phase50 multi-view suites
- Phase51 new engine/planner/executor suites
- `tests/unit/core/brain/test_executor_hardening.py`

### 6.3 Idempotency / Telemetry / Adapter / Evidence contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/pytest_idempotency_kafka_contracts.log`

نتیجه:
- `14 passed`

### 6.4 Replay hashing + golden traces
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/pytest_replay_golden.log`

نتیجه:
- `9 passed`

### 6.5 Legacy consumer compatibility
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/pytest_legacy_consumers.log`

نتیجه:
- `2 passed`

### 6.6 Syntax compile sanity
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/py_compile_phase51.log`

نتیجه:
- PASS

## 7) Determinism / Replay / Kafka Contract Safety

### 7.1 Determinism
- `PolicyLearningEngine` pure/deterministic است:
  - hashing/canonical JSON برای fingerprints
  - بدون randomness
  - بدون external network I/O
- TD-like update و ranking rule-based هستند و فقط از input summaries استفاده می‌کنند.

### 7.2 Replay / golden stability
- replay hashing و golden traces پاس شدند:
  - `.../pytest_replay_golden.log`

### 7.3 Kafka envelope/topic schema unchanged
فایل‌های زیر دست‌نخورده ماندند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-51-planner-heuristic-policy-learning-engine/git_diff_event_contract_paths.txt` (خالی)

## 8) Risk Assessment (Current Phase51 behavior)

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- `planner_policy_learning_summary` به `payload.result` اضافه می‌شود.
- additive است و fieldهای قبلی را تغییر نمی‌دهد.

2. **Planner behavior drift**
- در حالت پیش‌فرض (disabled) رفتار legacy حفظ می‌شود.
- integration Phase51 به‌صورت config-gated است.

3. **Divergence in policy updates**
- guardrails در config/thresholds وجود دارد:
  - freeze update در low-confidence + high-divergence
  - safe-bias activation

4. **Contract drift**
- `ExecutionResult` / `ExecutionRecord` فقط field اختیاری جدید گرفته‌اند.
- hand contract/replay/legacy tests پاس شدند.

## 9) What Is NOT Changed (Intentional)

این فاز عمداً تغییر نمی‌دهد:
- Kafka envelope schema / topic mapping
- idempotency semantics
- policy wall / trust gate / judge logic
- exploration logic
- runtime side effects (اکشن اضافه اجرا نمی‌کند)
- core planner structure (فقط additive policy-learning diagnostics/feedback loop)

## 10) فایل‌های تغییرکرده (Phase51 scope)

### Modified
- `src/aria/core/schemas/execution.py`
  - افزودن `ExecutionResult.planner_policy_learning_summary`
- `src/aria/core/brain/state.py`
  - افزودن `ExecutionRecord.planner_policy_learning_summary`
- `src/aria/core/brain/nodes/planner.py`
  - preplan + finalize integration برای policy learning
  - adaptive override bridge
- `src/aria/core/brain/nodes/executor.py`
  - executor feedback loop integration + payload/history/learning propagation

### New
- `src/aria/core/brain/policy_learning_config.py`
- `src/aria/core/brain/policy_learning_engine.py`
- `tests/unit/core/brain/test_policy_learning_engine_phase51.py`
- `tests/unit/core/brain/test_planner_policy_learning_phase51.py`
- `tests/unit/core/brain/test_executor_policy_learning_phase51.py`
- `tests/unit/core/hand/test_contracts_policy_learning_phase51.py`

## 11) نتیجه نهایی Phase51

فاز ۵۱ با موفقیت در scope تعریف‌شده اجرا شد:
- `PolicyLearningEngine` به‌صورت deterministic و additive پیاده‌سازی شد
- feedback از teacher/QLoRA/runtime/simulation وارد planner policy learning loop شد
- integration در `PlannerNode` و `ExecutorNode` انجام شد
- summary به `ExecutionResult` / `ExecutionRecord` / payload / learning summaries propagate می‌شود
- replay hashing / Kafka contract safety / idempotency / legacy compatibility حفظ شدند (evidence-backed)

## 12) نکته اجرایی (policy فایل گزارش)

طبق درخواست کاربر، برای Phase51 فقط **یک فایل گزارش canonical** ساخته شد و mirror report ایجاد نشد.
