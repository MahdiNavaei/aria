# فاز ۵۵ — Observation Fabric (Cross-Environment Runtime Signal Producer Enrichment)

## 1. Assumptions

### 1.1 وضعیت اجرا و رزومه
- وضعیت: `COMPLETED (Phase55 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Deterministic-by-default / Safe-by-default`
- تاریخ اجرا: `2026-02-25`
- رزومه: از آخرین checkpoint معتبر در `Docs/AGENTS_LEDGER.md` (`[54.1]`)
- اسناد حاکمیتی بازخوانی شدند:
  - `Docs/AGENTS.md`
  - `Docs/AI_ENGINEERING_CONSTITUTION.md`

### 1.2 مسیر گزارش (الزام prompt)
- مسیر requested (lowercase): `docs/Persian/phases/reports/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment.md`
- در محیط فعلی ویندوز (case-insensitive)، `docs/...` و `Docs/...` به همان مسیر فایل resolve می‌شوند.
- طبق درخواست کاربر، فقط **یک فایل گزارش canonical** ساخته شد (بدون mirror duplicate).

### 1.3 فرض‌های فنی / محدودیت‌ها
- Phase55 تولیدکننده‌ی signal است، نه evaluator sufficiency (Phase54 evaluator باقی می‌ماند).
- این فاز هیچ LLM dependency جدیدی برای capture اضافه نمی‌کند.
- worktree از قبل dirty بود؛ هیچ reset/clean/discard انجام نشد. diffها به scope Phase55 محدود و شفاف گزارش شده‌اند (`dirty_worktree_scope_note.txt`).

---

## 2. Architecture

### 2.1 Baseline & Gap (چرا Phase55 لازم بود)
قبل از Phase55، Phase54 (`State Sufficiency Engine`) می‌توانست sufficiency را ارزیابی کند، اما کیفیت ارزیابی مستقیماً به کیفیت observation producer وابسته بود. شکاف producer-side:
- نبود bundle versioned و cross-environment برای observation
- نبود repeated-capture stability summary استاندارد
- نبود compact/verbose dual output با قرارداد ثابت
- نبود redaction/capping deterministic در producer layer
- نبود handshake versioned/explicit با Phase54 در سطح signal تولیدی

Phase55 این شکاف را با Observation Fabric پر می‌کند: یک لایه تولیدکننده‌ی observation bundle که به‌صورت additive روی Planner/Executor سوار می‌شود و Phase54 را feed می‌کند.

### 2.2 مفاهیم اصلی (Core Concepts)
پیاده‌سازی مفاهیم فاز ۵۵ در `src/aria/core/observation/observation_bundle_models.py` انجام شده است:
- `ObservationSignalRecord` (`src/aria/core/observation/observation_bundle_models.py:10`)
- `ObservationChannel` (`src/aria/core/observation/observation_bundle_models.py:23`)
- `ObservationStabilitySummary` (`src/aria/core/observation/observation_bundle_models.py:32`)
- `ObservationBundle` (`src/aria/core/observation/observation_bundle_models.py:43`)

### 2.3 ماژول‌های Phase55 (Production)
ماژول‌های جدید Observation Fabric:
- `src/aria/core/observation/observation_fabric_config.py`
- `src/aria/core/observation/observation_fabric_engine.py`
- `src/aria/core/observation/observation_bundle_models.py`
- `src/aria/core/observation/observation_channels.py`
- `src/aria/core/observation/observation_normalization.py`
- `src/aria/core/observation/observation_normalization_helpers.py`
- `src/aria/core/observation/observation_serialization.py`
- `src/aria/core/observation/observation_stability.py`
- `src/aria/core/observation/observation_redaction.py`
- `src/aria/core/observation/observation_integration_helpers.py`

ارجاعات line-ref در artifact:
- `docs/Persian/phases/reports/artifacts/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment/phase55_line_refs_core_observation_modules.txt`

