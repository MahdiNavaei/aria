# گزارش تکمیل فاز ۱۴: Artifacts + Replay/Failure Schemas

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

در این فاز سه سیستم کلیدی پیاده‌سازی شدند:

1. **Content-Addressed Artifact Store** -- ذخیره‌سازی artifacts با SHA-256 و lifecycle management
2. **Execution Trace Schema** -- ساختار کامل برای ثبت و replay اجراها
3. **Failure Record Schema** -- ثبت، دسته‌بندی و clustering خطاها

همچنین مدل‌های موجود UIRef، Skill و Policy تکمیل شدند.

---

## کارهای انجام‌شده

### 1) Content-Addressed Artifact Store
- `src/aria/core/artifacts/store.py`
- SHA-256 hashing برای content-addressed naming
- نام‌گذاری: `{type}__{semantic}__{date}__{shorthash}.yaml`
- Lifecycle management: LEARNED -> VALIDATED -> STABLE
- Auto-promotion: بعد از 5+ استفاده موفق (80%+) به VALIDATED ارتقا پیدا می‌کند
- Integrity verification با مقایسه hash
- Index persistence در `index.json`

### 2) UIRef با BoundingBox
- `src/aria/core/eye/uiref.py`
- مدل `BoundingBox` با: `center`, `area`, `contains_point`, `overlaps`, `iou`
- فیلد `bbox` اضافه شده به `Locator`
- فیلد `last_failure` اضافه شده به `Locator`
- فیلد `primary_vision_bbox` اضافه شده به `UIRef`
- متدهای `add_vision_locator()` و `get_best_locator()` اضافه شده

### 3) ErrorHandler در Skill
- `src/aria/core/learning/skill_extractor.py`
- dataclass `ErrorHandler` با فیلدهای: `error_pattern`, `action`, `max_retries`, `fallback_skill_id`, `message`
- متد `get_handler_for_error(error)` در `Skill` برای regex matching
- فیلدهای `status`, `version`, `last_used` اضافه شده به `Skill`

### 4) Priority و Conditions در Policy
- `src/aria/core/learning/policy_learner.py`
- فیلد `priority: int` (0-1000)
- فیلد `conditions: list[dict]` برای شرایط ساختاریافته
- فیلد `action_params: dict` برای پارامترهای اکشن
- property `success_rate`
- متد `matches(context)` با شرایط: equals, contains, regex, in_list, greater_than

### 5) Execution Trace Schema
- `src/aria/core/artifacts/schemas/trace.py`
  - `ExecutionTrace`: trace کامل یک اجرا با content_hash
  - `StepRecord`: ثبت input/output هر step
  - `StepInput`: capability, parameters, observation, trust_level
  - `StepOutput`: outcome, result_data, duration_ms, post_observation
  - `ObservationSnapshot`: وضعیت visual/DOM/window در یک لحظه
  - `ReplayConfiguration`: تنظیمات replay (exact/adaptive/counterfactual)
  - `StepOutcome`: 7 حالت (success, failed, skipped, timeout, ...)
- `src/aria/core/artifacts/schemas/trace_store.py`
  - `TraceStore`: ذخیره immutable JSON با index
  - `save()`, `load()`, `get_recent()`

### 6) Failure Record Schema
- `src/aria/core/artifacts/schemas/failure.py`
  - `FailureRecord`: ثبت کامل خطا با context
  - `FailureCategory`: 11 دسته (UI_ELEMENT, NETWORK, LOGIC, ...)
  - `FailureSeverity`: 4 سطح (CRITICAL, HIGH, MEDIUM, LOW)
  - `FailureSource`: 7 منبع (EYE, HAND, BRAIN, ...)
  - `FailureContext`: context کامل شامل UI و Network
  - `compute_signature()`: تولید signature برای clustering
  - `FailureCluster`: گروه‌بندی خطاهای مشابه
  - `FailureTaxonomy`: مدیریت taxonomy با auto-clustering
  - `get_top_clusters()`, `get_unresolved()`

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_artifact_store.py` | 8 | store/load, promote, record_use, auto-promote, integrity, hash |
| `test_trace_schema.py` | 11 | ExecutionTrace, StepRecord, complete, hash, TraceStore |
| `test_failure_schema.py` | 9 | FailureRecord, signature, cluster, taxonomy, filtering |

### اجرای E2E تمام فازها
```
.venv\Scripts\python -W error::DeprecationWarning -m pytest \
  tests/unit/core/test_artifact_store.py \
  tests/unit/core/test_trace_schema.py \
  tests/unit/core/test_failure_schema.py \
  tests/unit/observability/ \
  tests/unit/test_state.py tests/unit/test_executor.py \
  tests/unit/core/test_uiref_resolver.py \
  tests/unit/events/test_event_bus.py \
  tests/integration/test_learning.py -v
