# 📋 گزارش تکمیل فاز 5: دست (Execution Adapters)

> **تاریخ:** 2026-02-03  
> **وضعیت:** ✅ تکمیل شده

---

## ✅ کارهای انجام شده

### گام 1: Vendor Projects
- [x] Clone پروژه‌های `browser-use` و `skyvern`
- [x] حذف Git history و افزودن `aria_extensions/`
- [x] ثبت نسخه upstream در `UPSTREAM_VERSION.md`

### گام 2: Capability Interface
- [x] تعریف `CapabilityCategory` و `Capability`
- [x] مدل `CapabilityResult` و `ExecutionContext`
- [x] اینترفیس `CapabilityAdapter`

### گام 3: Browser Adapter
- [x] پیاده‌سازی Playwright adapter با تنظیمات `hand.yaml`
- [x] پشتیبانی از web.* actions (navigate/click/fill/select/extract/screenshot/scroll/wait/upload)
- [x] اتصال Eye برای screenshot و vision fallback

### گام 4: Desktop Adapter
- [x] پیاده‌سازی desktop.* با pyautogui
- [x] تنظیم fail-safe و pause از config
- [x] قابلیت screenshot و window focus/find

### گام 5: Form Filler (Skyvern-style)
- [x] استخراج فیلدها از Observation
- [x] نگاشت داده به فیلدها با fuzzy match
- [x] fallback با vision برای فیلدهای بدون selector

### گام 6: ML Adapter
- [x] job matching
- [x] cover letter generation
- [x] استخراج اطلاعات شغل (با Crawl4AI در صورت نیاز)

### گام 7: Hand Service
- [x] مدیریت lifecycle adapterها
- [x] routing capabilityها
- [x] retry logic و error handling

### رویدادها و تنظیمات
- [x] اضافه شدن event type های hand execution (started/completed/failed)
- [x] پشتیبانی از `hand.yaml` و env overrides

---

## 🧩 فایل‌های ایجاد/ویرایش شده

### Vendor
- `vendor/README.md`
- `vendor/browser-use/UPSTREAM_VERSION.md`
- `vendor/browser-use/aria_extensions/__init__.py`
- `vendor/browser-use/aria_extensions/hitl_hooks.py`
- `vendor/browser-use/aria_extensions/event_emitter.py`
- `vendor/skyvern/UPSTREAM_VERSION.md`
- `vendor/skyvern/aria_extensions/__init__.py`
- `vendor/skyvern/aria_extensions/form_filler.py`

### Config
- `config/hand.yaml`
- `src/aria/config/hand.py`
- `src/aria/config/settings.py`
- `src/aria/config/__init__.py`

### Hand Core
- `src/aria/core/hand/capability.py`
- `src/aria/core/hand/hand.py`
- `src/aria/core/hand/__init__.py`

### Adapters
- `src/aria/adapters/browser/adapter.py`
- `src/aria/adapters/browser/form_filler.py`
- `src/aria/adapters/browser/__init__.py`
- `src/aria/adapters/desktop/adapter.py`
- `src/aria/adapters/desktop/__init__.py`
- `src/aria/adapters/ml/adapter.py`
- `src/aria/adapters/ml/__init__.py`

### Events
- `src/aria/models/events/envelope.py`
- `src/aria/adapters/kafka/event_bus.py`

### تست‌ها
- `tests/unit/test_capability.py`
- `tests/integration/test_browser_adapter.py`
- `tests/integration/test_hand.py`
- `tests/integration/test_form_filler.py`

---

## 🧪 تست‌ها

| تست | نتیجه |
|-----|-------|
| Unit tests | ✅ پاس شد |
| Browser adapter (mocked) | ✅ پاس شد |
| Hand routing | ✅ پاس شد |
| Form filler | ✅ پاس شد |

```bash
.\.venv\Scripts\python -m pytest tests\unit -v
.\.venv\Scripts\python -m pytest tests\integration\test_browser_adapter.py -v
.\.venv\Scripts\python -m pytest tests\integration\test_hand.py -v
.\.venv\Scripts\python -m pytest tests\integration\test_form_filler.py -v
```

---

## 📊 وضعیت نهایی

- [x] Hand adapters آماده و قابل استفاده هستند
- [x] Browser/desktop/ML routing درست انجام می‌شود
- [x] فرم‌ها با vision fallback پشتیبانی می‌شوند
- [x] تنظیمات Hand از YAML و env پشتیبانی می‌شود
- [x] تست‌ها پاس شدند

---

## R&D Audit and Fixes (2026-02-06)

### Bug Fixes

| Bug | Severity | Fix |
|-----|----------|-----|
| VISION_BBOX coordinate mismatch in `uiref_resolver.py` | CRITICAL | Resolver now supports both `{x,y,width,height}` and `{x1,y1,x2,y2}` formats with automatic detection |
| `pyautogui.typewrite()` ASCII-only | HIGH | Desktop adapter now detects non-ASCII text and uses clipboard paste (`pyperclip.copy()` + `Ctrl+V`) for Unicode/Persian text |
| Form filler character-set matching | MEDIUM | `"Phone"` and `"Photo"` scored equally. Replaced with `rapidfuzz.fuzz.token_sort_ratio()` (50% threshold). Falls back to substring matching if rapidfuzz not installed. |
| `hitl_bridge.py` syntax error | LOW | Two statements on one line (missing newline). Fixed. |

