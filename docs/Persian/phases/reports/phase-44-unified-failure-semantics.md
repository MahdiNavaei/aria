# فاز ۴۴ — Unified Failure & Outcome Semantics

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase44 scope)`
- نوع تغییر: `Strict Additive / No Planner Policy Change`
- تاریخ اجرا: `2026-02-24`
- پیش‌نیاز: Phase 43 semantic signaling (انجام‌شده)
- مسیر گزارش: `docs/Persian/phases/reports/phase-44-unified-failure-semantics.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/`

## 1) Baseline Analysis (قبل از فاز ۴۴)

### وضعیت قبل از این فاز
- `ExecutionError.category` وجود داشت (execution-level)
- خطاهای planner عمدتاً با `string code`/`error text` حمل می‌شدند
- در Phase 43، `semantic_success` اضافه شد
- اما هنوز یک **taxonomy واحد و domain-agnostic** برای failure/outcome وجود نداشت

### مشکل عملی
در runtime خروجی‌ها از چند لایه می‌آمدند:
- execution error category (مثل `NETWORK`, `TRUST_BLOCKED`)
- semantic failure reason (مثل `structured_output_empty`)
- planner-style codes (مثل `planner_low_confidence`, `invalid_params`)

این‌ها unified نبودند و برای:
- execution history
- event payload
- learning events
یک برچسب واحد استاندارد وجود نداشت.

## 2) UnifiedFailureType (تعریف جدید)

### تعریف Enum جدید
در `src/aria/core/schemas/execution.py:39` اضافه شد:
- `NONE`
- `PLAN_ERROR`
- `STRUCTURAL_AMBIGUITY`
- `ENVIRONMENT_MISMATCH`
- `EXTERNAL_BLOCK`
- `SIDE_EFFECT_NOT_OBSERVED`
- `SEMANTIC_EMPTY_SUCCESS`

ویژگی‌ها:
- additive است
- جایگزین `ErrorCategory` نیست
- رفتار `ExecutionError` را تغییر نمی‌دهد

## 3) تغییرات قرارداد (ExecutionResult)

### فیلد جدید
در `src/aria/core/schemas/execution.py:155`
- `unified_failure_type: UnifiedFailureType = UnifiedFailureType.NONE`

قواعد:
- `success` (execution success) دست‌نخورده ماند
- `semantic_success` (Phase 43) دست‌نخورده ماند
- `unified_failure_type` فقط classification است

## 4) موتور Classification (ماژول جدید)

### فایل جدید
- `src/aria/core/brain/unified_failure_classifier.py`

### تابع اصلی
- `classify_unified_failure(...)` در `src/aria/core/brain/unified_failure_classifier.py:21`

### قواعد اعمال‌شده (deterministic)

#### A) اگر `execution_success == False`
Mapping بر اساس `ErrorCategory`:
- `NETWORK`, `TIMEOUT` -> `ENVIRONMENT_MISMATCH`
- `PERMISSION`, `TRUST_BLOCKED` -> `EXTERNAL_BLOCK`
- `VALIDATION` -> `PLAN_ERROR`
- سایر موارد -> `PLAN_ERROR`

#### B) اگر `execution_success == True` و `semantic_success == False`
- `semantic_reason == "structured_output_empty"` -> `SEMANTIC_EMPTY_SUCCESS`
- `semantic_reason in {"side_effect_not_observed", "generated_content_empty"}` -> `SIDE_EFFECT_NOT_OBSERVED`
- سایر semantic failureها -> `STRUCTURAL_AMBIGUITY`

#### C) Planner-style errors (via `planner_context`)
- `planner_low_confidence`, parse/contract failure family -> `PLAN_ERROR`

#### D) `anti_bot_detected`
- اگر در payload دیده شود -> `EXTERNAL_BLOCK`

نکته مهم:
- classifier state را mutate نمی‌کند
- از external service استفاده نمی‌کند
- deterministic است

## 5) Mapping Table (قدیم -> Unified)

| منبع قبلی | مثال | UnifiedFailureType |
|---|---|---|
| `ErrorCategory.NETWORK` | timeout/network failure | `ENVIRONMENT_MISMATCH` |
| `ErrorCategory.TIMEOUT` | tool timeout | `ENVIRONMENT_MISMATCH` |
| `ErrorCategory.PERMISSION` | policy/sandbox block | `EXTERNAL_BLOCK` |
| `ErrorCategory.TRUST_BLOCKED` | trust gate block | `EXTERNAL_BLOCK` |
| `ErrorCategory.VALIDATION` | invalid params / contract validation | `PLAN_ERROR` |
| `semantic_reason=structured_output_empty` | `offers=[]` | `SEMANTIC_EMPTY_SUCCESS` |
| `semantic_reason=side_effect_not_observed` | unchanged file write | `SIDE_EFFECT_NOT_OBSERVED` |
| `semantic_reason=generated_content_empty` | empty generated document content | `SIDE_EFFECT_NOT_OBSERVED` |
| planner context code | `planner_low_confidence` | `PLAN_ERROR` |
| payload flag | `anti_bot_detected=True` | `EXTERNAL_BLOCK` |

## 6) Code Changes (File-by-File)

### 6.1 `src/aria/core/schemas/execution.py`
- اضافه شدن `UnifiedFailureType` enum (`:39`)
- اضافه شدن `ExecutionResult.unified_failure_type` (`:155`)

### 6.2 `src/aria/core/brain/unified_failure_classifier.py` (new)
- classifier deterministic و domain-agnostic
- anti-bot precedence و planner-context support

### 6.3 `src/aria/core/brain/nodes/executor.py`
Integrationهای اصلی:
- بعد از semantic annotation روی Hand result:
  - `src/aria/core/brain/nodes/executor.py:777`
- classification و propagation در final main-path outcome:
  - `src/aria/core/brain/nodes/executor.py:1013`
- propagation به `BRAIN_STEP_COMPLETED` payload (main path):
  - success event: `src/aria/core/brain/nodes/executor.py:1042`
  - failure event: `src/aria/core/brain/nodes/executor.py:1093`
- safety block branch classification:
  - `src/aria/core/brain/nodes/executor.py:909`
- brain.* success/failure synthetic classification:
  - success annotate: `src/aria/core/brain/nodes/executor.py:1231`
  - failure annotate: `src/aria/core/brain/nodes/executor.py:1271`
  - `BRAIN_STEP_COMPLETED` (brain.* success) top-level unified field: `src/aria/core/brain/nodes/executor.py:1379`
- helperهای جدید:
  - `_annotate_unified_failure_type(...)`: `src/aria/core/brain/nodes/executor.py:2031`
  - `_classify_capability_result_unified_failure(...)`: `src/aria/core/brain/nodes/executor.py:2047`
  - `_append_learning_outcome_event(...)`: `src/aria/core/brain/nodes/executor.py:2153`

### 6.4 `src/aria/core/brain/state.py`
- افزودن field جدید به `ExecutionRecord` برای propagation در execution history:
  - `unified_failure_type` در `src/aria/core/brain/state.py:94`

### 6.5 `src/aria/core/hand/__init__.py`
- export additive برای `UnifiedFailureType` (سازگاری مصرف‌کننده‌های import-level)

### 6.6 تست‌ها
- فایل جدید:
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py`
- فایل به‌روزشده:
  - `tests/unit/core/brain/test_executor_hardening.py`

