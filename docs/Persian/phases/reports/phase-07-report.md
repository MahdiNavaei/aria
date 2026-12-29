# 📋 گزارش تکمیل فاز 7: Learning Loop

> **تاریخ:** 2026-02-03  
> **وضعیت:** ✅ تکمیل شده

---

## ✅ کارهای انجام شده

### گام 1: Learning Engine Base
- [x] پیاده‌سازی `LearningEngine` با مصرف Kafka و routing رویدادها
- [x] افزودن singleton `get_learning_engine`
- [x] پشتیبانی از group_id و disable شدن با config
- فایل‌های ایجاد شده:
  - `src/aria/core/learning/engine.py`

### گام 2: Skill Extractor
- [x] پیاده‌سازی `SkillExtractor` با جمع‌آوری trace و استخراج skill
- [x] تحلیل trace با LLM و ذخیره در SemanticMemory
- [x] پشتیبانی از min_steps و success_required
- فایل‌های ایجاد شده:
  - `src/aria/core/learning/skill_extractor.py`

### گام 3: Policy Learner
- [x] پیاده‌سازی `PolicyLearner` برای correction/approval/rejection
- [x] ذخیره policy در SemanticMemory با confidence اولیه قابل تنظیم
- فایل‌های ایجاد شده:
  - `src/aria/core/learning/policy_learner.py`

### گام 4: UIRef Refiner
- [x] پیاده‌سازی `UIRefRefiner` برای افزایش/کاهش confidence
- [x] افزودن locatorهای جدید از element_info
- [x] اضافه شدن `last_success` به Locator
- فایل‌های ایجاد شده/ویرایش شده:
  - `src/aria/core/learning/uiref_refiner.py`
  - `src/aria/core/eye/uiref.py`

### گام 5: Learning Registration
- [x] ثبت handlerها در `setup_learning`
- [x] اتصال به رویدادهای Hand/Brain/Human
- فایل‌های ایجاد شده/ویرایش شده:
  - `src/aria/core/learning/__init__.py`

### گام 6: OpenAdapt Integration
- [x] کلون OpenAdapt و حذف Git history
- [x] افزودن `aria_extensions` و ثبت نسخه upstream
- [x] پیاده‌سازی Skill Converter و Recording Bridge
- فایل‌های ایجاد شده/ویرایش شده:
  - `vendor/openadapt/UPSTREAM_VERSION.md`
  - `vendor/openadapt/aria_extensions/__init__.py`
  - `vendor/openadapt/aria_extensions/skill_converter.py`
  - `vendor/openadapt/aria_extensions/recording_bridge.py`
  - `vendor/README.md`

---

## 📁 فایل‌های ایجاد/ویرایش شده

### Config
- `config/learning.yaml`
- `src/aria/config/learning.py`
- `src/aria/config/settings.py`
- `src/aria/config/__init__.py`
- `.env.example`

### Learning Core
- `src/aria/core/learning/engine.py`
- `src/aria/core/learning/skill_extractor.py`
- `src/aria/core/learning/policy_learner.py`
- `src/aria/core/learning/uiref_refiner.py`
- `src/aria/core/learning/__init__.py`

### Vendor
- `vendor/openadapt/UPSTREAM_VERSION.md`
- `vendor/openadapt/aria_extensions/__init__.py`
- `vendor/openadapt/aria_extensions/skill_converter.py`
- `vendor/openadapt/aria_extensions/recording_bridge.py`
- `vendor/README.md`

### Data
- `data/recordings/`

### Tests
- `tests/integration/test_learning.py`

---

## 🧪 تست‌ها

| تست | نتیجه |
|-----|-------|
| Unit tests | ✅ پاس شد (24 تست) |
| Learning integration | ✅ پاس شد (4 تست) |
| Full test suite | ✅ پاس شد (49 تست) |

```bash
.\.venv\Scripts\python -m pytest tests\unit -v
.\.venv\Scripts\python -m pytest tests\integration\test_learning.py -v
.\.venv\Scripts\python -m pytest tests/ -v
```

---

## 🔍 Linting

| بررسی | نتیجه |
|------|-------|
| ruff check --select ALL | ✅ All checks passed! |

### اصلاحات انجام شده:
- **engine.py**: انتقال imports به TYPE_CHECKING، استفاده از `contextlib.suppress`، اصلاح docstrings
- **skill_extractor.py**: کاهش پیچیدگی `_build_trace_summary`، اصلاح exception handling، بهبود type hints
- **policy_learner.py**: حذف imports استفاده نشده، اصلاح type annotations
- **uiref_refiner.py**: تبدیل `success` به keyword-only argument، اصلاح docstrings
- **OpenAdapt extensions**: اصلاح docstrings و مرتب‌سازی `__all__`

---

## 📦 پکیج‌های نصب شده

```bash
# بدون نصب جدید
```

---

## 🔧 فایل‌های Config ایجاد شده

- `config/learning.yaml`
- `.env.example` (LEARNING_ENABLED, ARTIFACTS_DIR, RECORDINGS_DIR, KAFKA_CONSUMER_GROUP_LEARNING)

---

## 📊 وضعیت نهایی

- [x] Learning Engine رویدادها را مصرف می‌کند
- [x] SkillExtractor skills را استخراج می‌کند
- [x] PolicyLearner از feedback یاد می‌گیرد
- [x] UIRefRefiner locators را بهبود می‌دهد
- [x] OpenAdapt vendored و aria_extensions آماده است
- [x] تست‌ها پاس شدند

---

## R&D Audit and Fixes (2026-02-07)

### Bug Fixes (3)

