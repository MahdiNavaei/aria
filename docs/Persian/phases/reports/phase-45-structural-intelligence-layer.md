# فاز ۴۵ — لایه هوش ساختاری (Structural Intelligence Layer)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase45 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Data-Only`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-45-structural-intelligence-layer.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/`

## 1) Baseline structural capabilities summary

### وضعیت قبل از Phase45
پیش از این فاز، ARIA چند توانمندی ساختاری پراکنده داشت اما **لایه‌ی ساختاری یکپارچه و domain-agnostic** نداشت:
- `Observation` در قرارداد Hand فقط چند فیلد محدود داشت (`current_url`, `blockers`, `visible_ui_refs`, ...)
- برخی heuristicهای drift/observation در adapterها (به‌خصوص web/browser) وجود داشتند، اما:
  - schema-inference عمومی نداشتند
  - خروجی‌شان به `ExecutionResult` به‌صورت مدل استاندارد attach نمی‌شد
  - برای desktop/cli/document/api به قرارداد مشترک تعمیم داده نشده بودند
- semantic/unified failure (فاز ۴۳/۴۴) روی نتیجه کار می‌کردند، اما نمای ساختاری مشترک نداشتند

### شکاف baseline
- نبود `RawObservation / StructureRepresentation / SchemaModel / DriftReport` در قرارداد runtime
- نبود API pure و deterministic برای:
  - observe
  - extract_structure
  - infer_schema
  - detect_drift
- نبود propagation ساختاری به:
  - `ExecutionResult`
  - `ExecutionHistory`
  - learning event records

## 2) Structural API definition (UML/Text)

### API جدید (data-only, deterministic)
پیاده‌سازی در:
- `src/aria/core/brain/structural_intelligence.py:17`
- `src/aria/core/brain/structural_intelligence.py:78`
- `src/aria/core/brain/structural_intelligence.py:120`
- `src/aria/core/brain/structural_intelligence.py:186`

#### Text UML
```text
raw_context (capability + parameters + result + observation + error + state-domain)
  -> observe(raw_context) -> RawObservation
       (normalize raw signals across web/desktop/cli/document/api)
  -> extract_structure(raw_observation) -> StructureRepresentation
       (hierarchy ids, collection candidates, affordances, linkage, affinity scores)
  -> infer_schema(structure_representation) -> SchemaModel
       (entity types, PK candidates, collection boundaries, domain hints, hypotheses)
  -> detect_drift(prev_structure, new_structure) -> DriftReport
       (topology/entity/affordance drift + significance)
```

### معماری و قیود رعایت‌شده
- Pure functions (بدون side-effect و بدون I/O)
- Deterministic serialization/fingerprints (SHA256 روی JSON canonical)
- بدون call به planner policy / trust / exploration
- بدون network dependency

## 3) Raw observation model breakdown

مدل جدید:
- `src/aria/core/schemas/execution.py:137` (`RawObservation`)

فیلدهای کلیدی:
- `domain`
- `capability`
- `source_kind`
- `result_keys`
- `observation_keys`
- `text_tokens`
- `scalar_signals`
- `collection_candidates`
- `linkage_points`
- `affordance_hints`
- `raw_fingerprint`

### رفتار فعلی `observe(...)`
- ورودی را از `result` + `observation` + `error` + `parameters` normalize می‌کند
- collection candidates را از payload nested listها استخراج می‌کند
- linkage points (URL/path) را generic استخراج می‌کند
- affordance hints را از capability/result/observation infer می‌کند
- fingerprint پایدار تولید می‌کند

نکته deterministic:
- sorting روی keys/listها اعمال می‌شود
- token extraction deterministic است
- fingerprint از JSON canonical ساخته می‌شود

## 4) StructureRepresentation model breakdown

مدل جدید:
- `src/aria/core/schemas/execution.py:153` (`StructureRepresentation`)

فیلدها:
- `hierarchy_identifiers`
- `collection_candidates`
- `affinity_scores`
- `linkage_points`
- `interaction_affordances`
- `representation_fingerprint`
- `summary`

### قواعد مهم پیاده‌سازی
- hierarchy از keys و collection paths ساخته می‌شود (نه semantic tokens)
- affinity scores برای domain-hints عمومی:
  - `list`
  - `table`
  - `form`
  - `document_section`
  - `cli_table`
  - `json_api`
- interaction affordances از hints normalize می‌شوند (`interaction`, `ui_surface`, `extraction`, ...)

نکته مهم فنی:
- برای جلوگیری از false-positive در drift، tokenهای متنی وارد `hierarchy_identifiers` نشدند؛ semantic text change به‌تنهایی structural drift محسوب نمی‌شود.

## 5) SchemaModel definition

مدل جدید:
- `src/aria/core/schemas/execution.py:166` (`SchemaModel`)