### 2.4 مرز Producer / Consumer (Phase55 vs Phase54)
- مسئولیت Phase55: تولید observation bundle و signal/channel های normalize شده + stability statistics
- مسئولیت Phase54: sufficiency assessment / verdict / decision policy

نقطه handshake صریح در Phase54:
- `src/aria/core/brain/state_sufficiency_engine.py:383` (`_merge_phase55_signals_into_data`)
- `src/aria/core/brain/state_sufficiency_engine.py:437`
- `src/aria/core/brain/state_sufficiency_engine.py:579`

### 2.5 Flow Diagram (Text)
```text
PlannerNode / ExecutorNode
  -> load_observation_fabric_config(...)
  -> ObservationFabricEngine(...)
  -> capture_bundle(environment_family, observation_data, repeated_capture_observations?)
      -> redaction
      -> normalization
      -> build_channels_for_environment(...)
      -> bounded channel/signal caps
      -> analyze_capture_stability(...)
      -> compact_summary + verbose_diagnostics
  -> attach compact summary to ExecutionResult / ExecutionRecord / memory_context
  -> produce phase54_handshake payload (signals + stability + compact summary)

Phase54 State Sufficiency Engine
  -> merges Phase55 signal payloads (if present)
  -> evaluates sufficiency (Phase54 logic, unchanged)
```

---

## 3. Contracts & Schemas

### 3.1 Versioning Strategy
در `ObservationFabricEngine`:
- `VERSION = "phase55.observation_fabric_engine.v1"` (`src/aria/core/observation/observation_fabric_engine.py:32`)
- `BUNDLE_SCHEMA_VERSION = "phase55.observation_bundle.v1"` (`src/aria/core/observation/observation_fabric_engine.py:33`)
- `SUMMARY_SCHEMA_VERSION = "phase55.observation_fabric.summary.v1"` (`src/aria/core/observation/observation_fabric_engine.py:34`)

### 3.2 Config / Capture Policy (typed + sanitized)
- `ObservationCapturePolicy` و `ObservationFabricConfig` در:
  - `src/aria/core/observation/observation_fabric_config.py:9`
  - `src/aria/core/observation/observation_fabric_config.py:28`
- loader/sanitizer:
  - `src/aria/core/observation/observation_fabric_config.py:80` (`load_observation_fabric_config`)

ویژگی‌های contract:
- rollout modes: `disabled`, `advisory`, `active_guarded`
- repeated capture bounded (`count<=5`, window bounded)
- payload caps per bundle/channel/signal
- redaction mode typed (`standard|strict|none`)
- env-specific overrides

### 3.3 Additive field changes (Execution contracts)
Phase55 فقط field اختیاری اضافه کرده است:
- `ExecutionResult.observation_fabric_summary`
  - `src/aria/core/schemas/execution.py:415`
- `ExecutionRecord.observation_fabric_summary`
  - `src/aria/core/brain/state.py:125`

شواهد line refs:
- `docs/Persian/phases/reports/artifacts/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment/phase55_line_refs_contract_model_changes.txt`

### 3.4 Parse-back / Legacy compatibility
پیاده‌سازی parse-back و sanitize:
- `sanitize_compact_summary(...)` در `src/aria/core/observation/observation_serialization.py:19`
- `parse_bundle_best_effort(...)` در `src/aria/core/observation/observation_serialization.py:25`

شواهد parse-back compatibility:
- `docs/Persian/phases/reports/artifacts/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment/parseback_compatibility_evidence_phase55.json`
  - legacy minimal bundle parse-back
  - future additive fields tolerated
  - malformed summary sanitized (`NaN/inf -> null`, truncation applied)

### 3.5 Kafka Contract Safety (non-breaking)
Kafka envelope/topic contracts عمداً دست‌نخورده ماندند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد diff:
- `docs/Persian/phases/reports/artifacts/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment/git_diff_event_contract_paths.txt` (خالی)

---

## 4. Implementation

