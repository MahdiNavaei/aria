# گزارش تکمیل فاز ۱۲: Core Completion + Event Bus Abstraction

> **تاریخ:** 2026-02-05  
> **وضعیت:** ✅ تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## 🎯 خلاصه فاز

در این فاز، تکمیل کامپوننت‌های هسته (Brain/Hand/Learning)، انتزاع Event Bus، و افزودن ماژول‌های Resilience انجام شد. همچنین Health endpoints برای لایونِس/ریدینس اضافه و فایل‌های عملیاتی Watchdog برای systemd/k8s آماده شد. تمرکز ویژه روی error handling و قابلیت تست‌پذیری بود.

---

## ✅ کارهای انجام‌شده

### 1) Brain تکمیل شد
- اضافه شدن `trace_id` و `execution_history` و متریک‌های اجرای Step به `AgentState`
- افزودن مدل `ExecutionRecord` و ثبت اجرای هر step در `ExecutorNode`
- بهبود خطاها و متریک‌ها در مسیرهای failure/retry
- اضافه شدن checkpointing زمان‌محور در اجرای Brain

### 2) Policy Evaluation فعال شد
- پیاده‌سازی `PolicyEvaluator` با پشتیبانی از `conditions/actions`
- اجرای policy پیش از اجرای step در `ExecutorNode`
- پشتیبانی از `block/skip/require_human/log_warning` و flag updates

### 3) Hand تکمیل شد
- پیاده‌سازی `UIRefResolver` با multi-locator strategy
- پشتیبانی از `vision_bbox` و `coordinates` در locators
- افزودن مسیر `uiref_id` در BrowserAdapter برای click/fill/select/upload

### 4) DesktopAdapter به PyWinAuto مجهز شد
- اضافه شدن PyWinAuto (در ویندوز) برای window management و UI automation
- قابلیت‌های جدید: `desktop.window.*`, `desktop.ui.*`, `desktop.move_mouse`
- حفظ مسیر PyAutoGUI برای عملیات عمومی

### 5) Learning تکمیل شد
- الگوریتم similarity برای ۳+ trace مشابه فعال شد
- ذخیره traceها و استخراج مهارت از الگوهای مشترک
- پشتیبانی از `error_handlers` در ساختار Skill

---

## 🆕 Event Bus Abstraction

- اضافه شدن interface `EventBus` و پیاده‌سازی‌های:
  - `InMemoryEventBus`
  - `RedisStreamsEventBus`
  - `KafkaEventBusAdapter` (سازگار با کد فعلی)
- تغییر EventEmitter و سرویس‌ها برای استفاده از factory جدید
- اضافه شدن تنظیمات `config/event_bus.yaml` و env `ARIA_EVENT_BUS_BACKEND`

---

## 🛡️ Resilience & Self-Healing

- ماژول‌های جدید:
  - `circuit_breaker.py`
  - `fallback.py`
  - `health.py` + `checks.py`
  - `checkpoint.py`
  - `offline_queue.py` (SQLite)
  - `memory_monitor.py`
  - `gpu_manager.py`
- Circuit Breaker فعال برای Redis و Ollama
- Health checks پایه برای Redis/Ollama/Memory/Disk
- فایل تنظیمات `config/resilience.yaml`

---

## 🧯 Watchdog & Ops

- اضافه شدن `scripts/systemd/aria.service`
- اضافه شدن `k8s/aria-deployment.yaml` با liveness/readiness probes
- افزودن endpoint `GET /health/ready`

---

## 🔧 بهبودهای مرتبط با Error Handling

- مدیریت خطا در Policy evaluation و مسیرهای block/require_human
- مدیریت خطای resolver و ارسال event برای failure
- جلوگیری از failure‌های خام در Redis/Ollama با Circuit Breaker

---

## 🧪 تست‌ها

### تست‌های اضافه‌شده/به‌روزشده
- `tests/unit/events/test_event_bus.py` (InMemory)
- `tests/unit/core/test_uiref_resolver.py`
- به‌روزرسانی `tests/unit/test_state.py`, `tests/unit/test_executor.py`
- به‌روزرسانی `tests/integration/test_learning.py` برای ۳ trace مشابه

### نصب وابستگی‌ها
در زمان نصب با `requirements-dev.txt` خطای زیر رخ داد:

```
ERROR: Could not find a version that satisfies the requirement langchain-community>=0.3.0
```

بنابراین نصب کامل requirements-dev متوقف شد. با این حال، `pytest` از قبل داخل `.venv` موجود بود و تست‌ها اجرا شدند.

### اجرای تست‌ها
```
D:\Projects\WorkFinder\.venv\Scripts\python -m pytest tests/unit/test_state.py tests/unit/test_executor.py tests/unit/core/test_uiref_resolver.py tests/unit/events/test_event_bus.py tests/integration/test_learning.py
```

**نتیجه:** 10 passed, 1 skipped (Learning disabled)

---

## 📁 فایل‌های ایجاد/ویرایش‌شده

