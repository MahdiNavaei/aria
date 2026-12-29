# فاز ۴۷ — ادغام World Model + برنامه‌ریزی پیش‌بینانه + حافظه دینامیک محیط

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase47 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Advisory-Only`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-47-world-model-integration.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/`

## 1) خلاصه Baseline و Gap فاز ۴۷

قبل از این فاز، ARIA این لایه‌ها را داشت:
- Phase43: `semantic_success`
- Phase44: `unified_failure_type`
- Phase45: `structured_observation / structure_representation / inferred_schema / drift_report`
- Phase46: `pre_action_state / post_action_state / state_diff_report`

شکاف باقی‌مانده:
- سیستم state/semantic/structural signals را ثبت می‌کرد، اما **لایه‌ی advisory برای مدل‌سازی دینامیک محیط و شبیه‌سازی rollout آینده** نداشت.
- Planner هیچ simulation داخلی روی sequenceهای candidate نداشت (حتی به‌صورت advisory).
- حافظه‌ی transitionهای محیط به‌شکل first-class و قابل query برای sim-to-real alignment وجود نداشت.

Phase47 این شکاف را با سه ماژول pure و deterministic پر می‌کند:
- `world_memory.py`
- `world_model.py`
- `predictive_planner.py`

## 2) Architecture Overview (Additive / Advisory Only)

### ماژول‌های جدید
- `src/aria/core/brain/world_memory.py:14` → `append_transition(...)`
- `src/aria/core/brain/world_memory.py:70` → `query_similar_histories(...)`
- `src/aria/core/brain/world_memory.py:132` → `build_memory_index(...)`
- `src/aria/core/brain/world_model.py:34` → `WorldModelLearner`
- `src/aria/core/brain/world_model.py:43` → `update_model(...)`
- `src/aria/core/brain/world_model.py:116` → `predict_next_state(...)`
- `src/aria/core/brain/world_model.py:158` → `simulate_trajectory(...)`
- `src/aria/core/brain/predictive_planner.py:13` → `generate_candidate_action_sequences(...)`
- `src/aria/core/brain/predictive_planner.py:60` → `simulate_in_world_model(...)`
- `src/aria/core/brain/predictive_planner.py:73` → `score_predicted_outcomes(...)`

### Runtime integration points

#### Planner (advisory only)
- Template path memory_context advisory inject:
  - `src/aria/core/brain/nodes/planner.py:280`
- LLM path memory_context advisory inject:
  - `src/aria/core/brain/nodes/planner.py:396`
- Planner advisory builder:
  - `src/aria/core/brain/nodes/planner.py:661`

#### Executor (post-annotation world model integration)
- Hand path:
  - `src/aria/core/brain/nodes/executor.py:838`
- `brain.*` success path:
  - `src/aria/core/brain/nodes/executor.py:1342`
- `brain.*` failure path:
  - `src/aria/core/brain/nodes/executor.py:1417`
- Core helper:
  - `src/aria/core/brain/nodes/executor.py:2413`

### Sequence diagram (text)
```text
PlannerNode
  -> build/validate plan (unchanged)
  -> capture planning-state snapshot (Phase46 capture_state reuse)
  -> load world_memory from state.memory_context (if present)
  -> WorldModelLearner.update_model(recent_transitions)
  -> PredictivePlanner.generate_candidate_action_sequences(...)
  -> simulate_in_world_model(...)
  -> score_predicted_outcomes(...)
  -> attach advisory to memory_context["world_model_advisory"]
  -> return original plan unchanged

ExecutorNode (after existing semantic/unified/structural/state-diff/drift annotations)
  -> ensure memory_context
  -> optional inter-step bridge transition (prev_post_state -> current pre_action_state)
  -> append executed transition (pre_action_state + action + post_action_state + diff/drift + semantic/unified)
  -> WorldModelLearner.update_model(recent transitions)
  -> query_similar_histories(...)
  -> generate candidate sequences from current+upcoming planned steps
  -> simulate + score (advisory)
  -> attach predicted_trajectory_scores + world_model_delta_summary to ExecutionResult
  -> attach same to ExecutionRecord + memory_context["world_model_advisory_runtime"]
```

## 3) Contracts & Schemas

### Phase47 schema contracts (ExecutionResult)
این مدل‌ها در baseline فعلی schema از قبل وجود داشتند و در این فاز implementation/runtime integration روی آن‌ها تکمیل شد:
- `src/aria/core/schemas/execution.py:327` → `PredictedTrajectory`
- `src/aria/core/schemas/execution.py:340` → `ActionSequenceScore`
- `src/aria/core/schemas/execution.py:354` → `WorldModelSummary`
- `src/aria/core/schemas/execution.py:394` → `ExecutionResult.predicted_trajectory_scores`
- `src/aria/core/schemas/execution.py:395` → `ExecutionResult.world_model_delta_summary`

