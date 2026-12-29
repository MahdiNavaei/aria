# فاز ۵۴ — موتور State Sufficiency (Cross-Environment)

## 1) وضعیت اجرا / Execution Status
- وضعیت: `COMPLETED (Phase54 scope)`
- تاریخ اجرا: `2026-02-25`
- نوع تغییر: `Additive / Backward-Compatible / Deterministic-by-default / Safe-by-default`
- rollout default: `disabled`
- diagnostics default: `compact`
- مسیر گزارش (درخواست کاربر): `docs/Persian/phases/reports/phase-54-state-sufficiency-engine-cross-environment.md`
- نکته مسیر canonical: در این محیط ویندوز، مسیر `docs/...` و `Docs/...` از نظر filesystem معادل‌اند؛ طبق درخواست کاربر فقط **یک** فایل canonical با مسیر `docs/...` ساخته شد.

## 2) Baseline & Gap (Why Phase54)
قبل از Phase54، لایه‌های Phase43 تا Phase53 این قابلیت‌ها را اضافه کرده بودند:
- Phase43: `semantic_success`
- Phase44: `unified_failure_type`
- Phase45: `structured_observation / structure_representation / inferred_schema / drift_report`
- Phase46: `pre_action_state / post_action_state / state_diff_report`
- Phase47–53: world-model / adaptive planning / policy learning / skill library / learning-driven planner

شکاف باقی‌مانده:
- سیستم می‌توانست outcome را خوب **طبقه‌بندی/تحلیل** کند، اما قبل از اقدام بعدی یک لایه‌ی عمومی برای پاسخ به سؤال «آیا state فعلی به‌اندازه کافی کامل/پایدار/قابل اتکاست؟» نداشت.
- این شکاف cross-environment است (فقط وب نیست): وب، دسکتاپ، فایل/سند، CLI/tool/IDE، و orchestrations.

Phase54 این شکاف را با یک موتور deterministic برای `state sufficiency` پر می‌کند که قبل/حین مسیر planner/executor به‌صورت additive summary تولید می‌کند و در حالت پیش‌فرض رفتار legacy را تغییر نمی‌دهد.

## 3) Architecture Overview
### مفاهیم اصلی (Core Concepts)
- `StateSufficiencyProfile` (پروفایل آماده‌بودن state): `src/aria/core/brain/state_sufficiency_profiles.py:9`
- `StateSufficiencySignal` (سیگنال typed + deterministic): `src/aria/core/brain/state_sufficiency_signals.py:37`
- `StateSufficiencyAssessment` (خروجی ارزیابی): `src/aria/core/brain/state_sufficiency_engine.py:27`
- `StateSufficiencyConfig` و `StateSufficiencyProfilePolicy`: `src/aria/core/brain/state_sufficiency_config.py:19`, `src/aria/core/brain/state_sufficiency_config.py:31`
- موتور ارزیابی deterministic: `StateSufficiencyEngine` در `src/aria/core/brain/state_sufficiency_engine.py:72`

### ماژول‌های جدید Phase54
- `src/aria/core/brain/state_sufficiency_profiles.py`
- `src/aria/core/brain/state_sufficiency_signals.py`
- `src/aria/core/brain/state_sufficiency_observation_adapters.py`
- `src/aria/core/brain/state_sufficiency_config.py`
- `src/aria/core/brain/state_sufficiency_engine.py`

### Cross-environment adapters
تابع adapter اصلی:
- `adapt_observation_bundle(...)` → `src/aria/core/brain/state_sufficiency_observation_adapters.py:47`

adapterهای محیطی:
- Web: `src/aria/core/brain/state_sufficiency_observation_adapters.py:75`
- Desktop/Window: `src/aria/core/brain/state_sufficiency_observation_adapters.py:138`
- Filesystem/Document: `src/aria/core/brain/state_sufficiency_observation_adapters.py:163`
- Tool/CLI/IDE: `src/aria/core/brain/state_sufficiency_observation_adapters.py:186`
- Generic fallback: `src/aria/core/brain/state_sufficiency_observation_adapters.py:216`

