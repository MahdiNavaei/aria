# فاز ۴۳ — هم‌ترازی معنایی موفقیت Capability (Capability Success Semantics Alignment)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase43 scope)`
- نوع تغییر: `Additive / Backward-Compatible`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-43-capability-success-alignment.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/`

## 1) تحلیل Baseline (رفتار قبل از هم‌ترازی)

### خلاصه مشکل
در مسیر فعلی runtime، یک capability می‌تواند `success=True` برگرداند ولی خروجی از نظر معنایی بی‌اثر باشد (مثلاً `offers=[]`). در نتیجه:
- `execution_success` در سطح Hand/Executor موفق محسوب می‌شود
- Planner/Executor step را کامل می‌کند
- Fail واقعی دیرتر در harness/QA کشف می‌شود

نمونه‌ی ریشه‌ای (قبلاً در audit فاز ۷ هم دیده شده):
- `brain.extract_and_persist_offers` می‌تواند با `offers=[]` موفق برگردد
- سپس validator/harness بیرونی تشخیص می‌دهد که row واقعی تولید نشده است

### علت misalignment
- قرارداد `ExecutionResult` فقط موفقیت اجرایی (`success`) را مدل می‌کرد، نه کیفیت/کفایت نتیجه
- هیچ لایه‌ی annotation معنایی عمومی (domain-agnostic) روی خروجی capability وجود نداشت

## 2) تغییرات کد (File-by-File)

### 2.1 `src/aria/core/schemas/execution.py`
تغییرات:
- افزودن ErrorCategoryهای جدید (صرفاً additive):
  - `SEMANTIC_EMPTY_SUCCESS` در `src/aria/core/schemas/execution.py:33`
  - `SIDE_EFFECT_NOT_OBSERVED` در `src/aria/core/schemas/execution.py:34`
- افزودن فیلدهای semantic به `ExecutionResult`:
  - `semantic_success` در `src/aria/core/schemas/execution.py:139`
  - `semantic_score` در `src/aria/core/schemas/execution.py:140`
  - `semantic_reason` در `src/aria/core/schemas/execution.py:141`
  - `structured_outcome_summary` در `src/aria/core/schemas/execution.py:142`

ویژگی‌های سازگاری:
- همه فیلدها default دارند
- مسیرهای قدیمی که این فیلدها را set نمی‌کنند، همچنان معتبر هستند

### 2.2 `src/aria/core/brain/semantic_outcome.py` (فایل جدید)
ماژول جدید برای annotation معنایی (بدون side-effect):
- hook اصلی:
  - `evaluate_semantic_outcome(...)` در `src/aria/core/brain/semantic_outcome.py:35`
- قواعد generic:
  - structured-empty detection در `src/aria/core/brain/semantic_outcome.py:127`
  - unchanged file side-effect در `src/aria/core/brain/semantic_outcome.py:165`
  - CLI empty output when structured expected در `src/aria/core/brain/semantic_outcome.py:184`

قواعد مهم Phase43:
- اگر output ساختاری موجود ولی خالی باشد (`offers=[]`, `rows=[]`, ...) و execution موفق باشد:
  - `semantic_success=False`
  - `semantic_score=0.0`
  - `semantic_reason="structured_output_empty"`
- `execution_success` تغییر نمی‌کند

### 2.3 `src/aria/core/brain/nodes/executor.py`
نقاط integration (بدون تغییر replan policy):
- بعد از `HandExecutor.execute(call)` و قبل از تبدیل به `CapabilityResult`:
  - فراخوانی semantic hook در `src/aria/core/brain/nodes/executor.py:765`
  - annotation call در `src/aria/core/brain/nodes/executor.py:766`
- تزریق semantic fields به payload نتیجه برای propagation به state/event:
  - `src/aria/core/brain/nodes/executor.py:789`
- مسیر `brain.*` success path:
  - ساخت `ExecutionResult` synthetic برای annotation در `src/aria/core/brain/nodes/executor.py:1179`
  - اعمال hook در `src/aria/core/brain/nodes/executor.py:1186`
  - merge به `result_data` در `src/aria/core/brain/nodes/executor.py:1193`
- مسیر synthetic validation failure:
  - اعمال semantic annotation روی `synthetic_result` در `src/aria/core/brain/nodes/executor.py:1823`
- helperهای داخلی جدید:
  - `_semantic_eval_state(...)` در `src/aria/core/brain/nodes/executor.py:1897`
  - `_annotate_execution_result_semantics(...)` در `src/aria/core/brain/nodes/executor.py:1911`
  - `_merge_semantic_fields_into_payload(...)` در `src/aria/core/brain/nodes/executor.py:1939`

### 2.4 تست‌های جدید/به‌روزشده
- فایل جدید:
  - `tests/unit/core/brain/test_semantic_outcome_phase43.py`
  - `tests/unit/core/hand/test_contracts_semantic_phase43.py`
- فایل به‌روزشده:
  - `tests/unit/core/brain/test_executor_hardening.py`

## 3) توجیه معماری (Determinism / Backward Compatibility)

### 3.1 چرا deterministic باقی می‌ماند؟
- hook جدید فقط روی `ExecutionResult` annotation می‌نویسد
- هیچ side-effect جدید (click/navigation/write) اضافه نشده
- ترتیب event emission تغییر نکرده است
- فایل‌های event envelope / contract / topic mapping تغییری نکرده‌اند

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/git_diff_event_contract_paths.txt` (خالی)