## 7) Classification Flow Diagram (Text Diagram)

```text
ExecutionResult (after Phase43 semantic annotation)
  -> classify_unified_failure(execution_result, planner_context, state)
     -> planner_context says planner error? => PLAN_ERROR
     -> anti_bot_detected in payload? => EXTERNAL_BLOCK
     -> success == False ? map ErrorCategory -> unified type
     -> success == True and semantic_success == False ? map semantic_reason
     -> else NONE
  -> set execution_result.unified_failure_type
  -> propagate additively into result payload
  -> ExecutorNode stores into:
       - execution_history[i].unified_failure_type
       - BRAIN_STEP_COMPLETED payload.unified_failure_type
       - learning events (action_correlation / capability_outcome)
```

## 8) State / Event / Learning Propagation (الزامی)

### 8.1 AgentState.execution_history
- `ExecutionRecord` field اضافه شد:
  - `src/aria/core/brain/state.py:94`
- در مسیرهای main hand execution و brain.* set می‌شود:
  - نمونه‌ها: `src/aria/core/brain/nodes/executor.py:1024`, `:1082`, `:1150`, `:1364`

### 8.2 `BRAIN_STEP_COMPLETED` payload
- top-level field additive:
  - `unified_failure_type`
- در main path success/failure و brain.* success emit می‌شود