### Integration points (Planner / Executor / Runtime)
#### PlannerNode (advisory-safe)
- Template path integration call: `src/aria/core/brain/nodes/planner.py:301`
- LLM path integration call: `src/aria/core/brain/nodes/planner.py:573`
- helper builder: `src/aria/core/brain/nodes/planner.py:1221`
- memory_context propagation keys:
  - `state_sufficiency_phase54`: `src/aria/core/brain/nodes/planner.py:430`
  - `state_sufficiency_phase54_compact`: `src/aria/core/brain/nodes/planner.py:435`
  - `state_sufficiency_phase54_runtime`: `src/aria/core/brain/nodes/planner.py:440`

#### ExecutorNode (additive feedback/annotation)
- Hand path annotation: `src/aria/core/brain/nodes/executor.py:974`
- `brain.*` success path annotation: `src/aria/core/brain/nodes/executor.py:1525`
- `brain.*` failure path annotation: `src/aria/core/brain/nodes/executor.py:1647`
- helperها:
  - `_sanitize_phase54_summary(...)`: `src/aria/core/brain/nodes/executor.py:2992`
  - `_attach_phase54_summaries(...)`: `src/aria/core/brain/nodes/executor.py:2998`
  - `_annotate_execution_result_state_sufficiency_phase54(...)`: `src/aria/core/brain/nodes/executor.py:3013`

#### Hand/runtime note
- Phase54 رفتار `HandExecutor` را patch نمی‌کند؛ integration در سطح `PlannerNode/ExecutorNode` و payload/result propagation انجام شده است.
- safety/trust/policy wall bypass نشده است.

### Flow diagram (text)
```text
PlannerNode
  -> load_state_sufficiency_config(state)
  -> StateSufficiencyEngine.build_planner_context(...)
  -> attach advisory summaries to memory_context (additive)
  -> continue legacy plan flow (default disabled => no behavior change)

ExecutorNode (after capability execution)
  -> _annotate_execution_result_state_sufficiency_phase54(...)
  -> engine.build_executor_feedback(...)
  -> attach compact summary to ExecutionResult + ExecutionRecord
  -> merge compact summary into payload.result (additive)
  -> emit learning outcome summary fields (additive)
```

### Advisory vs Active Guarded behavior
- `disabled`: annotate nothing / legacy behavior preserved
- `advisory`: summary تولید می‌شود، `selected_action=annotate_only`
- `active_guarded`: فقط recommendation bounded/non-privileged می‌دهد (مثل `request_reassess_capture`) و bypass امنیتی ندارد
- bounded guard action semantics: `src/aria/core/brain/state_sufficiency_engine.py:355`

## 4) Contracts & Schemas (Additive Only)
### فیلدهای additive جدید
- `ExecutionResult.state_sufficiency_summary`: `src/aria/core/schemas/execution.py:414`
- `ExecutionRecord.state_sufficiency_summary`: `src/aria/core/brain/state.py:124`

### Parse-back / serialization hardening (additive-safe)
- parse-back synthetic reconstruction sanitization:
  - `src/aria/core/brain/nodes/executor.py:4114`
  - `src/aria/core/brain/nodes/executor.py:4115`
- payload merge (additive only):
  - `src/aria/core/brain/nodes/executor.py:4277`
  - `src/aria/core/brain/nodes/executor.py:4278`
- learning outcome summary propagation (Phase54 fields):
  - `src/aria/core/brain/nodes/executor.py:4446`
  - `src/aria/core/brain/nodes/executor.py:4450`

### Kafka contract safety proof
Kafka envelope/topic contracts دست‌نخورده ماندند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد diff scoped:
- `docs/Persian/phases/reports/artifacts/phase-54-state-sufficiency-engine-cross-environment/git_diff_event_contract_paths.txt` (empty expected)