### 4.1 Observation Fabric Engine (core behavior)
کلاس اصلی:
- `ObservationFabricEngine` در `src/aria/core/observation/observation_fabric_engine.py:31`

نقاط کلیدی:
- `capture_bundle(...)` در `src/aria/core/observation/observation_fabric_engine.py:147`
- `build_planner_context(...)` در `src/aria/core/observation/observation_fabric_engine.py:244`
- `build_executor_feedback(...)` در `src/aria/core/observation/observation_fabric_engine.py:294`
- handshake helper:
  - `_phase54_handshake_payload(...)` در `src/aria/core/observation/observation_fabric_engine.py:235`

### 4.2 Cross-environment channel producers
channel routing:
- `build_channels_for_environment(...)` در `src/aria/core/observation/observation_channels.py:41`

environment families covered:
- `web` (`_web_channels`)
- `desktop` / `windows ui` (`_desktop_channels`)
- `filesystem` / `document` / `spreadsheet` (`_filesystem_channels`)
- `tool` / `cli` / `ide` (`_tool_channels`)
- `generic` fallback (`_generic_channels`)

نکات طراحی:
- channel-level `ObservationSignalRecord` تولید می‌شود
- signal keys normalize می‌شوند (`normalize_signal_key`)
- values normalize/cap می‌شوند (`normalize_observation_value`)
- channel fingerprints deterministic هستند

### 4.3 Repeated capture + Stability Analysis (bounded)
تحلیل stability در:
- `src/aria/core/observation/observation_stability.py:10` (`analyze_capture_stability`)

رفتار:
- capture list خالی -> `unknown`
- 1 capture -> `single_capture`
- consistency score بر اساس کلیدهای selected یا union keys
- verdict های bounded:
  - `converged`
  - `partially_stable`
  - `unstable`
  - `single_capture`
  - `unknown`

شواهد:
- `stability_replay_outputs_phase55.json`
- `sample_observation_bundles_phase55.json` (web unstable/stabilized, desktop unstable->stable, filesystem, tool)

### 4.4 Normalization Rules (deterministic)
پیاده‌سازی normalization:
- `src/aria/core/observation/observation_normalization.py`
  - `normalize_observation_value(...)` (`:63`)
  - `canonical_json(...)` (`:101`)
  - `normalize_signal_key(...)` (`:105`)
- helper channel payload normalization:
  - `src/aria/core/observation/observation_normalization_helpers.py:9`

پوشش فنی:
- ordering canonicalization
- NaN/inf sanitization
- unicode normalization (شامل Persian/Arabic edge cases via tests)
- bounded truncation برای list/string/depth

### 4.5 Compact vs Verbose outputs
در `ObservationFabricEngine`:
- compact summary builder:
  - `_bundle_compact_summary(...)` (`src/aria/core/observation/observation_fabric_engine.py:43`)
- verbose diagnostics:
  - `_verbose_bundle(...)` (`src/aria/core/observation/observation_fabric_engine.py:131`)

رفتار:
- `compact_summary`: bounded, deterministic, propagation-safe
- `verbose_diagnostics`: richer payload (در mode=`verbose`)
- truncation markers:
  - `summary_compaction.truncated`
  - `summary_compaction.truncated_fields`
  - `bundle.truncation`
  - `bundle.omitted_sections`

شواهد:
- `sample_observation_bundle_summaries_phase55.json`
- `performance_sanity_report_phase55.json`

### 4.6 Redaction / Safety
پیاده‌سازی redaction:
- `src/aria/core/observation/observation_redaction.py`

پوشش:
- token/secret-like text redaction
- deterministic output under same input
- strict/standard/none modes
- string caps برای کاهش payload leakage

شواهد:
- `tests/unit/core/observation/test_observation_redaction_phase55.py`
- `phase55_config_examples.json` (redaction mode examples)

### 4.7 Serialization / Determinism
پیاده‌سازی:
- `deterministic_fingerprint(...)` (`src/aria/core/observation/observation_serialization.py:9`)
- `canonical_bundle_json(...)` (`:13`)

