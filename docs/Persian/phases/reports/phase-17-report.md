# گزارش تکمیل فاز ۱۷: Why NOT? Inspector

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Why NOT? Inspector** -- سیستم توضیح ساخت‌یافته که بدون LLM دلایل عدم اجرای هر action را مشخص می‌کند. اطلاعات را از ETAC، Trust Envelope و Safety Gate جمع‌آوری کرده و پیشنهادات عملیاتی ارائه می‌دهد.

---

## کارهای انجام‌شده

### 1) Response Schema
- `response.py` -- `ReasonType` (12 دسته)، `Severity` (INFO/WARNING/ERROR/CRITICAL)
- `NotReason` -- دلیل واحد با type/severity/message/component
- `Suggestion` -- پیشنهاد عملیاتی با priority و auto_applicable
- `WhyNotResponse` -- پاسخ کامل با add_reason (severity ordering)، generate_summary، to_display_dict

### 2) Inspector Core
- `inspector.py` -- `WhyNotInspector` با جمع‌آوری از 4 منبع:
  1. **ETAC Records** -- routing rejections از ActivationRecordStore
  2. **Trust Envelope** -- blocked capabilities و human-required
  3. **Safety Gate** -- الگوهای blocked (payment, delete, destructive)
  4. **Skill availability** -- placeholder برای فازهای بعدی
- `_generate_suggestions()` -- پیشنهاد بر اساس reason type
- `inspect_trace()` -- بررسی batch تمام blocked actions یک trace

### 3) API Endpoints
- `GET /api/why-not/{action}` -- توضیح عدم اجرای یک action
- `GET /api/why-not/trace/{trace_id}` -- توضیح تمام blocked actions یک trace
- به‌روزرسانی `main.py` برای include inspector router

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_inspector.py` | 16 | NotReason, WhyNotResponse, severity ordering, summary, suggestions, Inspector با trust/safety/etac |

### E2E تمام فازها
```
.venv\Scripts\python -W error::DeprecationWarning -m pytest [all tests] --tb=short
```
**نتیجه:** 162 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌های ایجاد/ویرایش‌شده

### جدید
```
src/aria/inspector/__init__.py
src/aria/inspector/response.py
src/aria/inspector/inspector.py
src/aria/api/routes/inspector.py
tests/unit/core/test_inspector.py
```

### ویرایش‌شده
```
src/aria/api/main.py -- + inspector route (31 routes total)
```

---

## چک‌لیست

- [x] WhyNotResponse schema با reasons و suggestions
- [x] NotReason با ReasonType و Severity
- [x] Suggestion برای actionable recommendations
- [x] WhyNotInspector جمع‌آوری reasons از همه sources
- [x] Integration با ETAC records
- [x] Integration با Trust Envelope
- [x] Integration با Safety Gate
- [x] Suggestion generation بر اساس reason type
- [x] API endpoint /why-not/{action}
- [x] API endpoint /why-not/trace/{trace_id}
- [x] 16 تست فاز 17 pass
- [x] 162 تست E2E (فاز 12-17) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Severity | Details |
|-----|----------|---------|
| **_collect_skill_reasons()** | HIGH | New method querying ArtifactStore for missing/quarantined/low-success skills |
| **intent_id pass** | LOW | Now passed to `_collect_etac_reasons()` for complete ETAC record lookup |

**R&D Notes:** APAAI Protocol (2025) Action-Policy-Evidence pattern validates our ToolActivationRecord -> WhyNotResponse audit trail design.
