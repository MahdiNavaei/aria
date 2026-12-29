# فاز ۵۲ — کتابخانه استخراج Skill و API Synthesis (Phase 52 — Skill Extraction & API Synthesis Library)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase52 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Deterministic-by-Design`
- تاریخ اجرا: `2026-02-25`
- مسیر گزارش canonical: `docs/Persian/phases/reports/phase-52-skill-extraction-and-api-synthesis-library.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/`

## 1. Assumptions
- این فاز روی worktree موجود ادامه داده شد و بخشی از پیاده‌سازی Phase52 از قبل در worktree حاضر بود (untracked/modified local work).
- هیچ اقدام destructive روی git انجام نشد (reset/clean/discard/stash-pop-overwrite انجام نشد).
- هدف این فاز: تکمیل/اعتبارسنجی implementation واقعی Phase52 با حفظ رفتارهای قبلی (Phases 43–51.2) و بدون تغییر Kafka envelope/topic schema.
- همه مسیرها باید additive باقی بمانند و bypass برای policy wall / trust gate / HITL ایجاد نشود.

## 2. Architecture / Scope (Phase 52 adds vs prior phases)
### آنچه Phase52 اضافه می‌کند
- لایه schema+registry برای skill records نسخه‌دار:
  - `src/aria/core/brain/skill_library_phase52.py:37`
  - `src/aria/core/brain/skill_library_phase52.py:85`
- لایه config/rollout/thresholds برای Phase52:
  - `src/aria/core/brain/skill_library_config.py:30`
  - `src/aria/core/brain/skill_library_config.py:123`
- موتور extraction/admission/retrieval/reuse/composition/api-synthesis:
  - `src/aria/core/brain/skill_library_engine_phase52.py:340`
  - `src/aria/core/brain/skill_library_engine_phase52.py:430`
  - `src/aria/core/brain/skill_library_engine_phase52.py:588`
  - `src/aria/core/brain/skill_library_engine_phase52.py:679`
  - `src/aria/core/brain/skill_library_engine_phase52.py:751`
  - `src/aria/core/brain/skill_library_engine_phase52.py:868`
- integration additive در planner/executor:
  - `src/aria/core/brain/nodes/planner.py:923`
  - `src/aria/core/brain/nodes/executor.py:2881`

### تفکیک صریح (مهم)
- **Already existed and verified (در worktree فعلی قبل از این turn):**
  - هسته‌ی schema/registry/config/engine Phase52
  - integration پایه در `PlannerNode` و `ExecutorNode`
  - دو فایل تست engine/schema اولیه (`test_skill_library_phase52.py`, `test_skill_library_engine_phase52.py`)
- **Implemented in this turn:**
  - اصلاح retrieval domain-compatibility (fallback از business-domain به capability-derived domain) در:
    - `src/aria/core/brain/skill_library_engine_phase52.py:612`
    - `src/aria/core/brain/skill_library_engine_phase52.py:624`
  - افزودن تست‌های integration planner/executor و contract defaults:
    - `tests/unit/core/brain/test_planner_skill_library_phase52.py:1`
    - `tests/unit/core/brain/test_executor_skill_library_phase52.py:1`
    - `tests/unit/core/hand/test_contracts_skill_library_phase52.py:1`
  - اجرای کامل suites و تولید artifact/report/checkpoint

## 3. Contracts & schema impact (explicit additive / no-break)
### ExecutionResult / ExecutionRecord additive fields
فیلدهای Phase52 به‌صورت optional/additive اضافه شده‌اند:
- `ExecutionResult`:
  - `src/aria/core/schemas/execution.py:402`
  - `src/aria/core/schemas/execution.py:403`
  - `src/aria/core/schemas/execution.py:404`
  - `src/aria/core/schemas/execution.py:405`
  - `src/aria/core/schemas/execution.py:406`
  - `src/aria/core/schemas/execution.py:407`
- `ExecutionRecord`:
  - `src/aria/core/brain/state.py:112`
  - `src/aria/core/brain/state.py:113`
  - `src/aria/core/brain/state.py:114`
  - `src/aria/core/brain/state.py:115`
  - `src/aria/core/brain/state.py:116`
  - `src/aria/core/brain/state.py:117`