شواهد determinism:
- `serialization_determinism_evidence_phase55.json`
  - same semantic inputs (reordered keys) => same bundle fingerprint
  - compact summary deterministic equality (excluding explicit runtime timestamp + derived summary fingerprint)

### 4.8 Planner / Executor integration (additive, safe-by-default)
Planner integration (imports + helper + memory_context propagation):
- `src/aria/core/brain/nodes/planner.py:24-25`
- `_build_observation_fabric_phase55_planner_context(...)` at `src/aria/core/brain/nodes/planner.py:1273`
- memory_context keys attached in planner paths:
  - `observation_fabric_phase55`
  - `observation_fabric_phase55_compact`
  - `observation_fabric_phase55_runtime`
  - `observation_fabric_phase55_last_data`

Executor integration:
- annotation hook invocations:
  - hand path `src/aria/core/brain/nodes/executor.py:976`
  - `brain.*` success path `src/aria/core/brain/nodes/executor.py:1534`
  - `brain.*` failure path `src/aria/core/brain/nodes/executor.py:1663`
- core helpers:
  - `_attach_phase55_summaries(...)` `src/aria/core/brain/nodes/executor.py:3021`
  - `_annotate_execution_result_observation_fabric_phase55(...)` `src/aria/core/brain/nodes/executor.py:3036`
- payload merge / parse-back / learning summaries:
  - parse-back synthetic restore `src/aria/core/brain/nodes/executor.py:4204-4207`
  - payload merge `src/aria/core/brain/nodes/executor.py:4370-4371`
  - learning outcome fields `src/aria/core/brain/nodes/executor.py:4544-4549`

شواهد line refs:
- `phase55_line_refs_planner_executor_integration.txt`

### 4.9 Phase54 Handshake (explicit compatibility)
Phase55 compact summary produces:
- `observation_fabric_summary`
- `phase55_observation_signals`
- `phase55_observation_stability`

Phase54 merges these via `_merge_phase55_signals_into_data(...)`:
- `src/aria/core/brain/state_sufficiency_engine.py:383`

شواهد runtime/handshake:
- `phase55_phase54_handshake_samples.json`

---

## 5. Tests

### 5.1 Test commands run (exact commands used in this execution)

#### Targeted Phase55 suite
```powershell
.venv\Scripts\python.exe -m pytest `
  tests/unit/core/observation/test_observation_fabric_config_phase55.py `
  tests/unit/core/observation/test_observation_bundle_models_phase55.py `
  tests/unit/core/observation/test_observation_normalization_phase55.py `
  tests/unit/core/observation/test_observation_serialization_phase55.py `
  tests/unit/core/observation/test_observation_stability_phase55.py `
  tests/unit/core/observation/test_observation_redaction_phase55.py `
  tests/unit/core/observation/test_observation_fabric_engine_phase55.py `
  tests/unit/core/brain/test_phase55_observation_phase54_handshake.py `
  tests/unit/core/brain/test_planner_observation_fabric_phase55.py `
  tests/unit/core/brain/test_executor_observation_fabric_phase55.py `
  tests/unit/core/hand/test_contracts_observation_fabric_phase55.py -q
```

#### Core regression (touched prior-phase coexistence / planner-executor paths)
```powershell
.venv\Scripts\python.exe -m pytest `
  tests/unit/core/brain/test_executor_hardening.py `
  tests/unit/core/brain/test_state_sufficiency_config_phase54.py `
  tests/unit/core/brain/test_state_sufficiency_profiles_phase54.py `
  tests/unit/core/brain/test_state_sufficiency_engine_phase54.py `
  tests/unit/core/brain/test_state_sufficiency_serialization_phase54.py `
  tests/unit/core/brain/test_state_sufficiency_cross_env_phase54.py `
  tests/unit/core/brain/test_planner_state_sufficiency_phase54.py `
  tests/unit/core/brain/test_executor_state_sufficiency_phase54.py `
  tests/unit/core/brain/test_planner_learning_driven_phase53.py `
  tests/unit/core/brain/test_executor_learning_driven_phase53.py `
  tests/unit/core/brain/test_learning_signal_fusion_phase53.py `
  tests/unit/core/brain/test_policy_learning_hardening_phase51_2.py -q