## 5) Implementation Details
### Config loading / sanitization
- config classes: `src/aria/core/brain/state_sufficiency_config.py:19`, `src/aria/core/brain/state_sufficiency_config.py:31`
- loader + deterministic sanitization: `src/aria/core/brain/state_sufficiency_config.py:141`
- safe fallback on invalid payload/config: `src/aria/core/brain/state_sufficiency_config.py:187`, `src/aria/core/brain/state_sufficiency_config.py:189`

### Deterministic scoring and verdict logic
- engine assess API: `src/aria/core/brain/state_sufficiency_engine.py:268`
- deterministic signal sort: `src/aria/core/brain/state_sufficiency_signals.py:127`
- profile-specific blocker logic: `src/aria/core/brain/state_sufficiency_engine.py:188`
- score/verdict construction: `src/aria/core/brain/state_sufficiency_engine.py:283`, `src/aria/core/brain/state_sufficiency_engine.py:330`

### Profile examples (implemented, cross-env)
نمونه پروفایل‌ها:
- Web readiness: `SEARCH_RESULTS_READY`, `LIST_EXTRACT_READY` (`src/aria/core/brain/state_sufficiency_profiles.py:12-13`)
- Filesystem/document: `FILE_WRITE_COMPLETE`, `SPREADSHEET_SCHEMA_READY` (`src/aria/core/brain/state_sufficiency_profiles.py:17-19`)
- Tool/CLI: `CLI_COMMAND_SETTLED` (`src/aria/core/brain/state_sufficiency_profiles.py:20`)
- محیط‌محور mapping: `profile_environment_hint(...)` در `src/aria/core/brain/state_sufficiency_profiles.py:44`

### Blocker / reason code semantics
نمونه reason codeها در engine:
- `S-STATE-INSUFFICIENT-UNKNOWN-PROFILE` → `src/aria/core/brain/state_sufficiency_engine.py:198`
- `S-STATE-INSUFFICIENT-MISSING-REQUIRED-SIGNALS` → `...:204`
- `S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION` → `...:211`, `...:227`, `...:239`
- `S-STATE-INSUFFICIENT-EARLY-CAPTURE` → `...:224`
- `S-STATE-INSUFFICIENT-FILE-NOT-STABLE` → `...:231`
- `S-STATE-INSUFFICIENT-TOOL-OUTPUT-NOT-SETTLED` → `...:237`
- `S-STATE-SUFFICIENT-WITH-WARNINGS` → `...:248`

### Diagnostics compact / verbose + payload truncation
- compact payload builder + truncation hard-cap:
  - `compact_summary_for_payload(...)` at `src/aria/core/brain/state_sufficiency_engine.py:102`
  - size budget fallback path `...:136-152`
  - compaction metrics `summary_compaction` at `...:152-158`
- diagnostics mode config/defaults:
  - `src/aria/core/brain/state_sufficiency_config.py:37`
  - payload caps `...:40-42`, sanitize clamps `...:178-180`

### Replay determinism handling
- deterministic summary fingerprints and compact summary generation are pure/no-network.
- evidence artifact (same input + reordered signal list => same output):
  - `docs/Persian/phases/reports/artifacts/phase-54-state-sufficiency-engine-cross-environment/replay_determinism_evidence_phase54.json`

## 6) Test Plan & Results
### Exact commands run
1. Targeted Phase54 unit/integration/cross-env/adversarial suite
```powershell
.\.venv\Scripts\python.exe -m pytest \
  tests/unit/core/brain/test_state_sufficiency_config_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_profiles_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_engine_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_serialization_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_cross_env_phase54.py \
  tests/unit/core/brain/test_planner_state_sufficiency_phase54.py \
  tests/unit/core/brain/test_executor_state_sufficiency_phase54.py \
  tests/unit/core/hand/test_contracts_state_sufficiency_phase54.py -q
```
نتیجه: `26 passed`
لاگ: `.../pytest_phase54_targeted.log`