فیلدها:
- `inferred_entity_types`
- `primary_key_candidates`
- `collection_boundaries`
- `interaction_hypotheses`
- `confidence_scores`
- `domain_hints`
- `schema_fingerprint`

### رفتار فعلی `infer_schema(...)`
- entity typeها را از path + sample keys + domain infer می‌کند (`offer`, `row`, `seller`, `field`, `section`, ...)
- primary key candidates را از key-name patterns (`id`, `sku`, `code`, `url`, ...) استخراج می‌کند
- interaction hypotheses را از affordanceها می‌سازد (مثلاً `scroll_may_reveal_additional_collection_rows`)
- confidence scoreها deterministic و rule-based هستند

## 6) DriftReport definition

مدل جدید:
- `src/aria/core/schemas/execution.py:179` (`DriftReport`)

فیلدها:
- `changed`
- `drift_kind`
- `topology_changed`
- `schema_changed`
- `affordance_changed`
- `topology_change_score`
- `entity_change_score`
- `affordance_change_score`
- `significance_score`
- `added_identifiers`
- `removed_identifiers`
- `changed_collections`
- `changed_affordances`
- `summary`

### رفتار فعلی `detect_drift(...)`
- مقایسه set-based روی:
  - hierarchy identifiers
  - collection signatures
  - affordance signatures
- scoreهای drift نرمال‌شده (0..1)
- `drift_kind` rule-based:
  - `none`
  - `minor_layout_change`
  - `major_topology_change`
  - `schema_shift`
  - `affordance_change`

## 7) Integration points diagram (text)

### نقاط integration در `ExecutorNode`
ارجاع:
- `src/aria/core/brain/nodes/executor.py:775`
- `src/aria/core/brain/nodes/executor.py:790`
- `src/aria/core/brain/nodes/executor.py:798`
- `src/aria/core/brain/nodes/executor.py:801`
- helperها:
  - `src/aria/core/brain/nodes/executor.py:2073`
  - `src/aria/core/brain/nodes/executor.py:2107`
  - `src/aria/core/brain/nodes/executor.py:2122`
  - `src/aria/core/brain/nodes/executor.py:2147`
  - `src/aria/core/brain/nodes/executor.py:2312`

#### Text flow (Hand path)
```text
HandExecutor.execute(call)
  -> ExecutionResult
  -> structural.observe(...)                         [structured_observation]
  -> semantic_outcome.evaluate(...)                  [semantic_*]
  -> structural.extract_structure(...)               [structure_representation]
  -> unified_failure_classifier(...)                 [unified_failure_type]
  -> structural.infer_schema(...)                    [inferred_schema]
  -> structural.detect_drift(prev,last_result vs current) [drift_report]
  -> merge additive fields into payload.result
  -> continue existing success/failure policy (unchanged)
```

#### Brain capability path (`brain.*`)
همان chain روی `ExecutionResult` synthetic اعمال شده است:
- success path: `src/aria/core/brain/nodes/executor.py:1249` به بعد
- failure path: `src/aria/core/brain/nodes/executor.py:1306` به بعد

#### Validation synthetic path
- `src/aria/core/brain/nodes/executor.py:1968` به بعد

### ExecutionHistory integration
- `ExecutionRecord` با `drift_report` به‌صورت additive گسترش یافت:
  - `src/aria/core/brain/state.py:95`
- structural fields از طریق `ExecutionRecord.result` (payload merged) هم persist می‌شوند

## 8) Cross-domain coverage matrix

پوشش تست cross-domain در:
- `tests/unit/core/brain/test_structural_intelligence_phase45.py`

| Domain | Raw source نمونه | Structure detection | Schema inference | Drift coverage |
|---|---|---|---|---|
| Web | `offers[]` + UI refs | repetition/list + affinity | PK (`sku`) + entity inference | بله |
| Desktop | `controls[]` | form/control grouping affinity | field/entity inference | غیرمستقیم (API مشترک) |
| CLI | `stdout` + `rows[]` | cli_table affinity | domain hints | غیرمستقیم |
| Document | `sections[]` | document_section affinity | section segmentation | semantic-vs-structural drift |
| API | `json[]` | json_api affinity | PK candidates (`id`, `code`) | غیرمستقیم |

شواهد نمونه:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/structural_samples_phase45.json`

## 9) Test results & logs

### 9.1 Core structural + semantic/unified/executor integration
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/pytest_structural_core.log`

نتیجه:
- `40 passed`

شامل:
- deterministic structural pipeline
- cross-domain golden structural tests (web/desktop/cli/document/api)
- schema inference tests
- drift detection tests (minor / schema shift / semantic-vs-structural)
- executor propagation to payload/history/learning
- semantic/unified compatibility regressions (فاز ۴۳/۴۴)
- hand contract backward compatibility defaults