### 8.3 Learning events (additive only)
- `action_correlation` (main path) اکنون `result.unified_failure_type` دارد:
  - `src/aria/core/brain/nodes/executor.py:820`
- event جدید deterministic برای capability outcome:
  - `type="capability_outcome"` via `_append_learning_outcome_event(...)`
  - `src/aria/core/brain/nodes/executor.py:2153`

## 9) Test Matrix (Evidence-backed)

### 9.1 Unified Failure Mapping Tests (MANDATORY)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_unified_failure_semantics_core.log`

تست‌های کلیدی:
- `NETWORK -> ENVIRONMENT_MISMATCH`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:49`
- `TRUST_BLOCKED -> EXTERNAL_BLOCK`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:55`
- `semantic_empty_success -> SEMANTIC_EMPTY_SUCCESS`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:61`
- `side_effect_not_observed -> SIDE_EFFECT_NOT_OBSERVED`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:68`
- `planner_low_confidence -> PLAN_ERROR`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:75`
- `anti_bot_detected -> EXTERNAL_BLOCK`
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:84`

نتیجه:
- `PASS`

### 9.2 Cross-Domain Coverage (MANDATORY)
همه در همان فایل classifier tests:
- web empty extraction
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:90`
- desktop unchanged file write
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:96`
- CLI empty structured expected
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:105`
- document empty content
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:112`
- vendor API validation error
  - `tests/unit/core/brain/test_unified_failure_classifier_phase44.py:118`

نتیجه:
- `PASS`

### 9.3 Executor Integration / Propagation Tests
در `tests/unit/core/brain/test_executor_hardening.py`:
- semantic signal + unified propagation (main path)
  - `:261`
- brain.* internal capability success propagation
  - `:310`
- event + learning propagation additive
  - `:345`

نتیجه:
- `PASS`

### 9.4 Deterministic Replay Validation (MANDATORY)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_replay_golden.log`

تست:
- `tests/unit/eval_harness/test_replay_hashing.py`

نتیجه:
- `PASS`

### 9.5 Golden Trace Regression (MANDATORY)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_replay_golden.log`

تست:
- `tests/unit/testing/test_golden_traces.py`

نتیجه:
- `PASS (8 tests)`

### 9.6 Kafka Contract Validation (MANDATORY)
لاگ‌ها:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_idempotency_kafka_contracts.log`
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_legacy_consumers.log`

تست‌ها:
- `tests/unit/core/hand/test_telemetry.py` => `PASS`
- `tests/integration/test_learning.py::test_skill_extraction_from_similar_traces` => `PASS`
- `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity` => `PASS`