```
**نتیجه:** 77 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## باگ‌های شناسایی و رفع‌شده

### باگ: yaml.ConstructorError هنگام load artifact
**مشکل:** `yaml.safe_load` نمی‌تواند Pydantic enum objects (مانند `ArtifactType`) را بخواند.  
**رفع:** استفاده از `model_dump(mode="json")` به جای `model_dump()` هنگام نوشتن metadata.

---

## فایل‌های ایجاد/ویرایش‌شده

### جدید
```
src/aria/core/artifacts/__init__.py
src/aria/core/artifacts/store.py
src/aria/core/artifacts/schemas/__init__.py
src/aria/core/artifacts/schemas/trace.py
src/aria/core/artifacts/schemas/trace_store.py
src/aria/core/artifacts/schemas/failure.py
tests/unit/core/test_artifact_store.py
tests/unit/core/test_trace_schema.py
tests/unit/core/test_failure_schema.py
```

### ویرایش‌شده
```
src/aria/core/eye/uiref.py            -- BoundingBox, Locator.bbox, UIRef helpers
src/aria/core/learning/skill_extractor.py  -- ErrorHandler, Skill.get_handler_for_error
src/aria/core/learning/policy_learner.py   -- priority, conditions, matches()
```

---

## چک‌لیست

### Artifact Store
- [x] ArtifactStore با SHA-256 hashing
- [x] نام‌گذاری content-addressed
- [x] Lifecycle management (learned -> validated -> stable)
- [x] Auto-promotion بر اساس success rate

### UIRef/Skill/Policy
- [x] BoundingBox با center/area/contains_point/overlaps/iou
- [x] Locator با bbox و last_failure
- [x] UIRef با add_vision_locator و get_best_locator
- [x] ErrorHandler model با regex matching
- [x] Policy با priority, conditions, matches()

### Execution Trace Schema
- [x] ExecutionTrace با content_hash
- [x] StepRecord با StepInput/StepOutput
- [x] ObservationSnapshot
- [x] ReplayConfiguration
- [x] TraceStore با save/load/get_recent

### Failure Record Schema
- [x] FailureRecord با compute_signature
- [x] FailureCategory (11 دسته)
- [x] FailureContext با UI/Network context
- [x] FailureCluster و FailureTaxonomy
- [x] Auto-clustering و get_top_clusters

### تست‌ها
- [x] 28 تست فاز 14 pass
- [x] 77 تست E2E (فاز 12+13+14) pass
- [x] صفر هشدار (با `-W error::DeprecationWarning`)

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| `TraceStore.find_similar()` | Added regex-based search over trace goals by domain |
| `Skill.add_error_handler()` | Added method to append error handlers to Skill |
| `create_high_risk_policy()` | Helper to create REQUIRE_HUMAN policy for risky capabilities |
| `create_domain_block_policy()` | Helper to create domain-blocking policy |
| `Policy.updated_at` | Added field for tracking policy update timestamps |

---

## 🔧 اصلاحات Excel Generation & Crash-Safe Persistence (2026-02-10)

### تغییرات کلیدی Codex

#### 1. Offer Extraction Helpers
- **فایل:** `src/aria/core/brain/extraction/offers.py` (جدید)
- **قابلیت‌ها:**
  - `OfferRow` dataclass - Structured offer data
  - `coerce_offer_row()` - Normalize raw data به OfferRow
  - `validate_offer_row()` - Row-level validation
  - `append_jsonl()` - Crash-safe append به JSONL
  - `iter_jsonl()` - Read JSONL file
  - `build_excel_from_jsonl()` - Build Excel از JSONL با deduplication

#### 2. Crash-Safe Partial Results
- **فایل:** `src/aria/core/brain/extraction/offers.py`
- **قابلیت:** `partial_results_path()` - مسیر JSONL برای partial results
- **استفاده:** در `brain.extract_and_persist_offers`
- **مزیت:** اگر execution crash کند، partial data حفظ می‌شود

#### 3. Excel Generation با Validation
- **فایل:** `src/aria/core/brain/extraction/offers.py`
- **قابلیت:** `build_excel_from_jsonl()`
- **فرآیند:**
  1. Read JSONL file
  2. Coerce هر row به `OfferRow`
  3. Validate هر row
  4. Deduplicate با `offer.key()` (seller_name + price)
  5. Build DataFrame با required columns
  6. Write Excel با SHA256 checksum

#### 4. Desktop Path Resolution
- **فایل:** `src/aria/utils/paths.py` (جدید)
- **قابلیت:** `resolve_desktop_path()` - پیدا کردن Desktop path
- **پشتیبانی:**
  - Windows: `USERPROFILE\Desktop`, OneDrive Desktop
  - macOS/Linux: `~/Desktop`
  - Fallback: create `~/Desktop` if missing
- **استفاده:** در `default_excel_path()`

#### 5. SHA256 File Checksum
- **فایل:** `src/aria/utils/paths.py`
- **قابلیت:** `sha256_file()` - محاسبه SHA256 checksum
- **استفاده:** برای verification Excel file

#### 6. Domain-Based Naming
- **فایل:** `src/aria/core/brain/extraction/offers.py`
- **قابلیت:**
  - `domain_base_from_goal()` - Extract domain base (digikala → digikala)
  - `product_short_from_goal()` - Extract product short (S25 Ultra → s25_ultra)
  - `default_excel_path()` - Generate filename: `{domain}_{product}_sellers.xlsx`

### فایل‌های جدید/ویرایش شده

#### جدید
- `src/aria/core/brain/extraction/offers.py` - Offer extraction helpers
- `src/aria/utils/paths.py` - Desktop path + SHA256

#### ویرایش شده
- `src/aria/core/brain/nodes/executor.py` - Excel generation capability
