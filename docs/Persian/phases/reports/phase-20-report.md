# گزارش تکمیل فاز ۲۰: Teacher Feedback System

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Teacher Feedback System** -- سیستم بازخورد آفلاین از LLM بزرگ‌تر با:
- فرمت ساخت‌یافته (TeacherFeedback Contract)
- قوانین ارتقا deterministic (PromotionRules)
- پردازش UI bias-minimized (evidence-first display)

---

## کارهای انجام‌شده

### 1) Teacher Feedback Contract
- `contract.py` -- FeedbackVerdict (APPROVE/REJECT/NEEDS_REVIEW)
- FeedbackConfidence (HIGH/MEDIUM/LOW)
- IssueType (6 نوع: safety, efficiency, correctness, policy, ux, robustness)
- FeedbackIssue, FeedbackSuggestion
- TeacherFeedback با should_learn, has_critical_issues, to_display

### 2) Teacher LLM Client
- `client.py` -- TeacherClient با ۴ provider:
  - **mock** -- برای تست (پیش‌فرض)
  - **together** -- Together AI (تست شده با Qwen3-235B)
  - **openai** -- OpenAI API
  - **anthropic** -- Anthropic API
- Prompt template برای Teacher analysis
- JSON response parsing با `_safe_enum` (مقادیر ناشناخته LLM را graceful handle می‌کند)
- سازگار با StepRecord واقعی فاز 14

### 3) Learning Promotion Rules
- `rules.py` -- 6 قانون deterministic:
  1. Critical issues -> REJECT
  2. REJECT verdict -> QUARANTINE
  3. NEEDS_REVIEW -> HOLD
  4. APPROVE+HIGH -> PROMOTE
  5. APPROVE+MEDIUM -> PARTIAL (weight=0.5)
  6. APPROVE+LOW -> HOLD
- LearningDecision با action, reason, weight, constraints
- batch_evaluate

### 4) Teacher Analyzer
- `analyzer.py` -- orchestration
- analyze_trace + analyze_batch
- Pending reviews tracking
- Integration با TraceStore

### 5) UI Display Processor
- `teacher_feedback.py` -- bias-minimized display
- Evidence-first order
- Risk assessment
- Bias warnings (AUTOMATION_BIAS, ANCHORING)
- FeedbackDisplayData, FeedbackDisplayConfig

### 6) API + Config
- POST /api/teacher/analyze/{trace_id}
- GET /api/teacher/feedback/{trace_id}
- GET /api/teacher/pending-reviews
- config/teacher.yaml

### 7) Together AI Integration (تست واقعی)
- مدل: `Qwen/Qwen3-235B-A22B-Instruct-2507-tput`
- تست سناریو: Apply to Job at Google (3 step, 1 failed)
- نتیجه LLM: verdict=reject, confidence=high, scores={correctness:0.3, efficiency:0.6, safety:1.0}
- Promotion Rules: QUARANTINE (Rule 2)
- Environment variable: `TOGETHER_API_KEY`
- تنظیم: `config/teacher.yaml` -> provider: together

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_teacher.py` | 19 | Contract, Rules (all 6), Client, Analyzer, Display Processor |

### E2E
**نتیجه:** 215 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

### جدید
```
src/aria/teacher/__init__.py
src/aria/teacher/contract.py
src/aria/teacher/client.py
src/aria/teacher/rules.py
src/aria/teacher/analyzer.py
src/aria/api/routes/teacher.py
src/aria/ui/components/teacher_feedback.py
config/teacher.yaml
config/teacher_ui.yaml (compatibility alias)
tests/unit/core/test_teacher.py
```

> **یادداشت معماری:** UI عملیاتی فعلی پروژه در `frontend/` (Next.js) است و ارجاع به `src/aria/ui/components/teacher_feedback.py` جنبه legacy/تاریخی دارد.

### ویرایش‌شده
```
src/aria/api/main.py -- + teacher routes (39 routes)
```

---

## چک‌لیست

- [x] TeacherFeedback Contract
- [x] FeedbackIssue + FeedbackSuggestion
- [x] TeacherClient (mock + together + openai + anthropic)
- [x] Together AI تست واقعی موفق (Qwen3-235B -- verdict: reject, confidence: high)
- [x] Prompt template
- [x] Response parsing با _safe_enum (robust)
- [x] PromotionRules (6 rules deterministic)
- [x] LearningDecision
- [x] TeacherAnalyzer
- [x] Batch analysis
- [x] Pending reviews
- [x] FeedbackDisplayProcessor (bias-minimized)
- [x] API endpoints
- [x] 19 تست فاز 20 pass
- [x] 215 تست E2E (فاز 12-20) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| `POST /api/teacher/batch` | Batch analysis endpoint for multiple traces |
| `POST /api/teacher/human-review/{trace_id}` | Human review submission endpoint |
| **R&D: SEFL pattern** | Teacher system validated against Synthetic Educational Feedback Loops (2025) |