### 9.7 Idempotency Validation (MANDATORY)
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/pytest_idempotency_kafka_contracts.log`

تست:
- `tests/unit/core/hand/idempotency/test_store_semantics.py` => `PASS`

## 10) Replay & Determinism Validation Summary

### چرا replay/determinism safe مانده؟
- envelope/topic contract تغییر نکرده
- classifier deterministic و pure function است
- planner/replan logic و retry policy تغییر نکرده
- semantic/unified fields فقط additive annotation هستند

شواهد:
- replay hashing tests: `PASS`
- golden traces: `PASS`
- event contract path diffs: فایل خالی
  - `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/git_diff_event_contract_paths.txt`

## 11) Kafka Contract Validation (Schema Safety)

### Envelope Schema
- دست‌نخورده:
  - `src/aria/models/events/envelope.py`
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/adapters/kafka/event_bus.py`

### Payload Changes
- additive only:
  - `result.unified_failure_type`
  - top-level `BRAIN_STEP_COMPLETED.unified_failure_type`

نمونه before/after:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/brain_step_completed_payload_before_after_sample.json`

## 12) Static Impact Analysis

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/static_impact_executionresult_callsites.txt`

جمع‌بندی:
- `ExecutionResult` call-siteها متعدد هستند
- تغییرات contract additive هستند (default fields)
- call-siteهای موجود نشکستند

## 13) نمونه شواهد Mapping / Classification

Artifact:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/unified_failure_mapping_samples.json`

شامل نمونه‌های واقعی:
- `network_error`
- `trust_blocked`
- `anti_bot`
- `planner_low_confidence_context`
- cross-domain semantic samples (web/desktop/cli/document/vendor)

## 14) Risk Assessment

### ریسک‌های کنترل‌شده
1. **افزایش حجم payload/state**
- `unified_failure_type` به payload/event/result/history اضافه شده
- additive است، اما اندازه payload را کمی افزایش می‌دهد

2. **Duplication of classification context**
- unified classification هم در `ExecutionResult` و هم در `result.payload` می‌آید
- این duplication intentional است برای سازگاری مصرف‌کننده‌ها (state/event/learning)

3. **Mixed runtime paths (Hand result -> Brain runtime guard)**
- برای جلوگیری از mismatch، در `ExecutorNode` final classification روی `CapabilityResult` هم sync می‌شود
- behavior تغییر نکرده؛ فقط annotation نهایی همگام شده است

## 15) What Was Intentionally NOT Changed

- planner replan logic
- retry policy / counters
- exploration logic
- capability behavior
- policy wall / trust gate logic
- sandbox logic
- network interception
- teacher integration

نکته Scope:
- فاز ۴۴ فقط unified classification اضافه می‌کند
- decision-making planner را هنوز تغییر نمی‌دهد

## 16) فایل‌های تغییرکرده (Phase44 scope)

### Modified
- `src/aria/core/schemas/execution.py`
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/hand/__init__.py`
- `tests/unit/core/brain/test_executor_hardening.py`

### New
- `src/aria/core/brain/unified_failure_classifier.py`
- `tests/unit/core/brain/test_unified_failure_classifier_phase44.py`

شواهد:
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/phase44_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/phase44_touched_files.txt`

## 17) Diff Summary (Evidence)

- Diff stat (tracked changes subset):
  - `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/git_diff_stat_phase44.txt`
- Patch (tracked changes subset):
  - `docs/Persian/phases/reports/artifacts/phase-44-unified-failure-semantics/git_diff_phase44.patch`

توضیح:
- فایل‌های جدید untracked در `git diff` ظاهر نمی‌شوند و در `phase44_git_status_subset.txt` ثبت شده‌اند.

## 18) نتیجه نهایی Phase44

فاز ۴۴ با موفقیت در scope تعریف‌شده اجرا شد:
- Unified failure/outcome classification layer اضافه شد
- `ExecutionResult`, `execution_history`, `BRAIN_STEP_COMPLETED`, و learning events به‌صورت additive classification را دریافت می‌کنند
- determinism / replay / Kafka envelope / idempotency محفوظ ماند
- planner behavior و policy/trust logic عمداً unchanged باقی ماند