### عدم شکست قراردادها
- Kafka envelope/topic mapping دست‌نخورده مانده است (diff خالی):
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/git_diff_event_contract_paths.txt`
- parse-back/payload propagation Phase52 در executor sanitize می‌شود (برای future additive/malformed payload):
  - `src/aria/core/brain/nodes/executor.py:3873`
  - `src/aria/core/brain/nodes/executor.py:4025`

## 4. Implementation details with exact file refs
### 4.1 Skill schema + registry
- مدل `SkillRecord` با version/provenance/evidence/quality/deprecation:
  - `src/aria/core/brain/skill_library_phase52.py:37`
- registry ops (normalize/list/lookup/upsert/deprecate):
  - `src/aria/core/brain/skill_library_phase52.py:103`
  - `src/aria/core/brain/skill_library_phase52.py:162`
  - `src/aria/core/brain/skill_library_phase52.py:202`
  - `src/aria/core/brain/skill_library_phase52.py:223`

### 4.2 Extraction pipeline
- normalize execution history + append current observation:
  - `src/aria/core/brain/skill_library_engine_phase52.py:247`
  - `src/aria/core/brain/skill_library_engine_phase52.py:278`
- candidate extraction + negative skill signals:
  - `src/aria/core/brain/skill_library_engine_phase52.py:340`
  - `src/aria/core/brain/skill_library_engine_phase52.py:369`

### 4.3 Admission / scoring
- admission scoring and decisions (`accept_active|accept_shadow|reject`):
  - `src/aria/core/brain/skill_library_engine_phase52.py:430`
  - `src/aria/core/brain/skill_library_engine_phase52.py:471`
  - `src/aria/core/brain/skill_library_engine_phase52.py:473`
  - `src/aria/core/brain/skill_library_engine_phase52.py:477`
- thresholds config:
  - `src/aria/core/brain/skill_library_config.py:16`
  - `src/aria/core/brain/skill_library_config.py:17`

### 4.4 Planner retrieval / executor annotation integration
- planner advisory skill context builder:
  - `src/aria/core/brain/nodes/planner.py:923`
  - `src/aria/core/brain/nodes/planner.py:969`
- executor Phase52 annotation hooks (hand path + brain.* paths):
  - `src/aria/core/brain/nodes/executor.py:956`
  - `src/aria/core/brain/nodes/executor.py:1493`
  - `src/aria/core/brain/nodes/executor.py:1601`
  - `src/aria/core/brain/nodes/executor.py:2881`

### 4.5 این turn: bug fix واقعی
- retrieval domain filter قبلاً فقط `state["domain"]` (مثل `job_apply`) را می‌سنجید و skill domain=`web` را حذف می‌کرد.
- fallback به capability-derived domain اضافه شد:
  - `src/aria/core/brain/skill_library_engine_phase52.py:612`
  - `src/aria/core/brain/skill_library_engine_phase52.py:624`
- این fix باعث شد planner retrieval test با business-domain state و web skill عبور کند.

## 5. Skill schema/registry design
### فیلدهای کلیدی SkillRecord (حداقل‌های Phase52)
پیاده‌سازی شامل این گروه‌هاست:
- identity/version/type/domain/intent
- preconditions/postconditions
- input_schema/output_schema
- action_pattern/capability_sequence
- invariants/idempotency
- policy_trust_compatibility
- evidence_refs/provenance
- quality_metrics/drift_sensitivity
- admission_status/deprecation_status(+reason)

ارجاعات اصلی:
- `src/aria/core/brain/skill_library_phase52.py:37`
- line-ref تجمیعی: `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/phase52_line_refs_skill_schema_registry.txt`

### Registry capabilities
- deterministic list/filter/lookup
- normalize_store parse-back compatibility برای ورودی‌های ناقص/legacy/future fields
- deprecate/blocked status updates

شواهد تست:
- `tests/unit/core/brain/test_skill_library_phase52.py:36`
- `tests/unit/core/brain/test_skill_library_phase52.py:47`
- `tests/unit/core/brain/test_skill_library_phase52.py:66`
- `tests/unit/core/brain/test_skill_library_phase52.py:86`

نمونه artifactها:
- `sample_skill_record_active.json`
- `sample_skill_record_shadow.json`
- `sample_skill_record_deprecated.json`

## 6. Extraction + abstraction rules
### رفتار فعلی
- Extraction از `execution_history` + current execution feedback انجام می‌شود.
- run-specific values در `parameter_schema` abstract می‌شوند (مثلاً URL -> placeholder type=url).
- failureهای policy/trust/anti-bot می‌توانند به `negative_skill_signals` بروند (metadata only) و active skill نشوند.

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:247`
- `src/aria/core/brain/skill_library_engine_phase52.py:278`
- `src/aria/core/brain/skill_library_engine_phase52.py:340`
- `src/aria/core/brain/skill_library_engine_phase52.py:1006`

شواهد تست:
- repeated successful pattern => candidate extraction:
  - `tests/unit/core/brain/test_skill_library_engine_phase52.py:49`
- policy-violating failed runs => negative signals / no active admission:
  - `tests/unit/core/brain/test_skill_library_engine_phase52.py:82`