### R&D Improvements

#### 1. Fuzzy Form Field Matching (rapidfuzz)
- **File:** `src/aria/adapters/browser/form_filler.py`
- Replaced naive `len(set(key) & set(label))` with `fuzz.token_sort_ratio`
- Score cutoff: 50% (prevents false matches)
- Graceful fallback to substring matching if `rapidfuzz` not installed
- Handles common variations: "E-mail" vs "Email Address" vs "email_addr"

#### 2. Unicode Desktop Typing
- **File:** `src/aria/adapters/desktop/adapter.py`
- `_type()` detects `text.isascii()` before choosing method
- ASCII: `pyautogui.typewrite()` (fast, precise)
- Unicode: `pyperclip.copy()` + `pyautogui.hotkey('ctrl', 'v')` (clipboard paste)
- Fallback if pyperclip not available: char-by-char with skip for non-ASCII

### Test Coverage Added
- `tests/unit/test_desktop_adapter.py` (6 tests): click, type ASCII, type Unicode, hotkey, screenshot, capabilities list
- All tests use `ExecutionContext` with required fields (session_id, domain)

### Dependencies Added
- `rapidfuzz>=3.0.0` (optional, for form field matching)
- `pyperclip>=1.8.0` (optional, for Unicode desktop typing)

---

## 🔧 اصلاحات Dynamic Browser Automation (2026-02-10)

### تغییرات کلیدی Codex

#### 1. حذف Hardcoded Selectors
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **مشکل:** استفاده از CSS selectors و XPath hardcoded
- **راه‌حل:** جایگزینی با semantic locators (Playwright `get_by_role`, `get_by_text`, `get_by_label`, `get_by_placeholder`)
- **تغییرات:**
  - `_click()`: استفاده از `page.get_by_text()` به جای `page.click(selector)`
  - `_fill()`: استفاده از `page.get_by_label()` / `get_by_placeholder()` به جای `page.fill(selector)`
  - `_select()`: استفاده از `page.get_by_role("combobox")` به جای `page.select_option(selector)`
  - `_extract()`: استفاده از `page.get_by_text()` به جای `page.query_selector(selector)`
  - `_wait()`: استفاده از `page.get_by_text().wait_for()` به جای `page.wait_for_selector()`

#### 2. Dynamic Search Surface Detection
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** `_open_search_surface()` - تشخیص و باز کردن search surface به صورت dynamic
- **روش:**
  - JavaScript evaluation برای scoring elements بر اساس hints (search, جستجو, ...)
  - Ranking بر اساس text, aria-label, id, class
  - Click کردن top-ranked element
  - Fallback به keyboard shortcuts (Control+K, /)
  - Retry با excluded signatures

#### 3. Dynamic Search Input Filling
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** `_fill_search_input_and_submit()` - پیدا کردن و پر کردن search input
- **روش:**
  - JavaScript evaluation برای scoring inputs
  - استفاده از Playwright `get_by_role("searchbox")`
  - Fallback به placeholder/label matching
  - Submit با Enter key

#### 4. Dynamic Overlay Dismissal
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** `_dismiss_overlay()` - بستن popups/modals به صورت dynamic
- **روش:**
  - JavaScript evaluation برای پیدا کردن close buttons
  - Scoring بر اساس aria-label, title, class patterns
  - Fallback به keyboard Escape
  - Text-based matching برای dismiss hints (بستن, انصراف, ...)

#### 5. Persian Number Normalization
- **فایل:** `src/aria/utils/numbers.py` (جدید)
- **قابلیت:** `normalize_price_to_int()` - تبدیل اعداد فارسی/عربی به integer
- **پشتیبانی:**
  - Persian numerals (۱۲۳۴۵)
  - Arabic-Indic numerals (١٢٣٤٥)
  - Comma separators (۱۲,۳۴۵,۶۷۸)
  - Currency words (تومان, ریال)
  - ZWNJ handling

#### 6. Page Snapshot Collection
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** `_collect_page_snapshot()` - جمع‌آوری DOM context
- **خروجی:** Structured snapshot با links, buttons, inputs, body text
- **استفاده:** برای Brain decision-making

#### 7. Visual Context Collection
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** `_collect_visual_context()` - جمع‌آوری visual context از Eye
- **استفاده:** برای Brain decision-making

#### 8. Browser Launch Resilience
- **فایل:** `src/aria/adapters/browser/adapter.py`
- **قابلیت:** Fallback به system Chrome/Edge اگر Playwright browsers نصب نباشند
- **Auto-install:** تلاش برای نصب Playwright browsers

### فایل‌های جدید/ویرایش شده

#### جدید
- `src/aria/utils/numbers.py` - Persian/Arabic number normalization

#### ویرایش شده
- `src/aria/adapters/browser/adapter.py` - Dynamic selectors, search detection, overlay dismissal
- `src/aria/adapters/browser/form_filler.py` - Vision-first field matching

---

## 🚀 گام بعدی

فاز بعدی: **Phase 6: Job Apply Plugin**
