# گزارش تکمیل فاز ۱۹: Failure Taxonomy

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Failure Taxonomy** -- سیستم طبقه‌بندی خودکار، خوشه‌بندی، و تشخیص الگوی خطاها. تمام مدل‌ها با Phase 14 FailureRecord/FailureCluster سازگار شدند.

---

## کارهای انجام‌شده

### 1) FailureClassifier -- طبقه‌بندی rule-based
- تشخیص category از ۱۱ دسته با regex patterns
- تشخیص source از ۷ منبع (+ exact component match)
- تشخیص severity (CRITICAL/HIGH/MEDIUM/LOW)
- تولید signature با compute_signature()

### 2) FailureStore -- ذخیره با multi-index
- Index بر اساس signature, category, source, trace_id
- count_by_signature() برای clustering
- get_recent() با hours/limit
- Cleanup خودکار بر اساس retention و max_records

### 3) FailureClusterer -- خوشه‌بندی بر اساس signature
- cluster_recent() با hours/min_size
- ساخت FailureCluster از Phase 14 model
- Sort بر اساس failure_count

### 4) PatternDetector -- تشخیص ۴ نوع الگو
- SPIKE: افزایش ناگهانی (>3x avg)
- RECURRING: تکرار >=5 بار در >1 ساعت
- CASCADE: >=3 خطا در یک trace با دسته‌های مختلف
- COMPONENT_SPECIFIC: >=2 cluster در یک source

### 5) FailureAnalyzer -- integration
- record_failure() -- classify + store
- analyze() -- cluster + detect patterns + suggestions + health score
- FailureAnalysisReport با health_score و health_summary
- RootCauseSuggestion generation

### 6) API Endpoints
- GET /api/failures/analysis -- گزارش تحلیل
- GET /api/failures/clusters -- خوشه‌ها
- GET /api/failures/recent -- خطاهای اخیر

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_failures.py` | 17 | Classifier, Store, Clusterer, Patterns, Analyzer |

### E2E
**نتیجه:** 196 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

### جدید
```
src/aria/failures/__init__.py
src/aria/failures/classifier.py
src/aria/failures/store.py
src/aria/failures/clusterer.py
src/aria/failures/patterns.py
src/aria/failures/analyzer.py
src/aria/api/routes/failures.py
tests/unit/core/test_failures.py
```

### ویرایش‌شده
```
src/aria/api/main.py -- + failures routes (36 routes)
```

---

## چک‌لیست

- [x] FailureClassifier با category/severity/source
- [x] Signature generation (reuses Phase 14 compute_signature)
- [x] FailureStore با multi-index و filtering
- [x] FailureClusterer با signature-based clustering
- [x] PatternDetector با ۴ نوع pattern
- [x] FailureAnalyzer integration
- [x] FailureAnalysisReport با health score
- [x] RootCauseSuggestion
- [x] API endpoints
- [x] 17 تست فاز 19 pass
- [x] 196 تست E2E (فاز 12-19) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| `_detect_degradation()` | Sliding window comparison (older vs newer half) with rate increase detection |
| `_detect_time_based()` | Hour-of-day clustering to find temporal patterns |
| `POST /api/failures` | New endpoint to record failures via API |
| `GET /api/failures/{id}` | New endpoint for single failure detail |
| **R&D: AgentDebug pattern** | Degradation detection inspired by AgentDebug 24% accuracy improvement |
