# 📋 گزارش تکمیل فاز 4: چشم (Perception با VLM)

> **تاریخ:** 2026-02-03  
> **وضعیت:** ✅ تکمیل شده

---

## ✅ کارهای انجام شده

### گام 1: Screenshot Service
- [x] ساخت `Screenshot` و `ScreenshotService` برای browser و desktop
- [x] ذخیره‌سازی فایل و مدیریت محدودیت حجم
- [x] پشتیبانی از فرمت و کیفیت بر اساس تنظیمات

### تنظیمات
- [x] اولویت دادن env overrides نسبت به فایل‌های YAML برای تنظیمات Eye

### گام 2: VLM Analyzer
- [x] پیاده‌سازی `VLMAnalyzer` با پرامپت استاندارد تحلیل صفحه
- [x] استخراج JSON از پاسخ مدل و گزارش عناصر
- [x] قابلیت locate element با پرامپت مستقل

### گام 3: UIRef Extraction
- [x] تعریف مدل‌های `UIRef` و `Locator`
- [x] استخراج locatorها از Playwright element handle
- [x] ذخیره و بازیابی UIRef در SemanticMemory

### گام 4: Observation Model
- [x] تعریف مدل‌های `Observation`، `Element`، `Blocker` و `PageState`
- [x] پوشش وضعیت‌های blocked/loading/error/ready

### گام 5: Eye Service
- [x] ساخت سرویس `Eye` برای capture + analyze + detect blockers
- [x] تولید event های perception با error handling مناسب
- [x] متد locate element و extract UIRef

### گام 6: Brain Integration
- [x] به‌روزرسانی Observer node برای مدل جدید Observation
- [x] ثبت state، blockers و metadata در history

### گام 7: تست‌ها
- [x] تست واحد برای Screenshot/VLM/UIRef
- [x] تست یکپارچه Eye با mock سرویس‌ها

---

## 🧩 فایل‌های ایجاد/ویرایش شده

### Eye Core
- `src/aria/core/eye/models.py`
- `src/aria/core/eye/screenshot.py`
- `src/aria/core/eye/vlm.py`
- `src/aria/core/eye/uiref.py`
- `src/aria/core/eye/eye.py`
- `src/aria/core/eye/__init__.py`

### Brain
- `src/aria/core/brain/nodes/observer.py`

### تست‌ها
- `tests/unit/test_screenshot.py`
- `tests/unit/test_vlm.py`
- `tests/unit/test_uiref.py`
- `tests/integration/test_eye.py`

### تنظیمات/پکیج‌ها
- `pyproject.toml`
- `src/aria/config/settings.py`

---

## 📦 پکیج‌های اضافه‌شده

- `Pillow>=10.0.0`
- `aiofiles>=23.0.0`

---

## 🧪 تست‌ها

| تست | نتیجه |
|-----|-------|
| Unit tests | ✅ پاس شد |
| Integration (Eye) | ✅ پاس شد |

```bash
.\.venv\Scripts\python -m pytest tests\unit -v
.\.venv\Scripts\python -m pytest tests\integration\test_eye.py -v
.\.venv\Scripts\python -m pytest tests\unit\test_screenshot.py -v
```

---

## 📊 وضعیت نهایی

- [x] Screenshot capture برای browser و desktop فعال است
- [x] VLM analysis و element detection آماده است
- [x] Blocker detection و state recognition انجام می‌شود
- [x] UIRef extraction و ذخیره‌سازی کامل است
- [x] Eye با Brain یکپارچه شده است
- [x] تست‌ها پاس شدند

---

## R&D Audit and Fixes (2026-02-06)

### Bug Fixes

| Bug | Severity | Fix |
|-----|----------|-----|
| VISION_BBOX coordinate key mismatch | CRITICAL | `uiref.py` stores `{x,y,width,height}` but `uiref_resolver.py` read `{x1,y1,x2,y2}`. Now supports both formats with automatic detection. |
| `FakeVLMAnalyzer.analyze()` missing `context` kwarg | MEDIUM | Integration test updated to accept `context=None` parameter |

### R&D Improvements

#### 1. Context-Aware VLM Prompting
- **File:** `src/aria/core/eye/vlm.py`
- `analyze()` now accepts `context: dict` parameter
- Goal and current step passed to VLM prompt
- A VLM that knows "user is filling a job application" produces better element identification
- **File:** `src/aria/core/eye/eye.py`
- `observe()` no longer discards `context` parameter (was `_ = context or {}`)

#### 2. OCR Text Extraction (NEW)
- **File:** `src/aria/core/eye/vlm.py`
- New `extract_text(screenshot, language="fa")` method
- Uses dedicated OCR model for Persian/Arabic text
- Low temperature (0.1) for accurate extraction
- Preserves reading order (RTL for Persian)

#### 3. VLM Fallback Model Switching
- **File:** `src/aria/core/eye/vlm.py`
- Primary VLM call wrapped in try/except
- On failure, retries with fallback model from config
- Returns error dict with `page_type: "unknown"` if both fail

#### 4. Observation Diffing (NEW)
- **File:** `src/aria/core/eye/observation_diff.py` (new file)
- `diff_observations(prev, current)` compares consecutive observations
- Detects: URL changes, element additions/removals, blocker changes
- Returns `ObservationDiff` with change_summary
- Enables skipping redundant VLM calls when nothing changed

### Test Coverage
- Integration test `test_eye.py` updated for context parameter
- `tests/unit/test_embedder.py` (4 tests): model loading, embed, cache, similarity

---

## 🚀 گام بعدی

فاز بعدی: **Phase 5: Hand (Execution)**