### 3.2 چرا backward-compatible است؟
- `ExecutionResult` فیلدهای جدید default دارد
- serialization قدیمی می‌تواند همچنان parse شود (Pydantic defaults)
- `CapabilityResult` و contractهای adapter دست‌نخورده مانده‌اند
- semantic fields فقط به payload result به‌صورت additive تزریق می‌شوند

### 3.3 چه چیزی عمداً تغییر نکرد؟
- policy/replan planner
- منطق business-specific extraction
- envelope schema و event ordering
- idempotency key computation

## 4) Static Impact Analysis (ExecutionResult Call Sites)

### خروجی تحلیل
- شواهد کامل:
  - `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/static_impact_executionresult_callsites.txt`

### جمع‌بندی
- call-siteهای `ExecutionResult(...)` در Hand/Brain/tests متعدد هستند
- تغییر فیلدهای جدید additive است و constructorهای موجود نشکستند
- تست‌های contract/evidence/idempotency مرتبط با `ExecutionResult` پاس شدند

## 5) Test Matrix (الزامی)

### 5.1 Capability Regression (semantic alignment)
فرمان + لاگ:
- لاگ: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_semantic_executor_regressions.log`

نتیجه:
- `16 passed`

موارد پوشش:
- web extraction success with data
- web extraction success with empty structured result (`offers=[]`)
- document/word empty content semantic failure
- CLI empty stdout with structured expectation semantic failure
- unchanged file write semantic failure
- Executor propagation (semantic failure signal without converting step to hard failure)
- Brain internal capability (`brain.extract_and_persist_offers`) semantic signal propagation
- backward compatibility of `build_execution_result_from_capability_result`

ارجاع تست‌ها:
- `tests/unit/core/brain/test_semantic_outcome_phase43.py:30`
- `tests/unit/core/brain/test_semantic_outcome_phase43.py:44`
- `tests/unit/core/brain/test_semantic_outcome_phase43.py:70`
- `tests/unit/core/brain/test_semantic_outcome_phase43.py:81`
- `tests/unit/core/brain/test_semantic_outcome_phase43.py:92`
- `tests/unit/core/brain/test_executor_hardening.py:261`
- `tests/unit/core/brain/test_executor_hardening.py:309`
- `tests/unit/core/hand/test_contracts_semantic_phase43.py:8`

### 5.2 Idempotency Validation
فرمان + لاگ:
- لاگ: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_hand_idempotency_kafka_contracts.log`

نتیجه مرتبط:
- `tests/unit/core/hand/idempotency/test_store_semantics.py` => `PASS`

نتیجه:
- رفتار idempotency store و cache semantics بدون drift باقی مانده است

### 5.3 Kafka / Event Contract Safety Validation
فرمان + لاگ‌ها:
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_hand_idempotency_kafka_contracts.log`
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_kafka_legacy_consumers.log`

نتیجه:
- `tests/unit/core/hand/test_telemetry.py` => `PASS`
- `tests/integration/test_learning.py::test_skill_extraction_from_similar_traces` => `PASS`
- `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity` => `PASS`

برداشت فنی:
- consumerهای legacy با payloadهای existing همچنان کار می‌کنند
- identity/event-key mapping در websocket unchanged باقی مانده

### 5.4 Deterministic Replay Validation
فرمان + لاگ:
- لاگ: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_replay_golden_trace.log`

نتیجه:
- `tests/unit/eval_harness/test_replay_hashing.py` => `PASS`

برداشت فنی:
- replay hash determinism همچنان برقرار است

### 5.5 Golden Trace Diff Validation
فرمان + لاگ:
- لاگ: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_replay_golden_trace.log`

نتیجه:
- `tests/unit/testing/test_golden_traces.py` => `PASS (8 tests)`

برداشت فنی:
- لایه golden trace regression guard سالم مانده و drift ناخواسته نشان نداد

### 5.6 Adapter / Evidence Contract Validation (ExecutionResult schema safety)
فرمان + لاگ:
- لاگ: `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_hand_idempotency_kafka_contracts.log`

نتیجه:
- `tests/unit/core/hand/test_adapter_contract_phase5.py` => `PASS`
- `tests/unit/core/hand/test_evidence_pack_phase5.py` => `PASS`

## 6) Event Stream Comparison (Before vs After)

### 6.1 Envelope / Topic Contract
- هیچ تغییری در فایل‌های envelope/topic mapping اعمال نشده:
  - `src/aria/models/events/envelope.py`
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/adapters/kafka/event_bus.py`
- شاهد diff:
  - `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/git_diff_event_contract_paths.txt` (خالی)

### 6.2 Payload Sample (additive semantic fields)
نمونه مقایسه payload (legacy fixture vs after annotation sample):
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/brain_step_completed_payload_before_after_sample.json`