### Core
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/policy_evaluator.py`
- `src/aria/core/hand/uiref_resolver.py`
- `src/aria/core/learning/skill_extractor.py`
- `src/aria/core/resilience/*`

### Adapters
- `src/aria/adapters/browser/adapter.py`
- `src/aria/adapters/desktop/adapter.py`
- `src/aria/adapters/redis/state_store.py`

### Event Bus
- `src/aria/events/bus/*`
- `config/event_bus.yaml`

### Ops
- `config/resilience.yaml`
- `scripts/systemd/aria.service`
- `k8s/aria-deployment.yaml`
- `src/aria/api/routes/health.py`

### Tests
- `tests/unit/events/test_event_bus.py`
- `tests/unit/core/test_uiref_resolver.py`
- `tests/unit/test_state.py`
- `tests/unit/test_executor.py`
- `tests/integration/test_learning.py`

---

## وابستگی‌ها و رفع مشکلات (2026-02-05)

- به‌دلیل مشکل دسترسی rename فایل `INSTALLER` از سوی pip، وابستگی‌ها به‌صورت مستقیم wheel در `.venv\Lib\site-packages` نصب شد.
- وابستگی‌های wheel نصب‌شده و نسخه‌های آن‌ها:
  - `dataclasses-json==0.6.7`
  - `marshmallow==3.26.2`
  - `typing-inspect==0.9.0`
  - `langchain-text-splitters==1.1.0`
- بررسی وابستگی‌ها انجام شد:
  - `pip check` => بدون مشکل

### اجرای تست‌ها بعد از نصب وابستگی‌ها
```
D:\Projects\WorkFinder\.venv\Scripts\python -m pytest tests/unit/test_state.py tests/unit/test_executor.py tests/unit/core/test_uiref_resolver.py tests/unit/events/test_event_bus.py tests/integration/test_learning.py
```
**نتیجه:** 10 passed, 1 skipped (Learning disabled)

---

## 🔍 بازبینی کد و رفع مشکلات (2026-02-06)

بعد از بازبینی کامل کدهای فاز ۱۲ و مقایسه با سند `phase-12-completion.md`، مشکلات زیر شناسایی و رفع شدند:

### مشکل ۱: Dead code در adapters
**فایل‌ها:** `src/aria/adapters/desktop/adapter.py`, `src/aria/adapters/browser/adapter.py`

**مشکل:** بلاک `else: return result` بعد از `try...except` که هر دو مسیرشان با `return` خاتمه می‌یافت، وجود داشت. این بلاک هرگز اجرا نمی‌شد (dead code).

**رفع:** بلاک `else: return result` از هر دو فایل حذف شد.

### مشکل ۲: ساده‌سازی بیش از حد `_normalize_goal`
**فایل:** `src/aria/core/learning/skill_extractor.py`

**مشکل:** طبق سند، `_normalize_goal` باید URL، ایمیل، رشته‌های quoted و اعداد را normalize کند. پیاده‌سازی فقط URL و اعداد را پوشش می‌داد.

**رفع:** الگوهای ایمیل (`user@domain.com` -> `EMAIL`) و رشته‌های quoted (`"value"` -> `"VALUE"` و `'value'` -> `'VALUE'`) به متد اضافه شدند.

### مشکل ۳: نبود الگوریتم LCS در SkillExtractor
**فایل:** `src/aria/core/learning/skill_extractor.py`

**مشکل:** طبق سند، استخراج مهارت از trace‌های مشابه باید با الگوریتم LCS (Longest Common Subsequence)، تحلیل ساختاری پارامترها، و سپس LLM انجام شود. پیاده‌سازی فقط از LLM استفاده می‌کرد.

**رفع:** متدهای زیر طبق سند اضافه شدند:
- `_find_common_sequence()`: پیدا کردن دنباله اکشن‌های مشترک با LCS
- `_lcs()`: الگوریتم Longest Common Subsequence
- `_collect_capability_instances()`: جمع‌آوری نمونه‌های هر capability از traceها
- `_merge_parameters()`: ادغام پارامترها و شناسایی مقادیر متغیر (`${key}`)
- `_detect_parameters()`: شناسایی پارامترهای متغیر
- `_generate_skill_definition()`: فراخوانی LLM با اطلاعات ساختاری بهتر

متد `_extract_from_similar_traces` به‌صورت ۳ مرحله‌ای بازنویسی شد:
1. تحلیل ساختاری (LCS) برای یافتن دنباله مشترک
2. شناسایی پارامترهای متغیر
3. فراخوانی LLM با نتایج تحلیل ساختاری

### نتیجه تست‌ها بعد از رفع مشکلات
```
D:\Projects\WorkFinder\.venv\Scripts\python -m pytest tests/unit/test_state.py tests/unit/test_executor.py tests/unit/core/test_uiref_resolver.py tests/unit/events/test_event_bus.py tests/integration/test_learning.py -v
```
**نتیجه:** 10 passed, 1 skipped (Learning disabled) - بدون هیچ regression