| Bug | Severity | Fix |
|-----|----------|-----|
| Approval reinforcement never matches | MEDIUM | Added `original_action` and `corrected_action` structured fields to Policy. Approval matching now compares structured JSON, not stringified text. |
| Rejection policy stores Python repr | LOW | Changed to use `self._action_name()` for human-readable text |
| OpenAdapt capture stubs empty | LOW | Added detailed TODO comments explaining subprocess integration requirement |

### New Features (1)

#### Persistent Trace Storage (NEW)
- **File:** `src/aria/core/learning/trace_store.py` (new file)
- Redis-backed storage with in-memory fallback
- Key: `aria:traces:{signature}`, TTL: configurable (default 30 days)
- `get_traces()`, `store_trace()`, `clear_signature()`, `cleanup_old()`
- Survives process restarts, enabling multi-day trace accumulation for skill extraction

### R&D: Structured Policy Storage
- Policy dataclass now has `original_action: str` and `corrected_action: str` fields
- Stored as JSON strings for programmatic matching
- Approval reinforcement uses structured comparison: `stored_corrected == action_str`
- Based on 2025 DRIFT paper (implicit feedback > explicit)

---

## 🔧 اصلاحات Learning Pipeline & Cross-Session Memory (2026-02-10)

### تغییرات کلیدی Codex

#### 1. Learning Verification Pipeline
- **فایل:** `src/aria/core/learning/lessons.py`
- **قابلیت:** `verify_learning_pipeline()` - بررسی کامل learning persistence
- **چک‌ها:**
  - **Redis:** Set/Get session state برای اثبات persistence
  - **Kafka:** Consume probe event با trace_id
  - **Qdrant:** Upsert و count embeddings با trace_id
- **خروجی:** Diagnostic dict با `redis`, `kafka`, `qdrant` status
- **استفاده:** در `brain.verify_learning_pipeline` capability

#### 2. Runtime Lessons Storage
- **فایل:** `src/aria/core/learning/lessons.py`
- **قابلیت:** `append_runtime_lesson()` - ذخیره lesson به صورت crash-safe
- **ذخیره‌سازی:**
  - File: `data/llm/feedback/web_agent_runtime_lessons.jsonl`
  - Redis: `runtime_lessons:{user_id}` cache (TTL: 7 days)
  - Kafka: `LEARNING_ARTIFACT` event
- **فیلدها:** `goal`, `error_signature`, `failed_step_id`, `failed_capability`, `first_actions`, `screenshot_path`, `suggestion`

#### 3. Cross-Session Lesson Retrieval
- **فایل:** `src/aria/core/learning/lessons.py`
- **قابلیت:** `load_file_runtime_lessons()` - بارگذاری lessons از JSONL
- **روش:**
  - Token overlap scoring با goal
  - Ranking بر اساس similarity
  - Return top N lessons
- **استفاده:** در Planner برای inject کردن lessons به prompt

#### 4. Action Correlation Logging
- **فایل:** `src/aria/core/brain/nodes/executor.py`
- **قابلیت:** Log کردن هر action با correlation data
- **فیلدها:**
  - `action` - Capability name
  - `reasoning` - Reasoning trace
  - `past_lessons_consulted` - List of lesson IDs
  - `lesson_influence` - How lessons influenced decision
  - `confidence` - Confidence score
  - `alternatives_considered` - Alternative actions
  - `why_this_action` - Explanation
  - `result` - Success/error data
- **ذخیره:** در `agent_learning_events.jsonl`

#### 5. Learning Broken Detection
- **فایل:** `src/aria/core/brain/nodes/executor.py`
- **قابلیت:** `_record_attempt_failure_and_store_lesson()` - تشخیص تکرار اشتباهات
- **منطق:**
  - Compare error signature + first action fingerprints
  - اگر یکسان باشند و `retrieved_lessons_count > 0` → learning broken
  - Emit `learning_broken_repeated_mistake` event
- **استفاده:** برای fail fast اگر learning کار نمی‌کند

#### 6. Attempt Tracking
- **فایل:** `src/aria/core/brain/state.py`
- **تغییرات:**
  - `current_attempt_execution_start` - Index شروع attempt فعلی
  - `attempt_summaries` - List of attempt summaries
- **فایل:** `src/aria/core/brain/nodes/executor.py`
  - `_attempt_first_actions()` - اولین actions هر attempt
  - `_attempt_first_action_fingerprints()` - Fingerprints برای comparison
  - `_normalize_error_signature()` - Normalize error برای comparison

#### 7. Lessons در Brain Prompts
- **فایل:** `src/aria/core/brain/nodes/executor.py`
- **قابلیت:** `_lessons_prompt_block()` - ساخت prompt block از retrieved lessons
- **استفاده:** در `brain.verify_product_page`, `brain.discover_seller_area`, `brain.extract_and_persist_offers`
- **فرمت:**
```
RETRIEVED LESSONS (use to avoid repeating mistakes):
- [lesson_id] source: content...
```

#### 8. Qdrant Integration برای Learning
- **فایل:** `src/aria/adapters/qdrant/__init__.py` (جدید)
- **قابلیت:**
  - `get_qdrant_client()` - Singleton Qdrant client
  - `ping_qdrant()` - Health check
  - `count_points_containing_trace_id()` - Count embeddings
- **استفاده:** در learning verification

### فایل‌های جدید/ویرایش شده

#### جدید
- `src/aria/core/learning/lessons.py` - Learning verification + runtime lessons
- `src/aria/adapters/qdrant/__init__.py` - Qdrant adapter utilities

#### ویرایش شده
- `src/aria/core/brain/nodes/executor.py` - Learning integration, action correlation, attempt tracking
- `src/aria/core/brain/state.py` - Attempt tracking fields
- `src/aria/core/hand/executor.py` - Pass-through lessons metadata

---

## 🚀 گام بعدی

فاز بعدی: **Phase 8: UI & Dashboard**