خلاصه:
- `before`: payload حداقلی بدون semantic fields
- `after`: همان ساختار + `semantic_success`, `semantic_score`, `semantic_reason`, `structured_outcome_summary` داخل `result`
- هیچ field قبلی حذف/rename نشده است

## 7) Failure Injection Tests (الزامی)

همه در `tests/unit/core/brain/test_semantic_outcome_phase43.py` پیاده‌سازی و پاس شدند:
- `empty structured result` (web/brain extraction) => semantic fail
- `unchanged file write` => semantic fail
- `CLI empty stdout + structured expectation` => semantic fail
- `document empty content` => semantic fail

لاگ تجمیعی:
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_semantic_executor_regressions.log`

## 8) نمونه‌های واقعی Annotation (Artifact-level Evidence)

نمونه‌های واقعی `ExecutionResult.model_dump` بعد از semantic hook:
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/semantic_annotation_samples.json`

شامل:
- `web_empty_offers`
- `web_nonempty_offers`
- `document_empty_content`
- `cli_empty_structured_expected`

## 9) Risk Assessment

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- `structured_outcome_summary` به payload `result` اضافه می‌شود
- additive است اما اندازه event/state را کمی افزایش می‌دهد

2. **Legacy dummy execution results in tests**
- برخی تست‌ها از dummy object به‌جای `ExecutionResult` واقعی استفاده می‌کنند
- integration با `isinstance(execution_result, ExecutionResult)` guard محافظت شد

3. **No planner behavior change (intentional)**
- semantic failure فعلاً step را fail نمی‌کند
- این فاز فقط signaling alignment است

### مواردی که عمداً تغییر نشد (Important)
- planner replan policy
- exploration logic
- runtime side-effect behavior
- Kafka envelope schema / event ordering
- business-rule-specific thresholds (مثلاً row threshold در harness)

## 10) Known Non-Phase43 Baseline Drift (شفاف‌سازی)

این مورد به scope فاز ۴۳ مربوط نیست ولی برای جلوگیری از mismatch گزارش/واقعیت ثبت می‌شود:
- `tests/unit/core/test_hand_executor.py` در worktree فعلی به علت drift تنظیمات trust/sandbox (policy/trust gate) fail می‌شود
- لاگ:
  - `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/pytest_known_baseline_drift_hand_executor.log`

نکته:
- این failureها قبل از scope مستقیم Phase43 در runtime config/policy دیده می‌شوند و ناشی از semantic alignment patch نیستند

## 11) Verification Checklist (الزامی)

- [x] `ExecutionResult` contract additive extended
- [x] semantic hook اضافه شد (`evaluate_semantic_outcome`)
- [x] web empty structured success -> semantic failure
- [x] execution success preserved for semantic failures
- [x] planner/executor policy تغییر نکرد
- [x] idempotency behavior untouched (targeted tests pass)
- [x] adapter/evidence contract untouched (tests pass)
- [x] Kafka envelope/topic contract untouched (diff empty)
- [x] legacy consumer compatibility targeted tests pass
- [x] replay hashing determinism tests pass
- [x] golden trace regression tests pass
- [x] static impact analysis artifact generated

## 12) فایل‌های تغییرکرده (Phase43 scope) + دلیل

### Modified
- `src/aria/core/schemas/execution.py`
  - افزودن semantic fields + enum values (additive)
- `src/aria/core/brain/nodes/executor.py`
  - hook integration + propagation بدون تغییر policy/replan
- `tests/unit/core/brain/test_executor_hardening.py`
  - regression tests برای semantic signal propagation

### New
- `src/aria/core/brain/semantic_outcome.py`
  - semantic annotation layer (capability-aware, domain-agnostic)
- `tests/unit/core/brain/test_semantic_outcome_phase43.py`
  - failure injection + generic semantic rules tests
- `tests/unit/core/hand/test_contracts_semantic_phase43.py`
  - backward compatibility check for `build_execution_result_from_capability_result`

شاهد status subset:
- `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/phase43_git_status_subset.txt`

## 13) Diff Summary (Evidence)

- Diff stat (tracked files):
  - `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/git_diff_stat_phase43.txt`
- Patch (tracked files):
  - `docs/Persian/phases/reports/artifacts/phase-43-capability-success-alignment/git_diff_phase43.patch`

توضیح:
- فایل‌های جدید (untracked) در `git diff` ظاهر نمی‌شوند؛ برای همین در بخش «فایل‌های تغییرکرده» و `phase43_git_status_subset.txt` جداگانه ثبت شده‌اند.

## 14) نتیجه نهایی Phase43

فاز ۴۳ با موفقیت در scope تعریف‌شده اجرا شد:
- semantic signaling به `ExecutionResult` اضافه شد
- مسیرهای Hand و `brain.*` هر دو semantic signal را propagate می‌کنند
- planner behavior عمداً unchanged مانده و فقط signal جدید دریافت می‌کند
- replay / envelope / idempotency / legacy-consumer safety در تست‌های هدفمند حفظ شد