### ExecutionHistory propagation (new in this phase)
- `src/aria/core/brain/state.py:104` → `ExecutionRecord.predicted_trajectory_scores`
- `src/aria/core/brain/state.py:105` → `ExecutionRecord.world_model_delta_summary`

### Payload propagation (additive only)
`payload.result` حالا به‌صورت additive شامل world-model fields می‌شود:
- parse-back / synthetic reconstruction:
  - `src/aria/core/brain/nodes/executor.py:2666`
  - `src/aria/core/brain/nodes/executor.py:2669`
- merge into payload:
  - `src/aria/core/brain/nodes/executor.py:2775`
  - `src/aria/core/brain/nodes/executor.py:2783`

### Learning event summaries (additive)
فیلدهای summary جدید در `capability_outcome`:
- `world_model_transition_count`
- `world_model_mean_prediction_similarity`
- `world_model_memory_retrieval_count`
- `predictive_planner_best_score`
- `predictive_planner_best_semantic_success`

ارجاع:
- `src/aria/core/brain/nodes/executor.py:2827`

## 4) Implementation Details (Current Behavior)

### 4.1 World Memory (Environment Dynamics Store)
`world_memory.py` یک store JSON-safe و deterministic روی `state["memory_context"]["world_memory"]` نگه می‌دارد:
- append transition records:
  - `pre_state`, `action`, `post_state`, `state_diff_report`, `drift_report`
  - semantic/unified metadata
  - transition fingerprints
- query similar histories:
  - domain + action capability + state signatures
- index summary:
  - domain/action/effect counts + fingerprint

Artifactهای نمونه:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/world_model_prediction_samples.json`
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/planner_world_model_advisory_sample.json`

### 4.2 World Model Learner (Deterministic Transition Function)
`WorldModelLearner` یک transition-frequency model می‌سازد (advisory, pure, deterministic):
- latent key = hash(`state_signature + affordance_signature + action_capability + params_fingerprint`)
- جدول `f(s,a)->next` با frequency stats:
  - dominant next-state signature
  - diff-type distribution
  - semantic success likelihood
  - unified failure risk
  - effect score
  - structural drift risk
- `update_model(...)` metrics تولید می‌کند:
  - `transition_count`
  - `domain_transition_counts`
  - `mean_prediction_similarity`
  - `recent_prediction_similarity`

این implementation از gradient/LLM training استفاده نمی‌کند؛ مدل فعلی یک approximation deterministic و summary-based است.

### 4.3 Predictive Planner (Simulation Engine)
`predictive_planner.py` سه API pure می‌دهد:
- تولید candidate sequences (prefix/rotation variants از plan steps)
- simulation روی world model
- scoring بر اساس heuristic weights:
  - semantic success likelihood
  - unified failure risk
  - structural drift risk
  - environment effect score

این لایه **planner را تغییر نمی‌دهد**؛ فقط advisory می‌سازد.

### 4.4 Executor integration behavior
بعد از pipeline فازهای ۴۳–۴۶:
- semantic
- unified failure
- structure/schema
- observable state diff
- structural drift

Phase47 world-model hook اجرا می‌شود و:
1. transition را append می‌کند
2. learner را روی recent transitions update می‌کند
3. similar histories query می‌کند
4. candidate sequences را از current+upcoming plan steps می‌سازد
5. simulation + scoring می‌سازد
6. `ExecutionResult` / `ExecutionRecord` / `memory_context` را annotate می‌کند

## 5) World Model Training / Evaluation Metrics (Evidence-backed)

### 5.1 Controlled sample metrics (artifact)
از artifact:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/world_model_prediction_samples.json`

Metrics نمونه:
- `transition_count = 4`
- `domain_transition_counts.web = 4`
- `action_pattern_count = 2`
- `mean_prediction_similarity = 1.0`
- `recent_prediction_similarity = 1.0`

این metricها روی dataset کوچک و کنترل‌شده‌ی sample artifact هستند (برای اثبات correctness/determinism لایه، نه benchmark production).

### 5.2 Predictive rollout example (artifact)
نمونه rollout/scoring در همان artifact:
- candidate sequences شامل:
  - `web.navigate`
  - `web.navigate -> web.extract`
  - `web.extract -> web.navigate`
- رتبه‌بندی scored:
  - بهترین sequence: `web.navigate` (score بالاتر، failure_risk کمتر)

### 5.3 Planner advisory sample
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/planner_world_model_advisory_sample.json`
- شامل:
  - `world_model_delta_summary`
  - `predicted_trajectory_scores`
  - `retrieved_similar_histories`

## 6) Test Matrix & Evidence Logs

### 6.1 Core Phase47 + compatibility regression (Phase43–46 + Phase47)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/pytest_world_model_core.log`

نتیجه:
- `58 passed`

پوشش:
- world memory append/query determinism
- world model predictive accuracy
- simulation planning ranking (learned vs unseen path)
- planner advisory injection (template path)
- executor propagation to payload/history/memory_context
- backward compatibility contracts (Phase43–46 + Phase47)