## 7. Admission scoring and policy/trust alignment
### Admission decisions
- active / shadow / reject با thresholds قابل‌تنظیم و deterministic
- active admission نیازمند quality + success_count + risk constraints است
- policy/trust compatibility metadata داخل skill ذخیره می‌شود و برای retrieval/reuse استفاده می‌شود

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:430`
- `src/aria/core/brain/skill_library_engine_phase52.py:465`
- `src/aria/core/brain/skill_library_engine_phase52.py:524`
- `src/aria/core/brain/skill_library_config.py:16`
- `src/aria/core/brain/skill_library_config.py:18`

شواهد تست:
- `tests/unit/core/brain/test_skill_library_engine_phase52.py:124`

## 8. Retrieval/reuse/composition behavior and fallbacks
### Retrieval & ranking
- matching بر اساس: intent similarity + capability compatibility + schema compatibility + quality/freshness/confidence + policy/trust compatibility
- active default safe rolloutها از `load_skill_library_phase52_config(...)` می‌آیند

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:588`
- `src/aria/core/brain/skill_library_engine_phase52.py:938`
- `src/aria/core/brain/nodes/planner.py:923`

### Reuse binding (guarded)
- precondition/input-schema verification
- postcondition summary-level verification
- fallback deterministic به legacy planning (`fallback_to_legacy_planning=True`)
- هیچ bypass برای planner/executor/policy/trust ایجاد نمی‌شود

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:679`
- `src/aria/core/brain/nodes/executor.py:2881`

### Composition v1 (conservative)
- schema compatibility + domain transition + idempotency + composition length cap
- invalid composition => summary fail + no runtime breakage

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:751`

شواهد تست:
- retrieval/disabled mode + ranking: `tests/unit/core/brain/test_skill_library_engine_phase52.py:151`
- planner integration advisory injection: `tests/unit/core/brain/test_planner_skill_library_phase52.py:37`
- executor integration attachment: `tests/unit/core/brain/test_executor_skill_library_phase52.py:30`
- binding fallback/precondition failure: `tests/unit/core/brain/test_skill_library_engine_phase52.py:195`
- composition validator: `tests/unit/core/brain/test_skill_library_engine_phase52.py:253`

## 9. API synthesis rules + guardrails + diagnostics
### Guarded API synthesis (not free-form invention)
- only from validated observed capability sequences (`_known_capabilities()`)
- blocks on unknown contracts / insufficient evidence / unstable response schema
- emits explicit diagnostics:
  - `synthesis_applied`
  - `synthesis_block_reason`
  - `contract_verification_status`

ارجاعات:
- `src/aria/core/brain/skill_library_engine_phase52.py:868`
- `src/aria/core/brain/skill_library_engine_phase52.py:892`
- `src/aria/core/brain/skill_library_engine_phase52.py:898`
- `src/aria/core/brain/skill_library_engine_phase52.py:903`
- `src/aria/core/brain/skill_library_engine_phase52.py:907`

شواهد تست:
- `tests/unit/core/brain/test_skill_library_engine_phase52.py:288`

نمونه artifacts:
- `sample_api_synthesis_blocked_unknown_contract.json`
- `sample_api_synthesis_success_verified_contract.json`

## 10. Observability/summary compaction behavior
### Summaries (compact + verbose)
Phase52 شش summary additive تولید می‌کند:
- `skill_extraction_summary`
- `skill_admission_summary`
- `skill_retrieval_summary`
- `skill_reuse_summary`
- `skill_composition_summary`
- `api_synthesis_summary`

compact/verbose behavior:
- verbose در `memory_context` نگه داشته می‌شود (debugability)
- compact sanitize+truncate شده و داخل `ExecutionResult`/payload می‌رود

ارجاعات:
- engine compaction: `src/aria/core/brain/skill_library_engine_phase52.py:188`
- executor sanitize/attach: `src/aria/core/brain/nodes/executor.py:2846`
- executor compact attach: `src/aria/core/brain/nodes/executor.py:2925`
- payload merge/parse-back sanitization: `src/aria/core/brain/nodes/executor.py:3873`, `src/aria/core/brain/nodes/executor.py:4025`

نمونه artifacts:
- `sample_skill_extraction_summary_compact.json`
- `sample_skill_extraction_summary_verbose.json`
- `sample_skill_retrieval_summary_compact.json`
- `sample_skill_retrieval_summary_verbose.json`

## 11. Test matrix with exact results
### Implemented in this turn (tests)
- جدید:
  - `tests/unit/core/brain/test_planner_skill_library_phase52.py`
  - `tests/unit/core/brain/test_executor_skill_library_phase52.py`
  - `tests/unit/core/hand/test_contracts_skill_library_phase52.py`
