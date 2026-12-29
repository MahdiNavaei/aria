# گزارش فاز ۳۱: Brain↔Hand Contract + Windows Reliability

> تاریخ: 2026-02-08
> وضعیت: تکمیل شده

---

## ✅ کارهای انجام‌شده

### 1) Contract Schema بین Brain و Hand
- قرارداد اجرایی پیاده‌سازی شد:
  - `src/aria/core/schemas/execution.py`
  - `CapabilityCall`, `ExecutionResult`, `ExecutionError`, `Observation`
- فیلدهای Trust/ETAC/Windows context در schema وجود دارند.

### 2) Windows Reliability
- ماژول reliability برای ویندوز تکمیل شد:
  - `src/aria/core/hand/windows/uiref_resolver.py`
  - `src/aria/core/hand/windows/action_executor.py`
  - `src/aria/core/hand/windows/state_manager.py`
  - `src/aria/core/hand/windows/reliability.py`
- guard ویندوز با Trust و Failure Analyzer یکپارچه است.
- کانفیگ reliability اضافه شد:
  - `config/windows_reliability.yaml`

### 3) HandExecutor (مسیر اجرایی واقعی)
- اجرانده مرکزی جدید اضافه شد:
  - `src/aria/core/hand/executor.py`
- قابلیت‌ها:
  - idempotency key و cache نتیجه
  - trust check قبل از اجرا
  - Why-NOT integration برای خطاها/blocked
  - اتصال به Windows reliability guard برای capabilityهای desktop
  - emission رویداد شروع/پایان اجرا
- `ExecutorNode` به HandExecutor متصل شد:
  - `src/aria/core/brain/nodes/executor.py`

### 4) LLM Optimization
- مسیرهای optimization اضافه شد:
  - `src/aria/core/llm/router.py`
  - `src/aria/core/llm/speculative.py`
  - `src/aria/core/llm/cache.py`
- exportها در `src/aria/core/llm/__init__.py` تکمیل شد.
- Planner و Reasoner به LLMRouter متصل شدند:
  - `src/aria/core/brain/nodes/planner.py`
  - `src/aria/core/brain/nodes/reasoner.py`
- کانفیگ optimization اضافه شد:
  - `config/llm_optimization.yaml`

---

## ❌ کارهای انجام‌نشده
- speculative decoding در این فاز به شکل backend-agnostic و ایمن پیاده شد (interface-ready).
- پیاده‌سازی token-level واقعی وابسته به backendهایی است که logprob/token-acceptance API کامل می‌دهند.

---

## 🐛 مشکلات و خطاها
- در یک مرحله تست، به دلیل تغییر مسیر ExecutorNode، تست‌های legacy انتظار `get_hand` داشتند.
- رفع شد با حفظ سازگاری backward در ExecutorNode.
- یک خطای ETAC import (`get_etac_router`) هم اصلاح شد و به `get_router` تغییر یافت.

---

## 📦 پکیج‌های نصب‌شده
- پکیج جدیدی اضافه نشد.

---

## 🔧 فایل‌های Config
- `config/windows_reliability.yaml`
- `config/llm_optimization.yaml`

---

## 🧪 تست‌ها

### تست‌های هدفمند فاز ۳۱
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_hand_executor.py tests\unit\core\test_llm_router.py tests\unit\test_executor.py
```
- نتیجه: پاس

### رگرسیون کامل واحد
```bash
.venv\Scripts\python.exe -m pytest tests\unit
```
- نتیجه: `630 passed`

---

## 🔬 R&D (Open Source)
- pywinauto (الگوهای Windows UI automation reliability):
  - https://pywinauto.readthedocs.io/en/latest/getting_started.html
- vLLM (speculative decoding concepts):
  - https://docs.vllm.ai/en/latest/features/spec_decode.html

### اعمال R&D در کد
- strategyهای fallback/retry/validation برای UIRef در ویندوز تثبیت شد.
- ساختار speculative/caching طوری طراحی شد که با backendهای قوی‌تر قابل ارتقا باشد.

---

## 📊 وضعیت نهایی
- [x] Contract Brain↔Hand تکمیل
- [x] Windows reliability تکمیل
- [x] HandExecutor در مسیر واقعی اجرا اعمال شد
- [x] LLM routing/cache/speculative پایه اضافه شد
- [x] تست‌ها پاس

---

## 🔄 به‌روزرسانی (2026-02-09) - Advanced LLM Routing

### تغییرات انجام‌شده
- Router از حالت صرفاً complexity-based به حالت `task + language aware` ارتقا یافت:
  - `src/aria/core/llm/router.py`
  - تشخیص نوع کار: `coding`, `math_logic`, `planning`, `vision`, `audio`, `classification`, `extraction`, `general`
  - تشخیص زبان: `fa/en/mixed`
  - انتخاب role پویا: `BRAIN`, `BRAIN_PERSIAN`, `BRAIN_PERSIAN_REASONING`, `CODER`, `EYE`, `AUDIO`, `ML`
  - fallback چندمدلی از `config/llm.yaml`

### تغییرات تست
- تست‌های Router گسترش یافت:
  - `tests/unit/core/test_llm_router.py`
  - سناریوهای جدید برای فارسی-ریاضی و code-routing اضافه شد.

### نتیجه تست
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_llm_router.py tests\unit\test_ollama_client_fallback.py tests\unit\core\test_health_checks.py -q
```
- نتیجه: `8 passed`