ارجاعات تست‌های Phase45:
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:13`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:32`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:53`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:73`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:92`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:110`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:128`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:152`
- `tests/unit/core/brain/test_structural_intelligence_phase45.py:177`
- `tests/unit/core/brain/test_executor_hardening.py:428`
- `tests/unit/core/brain/test_executor_hardening.py:517`
- `tests/unit/core/hand/test_contracts_structural_phase45.py:8`

### 9.2 Idempotency / telemetry / adapter / evidence contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/pytest_idempotency_kafka_contracts.log`

نتیجه:
- `7 passed`

برداشت فنی:
- idempotency semantics unchanged
- telemetry/evidence pack contracts preserved
- adapter contract tests preserved

### 9.3 Deterministic replay + golden traces
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/pytest_replay_golden.log`

نتیجه:
- `9 passed`

برداشت فنی:
- replay hashing determinism preserved
- golden trace regression guards preserved

### 9.4 Legacy consumer compatibility
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/pytest_legacy_consumers.log`

نتیجه:
- `2 passed`

برداشت فنی:
- consumerهای legacy با payload additive جدید همچنان parse می‌کنند

## 10) Determinism & replay validation

### Deterministic structural outputs
تضمین با دو لایه:
1. pure functions + sorting/canonicalization در `structural_intelligence.py`
2. تست deterministic:
   - `tests/unit/core/brain/test_structural_intelligence_phase45.py:13`

### Replay safety
- هیچ تغییری در planner policy / replan / exploration اعمال نشد
- replay hash tests پاس شدند:
  - `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/pytest_replay_golden.log`

### Drift determinism
- `detect_drift(...)` کاملاً set-based و rule-based است
- بدون time/random/network

## 11) Kafka contract safety

### Envelope/topic contract
هیچ تغییری در فایل‌های envelope/topic mapping اعمال نشد:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد diff:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/git_diff_event_contract_paths.txt` (خالی)

### Payload growth policy
- structural fields فقط به `payload.result` اضافه می‌شوند (additive)
- top-level Kafka envelope unchanged

نمونه payload before/after:
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/brain_step_completed_payload_before_after_sample.json`

## 12) Risk assessment

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- `structured_observation`, `structure_representation`, `inferred_schema`, `drift_report` به `result` اضافه می‌شوند
- کنترل با summary-centric models و truncation/limits در observer/extractor

2. **Cross-domain false positives in drift**
- tokenهای semantic از hierarchy identifiers حذف شدند تا semantic-text-only changes به اشتباه structural drift نشوند

3. **Legacy parsing drift**
- فیلدها optional و additive هستند
- legacy tests (learning/websocket) پاس شدند

4. **Planner behavior drift**
- integration فقط annotation/merge است
- policy/replan/exploration untouched

### ریسک‌های باقی‌مانده (intentional within scope)
- classifier فاز ۴۴ فعلاً structural fields را برای تصمیم‌گیری مستقیم مصرف نمی‌کند (فقط coexistence و propagation)
- planner در این فاز consumer مستقیم structural model نیست (طبق scope)

## 13) What is NOT changed intentionally

این فاز عمداً موارد زیر را تغییر نمی‌دهد:
- planner decision logic
- planner replan policy
- exploration logic (`brain.discover_seller_area`, runtime probing behavior)
- trust gate logic
- policy wall logic
- semantic outcome rules (فاز ۴۳)
- unified failure classifier policy mapping (فاز ۴۴)
- Kafka envelope schema / topic mapping
- idempotency semantics
- external service/network dependencies

## 14) Static impact / evidence artifacts

### Static callsite impact
- ExecutionResult callsites inventory:
  - `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/static_impact_executionresult_callsites.txt`
- Adapter execute inventory (raw-context producer surface enumeration):
  - `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/static_adapter_execute_inventory.txt`
- Executor injection points (non-breaking additive hooks):
  - `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/phase45_executor_injection_points.txt`

### Diff / status artifacts
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/git_diff_stat_phase45.txt`
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/git_diff_phase45.patch`
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/phase45_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/phase45_touched_files.txt`
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-45-structural-intelligence-layer/git_status_short.txt`

## نتیجه نهایی Phase45

فاز ۴۵ در scope تعریف‌شده با موفقیت اجرا شد:
- لایه‌ی Structural Intelligence به‌صورت data-only و deterministic اضافه شد
- قرارداد `ExecutionResult` و `ExecutionRecord` به‌صورت additive گسترش یافت
- integration در Hand path / brain.* path / validation synthetic path اعمال شد
- drift detection به `ExecutionRecord` attach می‌شود
- payload/Kafka/replay/idempotency/legacy compatibility حفظ شد
- planner/exploration/policy/trust behavior عمداً unchanged باقی ماند