2. Core non-regression on touched planner/executor coexistence (Phases 51.2/52/53)
```powershell
.\.venv\Scripts\python.exe -m pytest \
  tests/unit/core/brain/test_executor_hardening.py \
  tests/unit/core/brain/test_planner_learning_driven_phase53.py \
  tests/unit/core/brain/test_executor_learning_driven_phase53.py \
  tests/unit/core/brain/test_planner_skill_library_phase52.py \
  tests/unit/core/brain/test_executor_skill_library_phase52.py \
  tests/unit/core/brain/test_learning_signal_fusion_phase53.py \
  tests/unit/core/brain/test_policy_learning_hardening_phase51_2.py -q
```
نتیجه: `42 passed`
لاگ: `.../pytest_phase54_core_regression.log`

3. Idempotency / telemetry / adapter / evidence contracts
```powershell
.\.venv\Scripts\python.exe -m pytest \
  tests/unit/core/hand/idempotency/test_store_semantics.py \
  tests/unit/core/hand/test_telemetry.py \
  tests/unit/core/hand/test_adapter_contract_phase5.py \
  tests/unit/core/hand/test_evidence_pack_phase5.py \
  tests/unit/core/hand/test_contracts_state_sufficiency_phase54.py -q
```
نتیجه: `9 passed`
لاگ: `.../pytest_idempotency_kafka_contracts.log`

4. Replay hashing + golden traces
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/eval_harness/test_replay_hashing.py tests/unit/testing/test_golden_traces.py -q
```
نتیجه: `9 passed`
لاگ: `.../pytest_replay_golden.log`

5. Legacy consumers (learning/websocket)
```powershell
.\.venv\Scripts\python.exe -m pytest \
  tests/integration/test_learning.py::test_skill_extraction_from_similar_traces \
  tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity -q
```
نتیجه: `2 passed`
لاگ: `.../pytest_legacy_consumers.log`

6. Compile sanity
```powershell
.\.venv\Scripts\python.exe -m py_compile \
  src/aria/core/brain/state_sufficiency_profiles.py \
  src/aria/core/brain/state_sufficiency_signals.py \
  src/aria/core/brain/state_sufficiency_observation_adapters.py \
  src/aria/core/brain/state_sufficiency_config.py \
  src/aria/core/brain/state_sufficiency_engine.py \
  src/aria/core/brain/nodes/planner.py \
  src/aria/core/brain/nodes/executor.py \
  src/aria/core/schemas/execution.py \
  src/aria/core/brain/state.py \
  tests/unit/core/brain/test_state_sufficiency_config_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_profiles_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_engine_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_serialization_phase54.py \
  tests/unit/core/brain/test_state_sufficiency_cross_env_phase54.py \
  tests/unit/core/brain/test_planner_state_sufficiency_phase54.py \
  tests/unit/core/brain/test_executor_state_sufficiency_phase54.py \
  tests/unit/core/hand/test_contracts_state_sufficiency_phase54.py