### 6.2 Idempotency / Telemetry / Adapter / Evidence contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/pytest_idempotency_kafka_contracts.log`

نتیجه:
- `7 passed`

### 6.3 Replay hashing + golden traces
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/pytest_replay_golden.log`

نتیجه:
- `9 passed`

### 6.4 Legacy consumer compatibility (learning/websocket)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/pytest_legacy_consumers.log`

نتیجه:
- `2 passed`

## 7) Determinism, Replay, and Contract Safety

### 7.1 Determinism
- world_memory append/query/index deterministic (hash/canonical ordering)
- world_model update/predict/simulate deterministic (frequency-based, no randomness)
- predictive planner candidate generation/scoring deterministic (sorted ranking + stable fingerprints)

شواهد تست:
- `tests/unit/core/brain/test_world_model_phase47.py`
- لاگ core: `.../pytest_world_model_core.log`

### 7.2 Replay hashing safety
- replay hashing test suite pass:
  - `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/pytest_replay_golden.log`

### 7.3 Kafka envelope/topic schema safety
فایل‌های envelope/topic mapping تغییر نکردند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد diff:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/git_diff_event_contract_paths.txt` (خالی)

### 7.4 Payload growth (additive only)
فیلدهای جدید فقط داخل `payload.result` اضافه می‌شوند:
- `predicted_trajectory_scores`
- `world_model_delta_summary`

نمونه before/after:
- `docs/Persian/phases/reports/artifacts/phase-47-world-model-integration/brain_step_completed_payload_before_after_sample.json`

## 8) Static Impact Analysis & Diff Evidence

### Static artifacts
- `.../static_impact_executionresult_callsites.txt`
- `.../static_adapter_execute_inventory.txt`
- `.../phase47_executor_planner_injection_points.txt`
- `.../phase47_contract_model_lines.txt`
- `.../phase47_line_refs_schema_state.txt`
- `.../phase47_line_refs_executor_planner.txt`
- `.../phase47_line_refs_world_memory.txt`
- `.../phase47_line_refs_world_model.txt`
- `.../phase47_line_refs_predictive_planner.txt`
- `.../phase47_line_refs_tests.txt`

### Diff / git evidence
- `.../git_diff_stat_phase47.txt`
- `.../git_diff_phase47.patch`
- `.../phase47_git_status_subset.txt`
- `.../phase47_touched_files.txt`
- `.../git_head.txt`
- `.../git_status_short.txt`

نکته:
- worktree پروژه از قبل dirty بوده است؛ artifactهای diff/status فقط برای traceability ثبت شده‌اند.

## 9) Risk Assessment (Current Phase47 behavior)

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- world-model predictions/summaries به `payload.result` اضافه شدند.
- محدودسازی:
  - candidate cap (`<=5`)
  - recent transitions cap
  - summary-based predictions (نه full raw traces)

2. **Planner behavior drift**
- world-model فقط به `memory_context["world_model_advisory"]` می‌رود.
- plan selection/replan/policy/trust untouched است.

3. **Determinism drift**
- هیچ randomness یا network I/O در world modules وجود ندارد.
- replay/golden tests پاس شدند.

4. **Legacy consumer parse drift**
- fields همگی additive هستند.
- legacy tests پاس شدند.

## 10) What Is NOT Changed (Intentional)

این فاز عمداً تغییر نمی‌دهد:
- planner replan policy
- planner core decision policy
- policy wall
- trust gate / judge logic
- exploration logic
- Kafka envelope schema / topic mapping
- idempotency semantics
- runtime side effects (no extra action execution)

## 11) فایل‌های تغییرکرده در Phase47 (Implementation scope)

### Modified
- `src/aria/core/brain/state.py`
  - افزودن world-model fields به `ExecutionRecord`
- `src/aria/core/brain/nodes/executor.py`
  - world-model annotation integration + payload/history/learning propagation
- `src/aria/core/brain/nodes/planner.py`
  - advisory-only predictive planning injection در `memory_context`
- `tests/unit/core/brain/test_executor_hardening.py`
  - integration regression test برای world-model propagation

### New
- `src/aria/core/brain/world_memory.py`
- `src/aria/core/brain/world_model.py`
- `src/aria/core/brain/predictive_planner.py`
- `tests/unit/core/brain/test_world_model_phase47.py`
- `tests/unit/core/brain/test_planner_world_model_phase47.py`
- `tests/unit/core/hand/test_contracts_world_model_phase47.py`

## نتیجه نهایی Phase47

فاز ۴۷ با موفقیت در scope تعریف‌شده اجرا شد:
- world memory + world model + predictive planner به‌صورت deterministic و advisory-only اضافه شدند
- integration در `PlannerNode` و `ExecutorNode` انجام شد بدون تغییر behavior تصمیم‌گیری core
- `ExecutionResult`/`ExecutionRecord` world-model fields در runtime/history/payload propagate می‌شوند
- replay hashing / Kafka envelope safety / idempotency / legacy compatibility حفظ شدند (evidence-backed)