- extension/fix در implementation:
  - retrieval domain compatibility patch (`skill_library_engine_phase52.py`)

### Already existed and verified (tests)
- `tests/unit/core/brain/test_skill_library_phase52.py`
- `tests/unit/core/brain/test_skill_library_engine_phase52.py`

### Executed suites (evidence-backed)
- Phase52 targeted: `20 passed`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/pytest_phase52_targeted.log`
- Core regression (Phases 43–52 coexistence): `169 passed`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/pytest_phase52_core_regression.log`
- Idempotency / telemetry / adapter / evidence contracts: `15 passed`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/pytest_idempotency_kafka_contracts.log`
- Replay hashing + golden traces: `9 passed`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/pytest_replay_golden.log`
- Legacy consumers (learning/websocket): `2 passed`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/pytest_legacy_consumers.log`
- Compile sanity: `PASS`
  - `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/py_compile_phase52.log`

## 12. Replay/Kafka/legacy compatibility status
- Replay/golden suites پاس شدند؛ Phase52 payload additions determinism/replay را نشکستند.
- Kafka envelope/topic schema تغییری نکرد:
  - `git_diff_event_contract_paths.txt` (empty)
- Legacy consumers (learning/websocket) پاس شدند.

شواهد:
- `pytest_replay_golden.log`
- `pytest_legacy_consumers.log`
- `git_diff_event_contract_paths.txt`

## 13. Performance/payload budget findings
### Payload compaction budget (evidence)
از artifact:
- `raw_serialized_bytes = 29437`
- `compact_serialized_bytes = 1154`
- `budget_max_bytes = 1200`
- `deterministic_repeat_equal = true`

مرجع:
- `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/payload_size_budget_report_phase52.json`

### Performance sanity (local, no network)
- iterations: `25`
- total_ms: `493.671`
- mean_ms_per_iteration: `19.746836`
- deterministic summary fingerprint across runs: `true`

مرجع:
- `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/performance_sanity_report_phase52.json`

## 14. Self-review & adversarial analysis
### یافته‌های مهم
1. **Real bug found and fixed in this turn**
- retrieval ranking می‌توانست skillهای `web` را در state business-domain مثل `job_apply` حذف کند.
- fix additive با fallback capability-derived domain اعمال شد (`skill_library_engine_phase52.py:612`, `:624`).

2. **git diff artifacts vs touched files mismatch (expected, not a bug)**
- `git_diff_stat_phase52.txt` فقط ۴ فایل tracked را نشان می‌دهد.
- فایل‌های جدید Phase52 (config/engine/registry/tests) untracked هستند و در `git diff` ظاهر نمی‌شوند.
- این تفاوت با `phase52_git_status_subset.txt` و `phase52_touched_files.txt` reconcile شده است.

3. **Safety alignment preserved**
- reuse path صرفاً guidance/template + binding summary است؛ bypass برای policy/trust/runtime guards اضافه نشده.
- API synthesis guardrails روی known capability contracts و evidence thresholds enforce می‌شود.

4. **Payload safety preserved**
- compact summaries deterministic هستند و hard budget رعایت شد (artifact-level evidence موجود است).

## 15. Final validation & exit criteria
- Phase52 implementation (present in worktree) **verified and completed** شد.
- Implemented in this turn:
  - retrieval domain-compatibility fix
  - planner/executor/contract integration tests
  - full validation suites + artifacts + canonical report
- Already existed and verified:
  - core Phase52 schema/registry/config/engine + planner/executor integration base

### Deliverables (canonical)
- Report: `docs/Persian/phases/reports/phase-52-skill-extraction-and-api-synthesis-library.md`
- Artifacts: `docs/Persian/phases/reports/artifacts/phase-52-skill-extraction-and-api-synthesis-library/`

### Mandatory artifact checklist (generated)
- `artifact_file_index.txt`
- `git_diff_stat_phase52.txt`
- `git_diff_phase52.patch`
- `git_status_short.txt`
- `git_head.txt`
- `phase52_touched_files.txt`
- `phase52_line_refs_core.txt`
- `phase52_line_refs_tests.txt`
- `phase52_line_refs_skill_schema_registry.txt`
- `phase52_line_refs_skill_extraction.txt`
- `phase52_line_refs_admission_scoring.txt`
- `phase52_line_refs_retrieval_reuse.txt`
- `phase52_line_refs_api_synthesis.txt`
- `phase52_integration_injection_points.txt`
- sample JSONs + payload/perf reports + pytest logs + compile log + `git_diff_event_contract_paths.txt`
