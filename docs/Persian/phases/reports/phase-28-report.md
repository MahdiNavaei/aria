# گزارش فاز ۲۸: Matching Enhancement (تکمیل سیستم امتیازدهی و تصمیم‌گیری)

> **تاریخ:** 2026-02-07  
> **وضعیت:** تکمیل شد

---

## خلاصه فاز

در این فاز، مسیر کامل Matching شامل **Hard Filters**، **Overlap Scoring**، **LLM Justification**، **Calibration** و **Job Ranking** به‌صورت یکپارچه پیاده‌سازی شد تا تصمیم نهایی `apply/review/skip` با شواهد قابل‌ردیابی تولید شود.

---

## کارهای انجام‌شده

### 1) Matching Schemas
- تعریف مدل‌های اصلی در `src/aria/core/matching/schema.py`
- شامل `JDExtraction`، `MatchEvidence`، `MatchResult`، `OverlapScores` و `LLMJustification`

### 2) Hard Filters
- پیاده‌سازی فیلترهای قطعی در `src/aria/core/matching/hard_filters.py`
- پشتیبانی از فعال/غیرفعال‌سازی قوانین از کانفیگ

### 3) Overlap Scoring
- امتیازدهی مهارت/تجربه/دامنه در `src/aria/core/matching/overlap_scoring.py`
- وزن‌ها از `config/matching.yaml` بارگذاری می‌شوند

### 4) LLM Justification
- تولید توضیح تصمیم در `src/aria/core/matching/llm_justification.py`
- خروجی ساختاریافته JSON با confidence و red/green flags

### 5) Matcher Pipeline
- یکپارچه‌سازی کامل در `src/aria/core/matching/matcher.py`
- ثبت evidence برای traceability در Artifact Store

### 6) Cover Letter و Ranking
- تولید کاورلتر مبتنی بر JD و پروفایل در `src/aria/core/matching/cover_letter.py`
- رتبه‌بندی فرصت‌ها در `src/aria/core/matching/job_ranker.py`

### 7) Calibration
- کالیبراسیون آستانه‌ها بر اساس Outcomes در `src/aria/core/matching/calibration.py`

---

## تست‌ها

### فایل‌های تست
- `tests/unit/matching/test_hard_filters.py`
- `tests/unit/matching/test_overlap_scoring.py`
- `tests/unit/matching/test_matcher.py`
- `tests/integration/test_full_matching.py`

### نتیجه
- سناریوهای اصلی و edge-caseهای فاز ۲۸ پاس شدند.

---

## فایل‌های مرتبط

### Core Matching
- `src/aria/core/matching/schema.py`
- `src/aria/core/matching/hard_filters.py`
- `src/aria/core/matching/overlap_scoring.py`
- `src/aria/core/matching/llm_justification.py`
- `src/aria/core/matching/matcher.py`
- `src/aria/core/matching/calibration.py`
- `src/aria/core/matching/cover_letter.py`
- `src/aria/core/matching/job_ranker.py`

### Config
- `config/matching.yaml`
- `src/aria/config/matching.py`

### Adapter
- `src/aria/adapters/ml/adapter.py`

---

## یادداشت

این نسخه جایگزین فایل قبلی با encoding خراب شده است و با UTF-8 بازنویسی شده تا مرجع فاز ۲۸ خوانا و قابل استناد باشد.