```

#### Idempotency / Telemetry / Adapter / Evidence contracts
```powershell
.venv\Scripts\python.exe -m pytest `
  tests/unit/core/hand/idempotency/test_store_semantics.py `
  tests/unit/core/hand/test_telemetry.py `
  tests/unit/core/hand/test_adapter_contract_phase5.py `
  tests/unit/core/hand/test_evidence_pack_phase5.py `
  tests/unit/core/hand/test_contracts_state_sufficiency_phase54.py `
  tests/unit/core/hand/test_contracts_observation_fabric_phase55.py -q
```

#### Replay / Golden traces
```powershell
.venv\Scripts\python.exe -m pytest `
  tests/unit/eval_harness/test_replay_hashing.py `
  tests/unit/testing/test_golden_traces.py -q
```

#### Legacy consumers
```powershell
.venv\Scripts\python.exe -m pytest `
  tests/integration/test_learning.py::test_skill_extraction_from_similar_traces `
  tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity -q
```

#### Compile sanity
PowerShell file-list expansion + `py_compile` روی scope Phase55 (production + tests) اجرا شد و pass شد.

### 5.2 Results (evidence-backed)
- Targeted Phase55 suite: `36 passed`
  - log: `pytest_phase55_targeted.log`
- Core regression (Phase53/54 coexistence + executor hardening): `61 passed`
  - log: `pytest_phase55_core_regression.log`
- Idempotency / telemetry / adapter / evidence contracts: `11 passed`
  - log: `pytest_idempotency_kafka_contracts.log`
- Replay hashing + golden traces: `9 passed`
  - log: `pytest_replay_golden.log`
- Legacy consumers: `2 passed`
  - log: `pytest_legacy_consumers.log`
- Compile sanity: `PASS`
  - log: `py_compile_phase55.log`

### 5.3 Coverage mapping to prompt requirements
- Unit tests: config, models, normalization, serialization, stability, redaction ✅
- Integration tests: planner/executor + Phase54 handshake + contracts ✅
- Cross-environment synthetic scenarios:
  - web unstable/stabilized ✅
  - filesystem/document/spreadsheet style signals ✅
  - CLI/tool settle ✅
  - desktop synthetic unstable/stable ✅
- Determinism/replay/idempotency:
  - deterministic summary behavior tests ✅
  - replay/golden ✅
  - idempotency/telemetry contracts ✅
- Adversarial/stress:
  - huge payload truncation ✅
  - malformed numeric values NaN/inf ✅
  - duplicate/partial/malformed parse-back handling ✅
  - unstable bounded repeated capture ✅
  - redaction/token patterns ✅

---

## 6. Self-Review & Adversarial Analysis

### 6.1 Limitations / partial runtime coverage
- Phase55 cross-environment producer exists, but برخی environmentها (مثل desktop/IDE live hooks) در این فاز عمدتاً از payload abstraction و synthetic tests پوشش گرفته‌اند.
- فایل محدودیت runtime:
  - `phase55_runtime_coverage_limits.md`

### 6.2 False positive / false negative risk in stability classification
- Stability بر اساس selected keys و normalized values محاسبه می‌شود.
- اگر upstream payload کلیدهای مهم را اصلاً تولید نکند، `consistency_score` ممکن است تصویر ناقصی از stability بدهد.
- Phase55 عمداً sufficiency verdict نمی‌دهد تا این ریسک‌ها در Phase54 evaluator کنترل شوند.

### 6.3 Payload/Privacy tradeoff
- Phase55 raw blobs کامل (HTML/file contents) را در compact payload propagate نمی‌کند.
- این design عمداً forensic richness را محدود می‌کند ولی payload safety و replay compatibility را حفظ می‌کند.
- `verbose_diagnostics` در mode=`verbose` نیز تحت redaction/cap قرار می‌گیرد.

### 6.4 Boundedness nuance (observed in evidence)
- `performance_sanity_report_phase55.json` نشان می‌دهد compact summary truncation marker فعال می‌شود، اما مقدار `serialized_bytes` گزارش‌شده می‌تواند از `max_bytes` بزرگ‌تر باشد (مثلاً `1275 > 1024`) چون metadata نهایی (`summary_compaction`, `summary_fingerprint`) بعد از compaction اندازه را تغییر می‌دهد.
- بنابراین ادعا این فاز:
  - **bounded/truncated behavior + explicit markers** ✅
  - **hard-cap strict guarantee on final compact bytes in all cases** ❌ (در این implementation صریحاً اثبات نشده)

### 6.5 Adversarial self-review نتیجه
- هیچ تغییری در Kafka envelope/topic contracts نشده ✅
- fields جدید همگی additive و optional هستند ✅
- parse-back legacy/future-additive evidence موجود است ✅
- planner/executor behavior در mode پیش‌فرض (`disabled`) backward-safe باقی می‌ماند ✅

---

## 7. Final Validation & Exit Criteria

### 7.1 Acceptance Criteria checklist (Phase55)
- A) Cross-environment Observation Fabric exists ✅
- B) Versioned ObservationBundle + channel abstractions implemented ✅
- C) Deterministic normalization + serialization implemented and tested ✅
- D) Bounded repeated-capture stability analysis implemented and tested ✅
- E) Compact + verbose outputs with truncation markers ✅
- F) Redaction/sanitization hooks implemented and tested ✅
- G) Additive planner/executor integration + Phase54 handshake ✅
- H) Legacy compatibility preserved (parse-back + optional fields) ✅
- I) Comprehensive tests executed (unit/integration/adversarial/replay) ✅
- J) Persian report written at requested path ✅
- K) AGENTS ledger checkpoint updated ✅
- L) Evidence artifacts generated ✅
- M) Limitations documented / no fabricated claims ✅

### 7.2 Evidence & Artifacts (minimum bundle delivered)
Artifact directory:
- `docs/Persian/phases/reports/artifacts/phase-55-observation-fabric-cross-environment-runtime-signal-producer-enrichment/`

کلیدی‌ها:
- `artifact_file_index.txt`
- `touched_files.txt`
- `diff_stat.txt`
- `scoped_git_patch.patch`
- `dirty_worktree_scope_note.txt`
- `phase55_line_refs_core_observation_modules.txt`
- `phase55_line_refs_planner_executor_integration.txt`
- `phase55_line_refs_phase54_handshake_points.txt`
- `phase55_line_refs_contract_model_changes.txt`
- `phase55_line_refs_tests.txt`
- `phase55_config_examples.json`
- `sample_observation_bundles_phase55.json`
- `sample_observation_bundle_summaries_phase55.json`
- `stability_replay_outputs_phase55.json`
- `performance_sanity_report_phase55.json`
- `serialization_determinism_evidence_phase55.json`
- `parseback_compatibility_evidence_phase55.json`
- `phase55_phase54_handshake_samples.json`
- `phase55_runtime_coverage_limits.md`
- test logs (`pytest_*`, `py_compile_phase55.log`)

### 7.3 Compatibility / rollout status
- Default rollout: `disabled` (safe-by-default)
- Active behavior is config-driven (`advisory` / `active_guarded`)
- Phase54 gracefully continues if Phase55 disabled
- Legacy payload consumers remain compatible

### 7.4 Next phase (brief)
Phase55 producer layer آماده است تا در فاز بعدی (consumer-side planning/recovery improvements) از compact summaries/stability fingerprints به‌صورت bounded و explainable استفاده شود، بدون وارد کردن site-specific logic.