```
نتیجه: `PASS`
لاگ: `.../py_compile_phase54.log`

### Test coverage notes
- Unit: config sanitization, deterministic scoring, verdict logic, serialization/parse-back, profiles/signals
- Integration: PlannerNode/ExecutorNode payload & history propagation
- Cross-env synthetic: web/file/cli/tool/desktop abstraction bundles
- Adversarial: missing signals, contradictory signals, stale observations, payload truncation, unknown profile/env bundle
- Determinism/replay: replay hashing + golden traces + phase54 deterministic evidence artifact

### Skipped tests
- هیچ موردی skip نشده است (در suiteهای اجراشده).

## 7) Evidence & Artifacts
### Artifact directory
- `docs/Persian/phases/reports/artifacts/phase-54-state-sufficiency-engine-cross-environment/`

### کلید شواهد Phase54
- Scoped diff/stat:
  - `git_diff_phase54.patch`
  - `git_diff_stat_phase54.txt`
- Scoped dirty worktree evidence:
  - `git_status_short.txt`
  - `phase54_git_status_subset.txt`
  - `phase54_touched_files.txt`
  - `phase54_diff_scope_note.txt`
- Line refs:
  - `phase54_line_refs_core.txt`
  - `phase54_contract_model_lines.txt`
  - `phase54_executor_planner_injection_points.txt`
  - `phase54_line_refs_tests.txt`
- Config / sample assessments:
  - `state_sufficiency_config_examples.json`
  - `state_sufficiency_sample_assessments.json`
- Determinism / payload / perf sanity:
  - `replay_determinism_evidence_phase54.json`
  - `payload_size_budget_report_phase54.json`
  - `performance_sanity_report_phase54.json`
- Kafka contract safety:
  - `git_diff_event_contract_paths.txt`
- Test logs:
  - `pytest_phase54_targeted.log`
  - `pytest_phase54_core_regression.log`
  - `pytest_idempotency_kafka_contracts.log`
  - `pytest_replay_golden.log`
  - `pytest_legacy_consumers.log`
  - `py_compile_phase54.log`

### Sample assessment outputs (evidence-backed)
از `state_sufficiency_sample_assessments.json`:
- `web_early_capture` → `verdict=INSUFFICIENT` با blockerها:
  - `S-STATE-INSUFFICIENT-EARLY-CAPTURE`
  - `S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION`
- `web_stabilized` → `verdict=SUFFICIENT`
- نمونه‌های file/cli/tool در همان artifact موجود و در تست‌های cross-env پوشش داده شده‌اند.

## 8) Self-Review & Adversarial Analysis
### Limitations / known partial runtime coverage
- adapterهای Desktop/IDE در Phase54 به‌صورت abstraction-level و synthetic test coverage پیاده‌سازی شده‌اند؛ runtime instrumentation کامل environment-specific ممکن است در فازهای بعدی گسترش یابد.
- engine خودش هیچ network I/O یا observer loop جدید اضافه نمی‌کند؛ فقط داده‌ی موجود runtime/payload را ارزیابی می‌کند.

### False positive / false negative risks
- false positive (insufficient while usable): در سیگنال‌های ناقص/ضدونقیض، مخصوصاً وقتی `required_signals` موجود نیستند.
- false negative (sufficient while unstable): اگر observation bundle از محیط upstream سیگنال‌های کلیدی (مثل `repeated_capture_consistency`) را تولید نکند.
- این ریسک‌ها در Phase54 عمداً با defaults safe (`disabled`) و `advisory`/`active_guarded` bounded مدیریت شده‌اند.

### Why defaults are safe
- default config `enabled=false`, `rollout_mode=disabled` (artifact: `state_sufficiency_config_examples.json`)
- summary fields optional + additive only
- Kafka envelope untouched
- replay/golden/idempotency/legacy suites پاس شده‌اند

### What remains for future phases (brief)
- گسترش producer-side instrumentation برای سیگنال‌های richer در runtime (بدون coupling site-specific)
- افزایش runtime coverage برای desktop/IDE adapters در مسیرهای واقعی
- (فازهای بعدی) استفاده policy-driven از summaries در نقاطی که governance اجازه می‌دهد، با rollout تدریجی

## 9) Final Validation & Exit Criteria
### تحقق اهداف Phase54
- [x] A) پیاده‌سازی additive + backward-compatible
- [x] B) abstractionهای cross-environment (web/desktop/filesystem/tool/generic)
- [x] C) deterministic scoring/verdict + tests
- [x] D) Planner/Executor integration safe-by-default
- [x] E) Optional additive summaries بدون contract break
- [x] F) تست‌های جامع (unit/integration/cross-env/adversarial/determinism) اجرا شدند
- [x] G) گزارش فارسی در مسیر requested `docs/...` نوشته شد
- [x] H) checkpoint ledger به‌روزرسانی شد
- [x] I) artifactهای شواهد تولید شدند
- [x] J) محدودیت‌ها و dirty worktree به‌صورت شفاف گزارش شد

### Compatibility status
- Kafka envelope/topic contracts: unchanged
- Legacy consumers: preserved (`2 passed`)
- Replay/golden determinism: preserved (`9 passed`)
- rollout default: `disabled` (safe-by-default)

### Recommended next phase(s) (brief)
- Phase55: runtime signal producer enrichment (cross-environment, non-site-specific) و rollout telemetry calibration برای کاهش false positives/negatives در `active_guarded`.
