# گزارش تکمیل فاز ۱۸: Deterministic Replay

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Deterministic Replay Engine** برای:
- اجرای مجدد دقیق trace ها (debugging)
- Counterfactual analysis ("اگر X بود چه می‌شد؟")
- Step filtering و mocking external sources
- تمام مدل‌ها سازگار با StepRecord واقعی فاز ۱۴

---

## کارهای انجام‌شده

### 1) Replay Configuration
- `config.py` -- ReplayMode (EXACT/TOLERANT/COUNTERFACTUAL)
- StepFilter, CounterfactualConfig, MockConfig, ComparisonConfig
- ReplayConfiguration ترکیب تمام تنظیمات

### 2) Replay Result
- `result.py` -- ReplayStatus, DivergenceType, DivergenceInfo
- ReplayStepResult, CounterfactualResult
- ReplayResult با success/match_rate/to_summary

### 3) Mocker
- `mocker.py` -- MockedLLM, MockedUI, MockedClock, MockedRandom
- ReplayMocker با async context manager
- سازگار با StepRecord.input.observation واقعی

### 4) Replay Engine
- `engine.py` -- ReplayEngine با replay() و replay_with_config()
- Step filtering (start/end/skip)
- Action comparison با tolerance config
- Counterfactual execution

### 5) API
- `replay.py` -- POST /replay, GET /replay/{trace_id}
- main.py به‌روزرسانی شد (33 route)

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_replay.py` | 17 | Config, Result, Mocker, Engine, Counterfactual |

### E2E
**نتیجه:** 179 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

### جدید
```
src/aria/replay/__init__.py
src/aria/replay/config.py
src/aria/replay/result.py
src/aria/replay/mocker.py
src/aria/replay/engine.py
src/aria/api/routes/replay.py
tests/unit/core/test_replay.py
```

### ویرایش‌شده
```
src/aria/api/main.py -- + replay routes (33 routes)
```

---

## چک‌لیست

- [x] ReplayConfiguration با mode و counterfactuals
- [x] ReplayResult با step results و divergence info
- [x] DivergenceInfo برای نقطه انحراف
- [x] ReplayMocker (LLM, UI, Clock, Random)
- [x] ReplayEngine با replay و replay_with_config
- [x] Step filtering
- [x] Counterfactual analysis
- [x] API endpoints
- [x] Integration با TraceStore
- [x] 17 تست فاز 18 pass
- [x] 179 تست E2E (فاز 12-18) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| `StepFilter.step_types` | Added field for filtering by capability type |
| `MockConfig.mock_network` | Added field for offline replay |
| `MockedRandom.choice()` | Added deterministic choice method |
| `__init__.py` exports | Added MockedLLM, MockedUI, MockedRandom |
| `POST /replay/{trace_id}/counterfactual` | Added dedicated counterfactual endpoint |
| **R&D: Fault Injection** | `replay_with_fault_injection()` with 4 fault types (timeout, error, wrong_result, partial) based on AgenTracer pattern |
