# گزارش تکمیل فاز ۲۶: Outcome Tracking (پیگیری نتایج)

> **تاریخ:** 2026-02-07  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-07

---

## خلاصه فاز

پیاده‌سازی سیستم کامل پیگیری نتایج اپلای‌ها از لحظه apply تا interview/offer/reject:
- **10 ماژول بک‌اند** در `src/aria/core/outcomes/`
- **8 API endpoint** جدید
- **BI Analytics Engine** با funnel، ROI، trends، insights
- **ML Success Prediction** با fallback به rule-based
- **Market Salary Data** با 10+ نقش و skill premium
- **89 unit test + 18 integration test**

---

## کارهای انجام‌شده

### 1) ApplicationOutcome Schema (`schema.py`)
- `OutcomeStatus` enum با 11 وضعیت + `is_success()`, `is_terminal()`, `is_interview()`, `is_offer()`
- `StatusSource` enum (manual, email_parse, calendar, inferred, api)
- `StatusHistoryEntry`, `MatchingDataSnapshot`, `TimelineData`, `FeedbackData`
- `ApplicationOutcome` مدل کامل با `update_status()` + timeline auto-update
- `create_outcome()` factory function
- پشتیبانی از platform field برای ROI تفکیکی

### 2) OutcomeTracker (`tracker.py`)
- JSON file persistence در `data/outcomes/`
- Index دوگانه: outcome_id -> filename + application_id -> outcome_id (O(1) lookup)
- CRUD کامل: create, get, get_by_application, update, update_feedback, delete
- Query: list_all, list_by_status, list_by_date_range, list_by_company, list_pending, list_successful
- Maintenance: `check_no_reply()` auto-transition بعد از 30 روز
- `get_stats()` با success_rate

### 3) OutcomeAnalyzer (`analyzer.py`)
- `FunnelMetrics`: total -> response -> interview -> offer -> acceptance
- `analyze_score_effectiveness()`: تحلیل 4 bucket امتیازی
- `recommend_threshold()`: پیشنهاد threshold calibration با confidence score
- `analyze_feature_importance()`: کدام feature بیشتر success را predict میکند
- `compare_periods()`: مقایسه دوره‌ای

### 4) Email Parser (`email_parser.py`)
- Multi-signal confidence scoring (keyword + sender domain)
- 6 دسته keyword: offer > onsite > technical > phone > generic interview > rejection
- `IMAPEmailClient` برای اتصال IMAP
- `check_emails_for_outcomes()` async function
- Confidence threshold 0.7 برای auto-update

### 5) Reports Generator (`reports.py`)
- Weekly report با مقایسه هفته قبل
- Monthly report با weekly breakdown
- فرمت‌ها: text, JSON, HTML
- `save_report()` با ذخیره فایل

### 6) BI Analytics Engine (`bi_analytics.py`)
- `BIAnalytics` با industry benchmarks قابل تنظیم
- `calculate_funnel()` با 5 مرحله: applied -> responded -> interviewed -> offered -> accepted
- `calculate_roi()`: time investment, efficiency, time_saved_vs_manual
- `detect_trends()`: week-over-week trend detection (UP/DOWN/STABLE)
- `generate_insights()`: 5 نوع insight (low response, strong interview, high volume, time savings, declining trends)
- `get_platform_roi()`: ROI تفکیکی بر اساس platform
- `get_dashboard()`: همه data در یک call

### 7) Outcome Taxonomy (`taxonomy.py`)
- 4-layer model: Action -> Output -> Outcome -> Impact
- `OutcomeTaxonomyTracker` با record_action/output/outcome/impact
- `get_value_summary()`: خلاصه ارزش ایجاد شده
- `get_attribution_chain()`: زنجیره اسناد از impact به action

### 8) Value Narratives (`narratives.py`)
- `NarrativeGenerator` با متن فارسی
- 4 بخش: چه کارهایی انجام شد، چه چیزی تغییر کرد، چه یاد گرفته شد، قدم‌های بعدی
- دوره‌های session, daily, weekly, monthly
- خلاصه یک‌خطی فارسی

### 9) Success Prediction (`prediction.py`)
- `PredictionFeatures` با 11 feature + `to_array()` برای ML
- `SuccessPredictionModel` با GradientBoosting (fallback sklearn)
- train() با cross-validation, predict(), save_model(), load_model()
- Rule-based fallback وقتی data کافی نیست (<100 sample)
- توضیحات فارسی: "احتمال مصاحبه: X%. قویاً توصیه. عوامل: ..."

### 10) Market Salary Data (`salary.py`)
- `LocalSalaryProvider` با 10 نقش + 15 skill premium
- نقش‌ها: software engineer, data scientist, product manager, devops, data engineer, ux designer, qa, project manager, security engineer, mobile developer
- `SalaryService.evaluate_offer()`: تحلیل market position (WELL_BELOW تا WELL_ABOVE)
- `suggest_target()`: پیشنهاد range مذاکره
- Experience/location/company-size multipliers
- `get_negotiation_tips()`: نکات مذاکره

### 11) API Endpoints
- `POST /api/outcomes` -- ایجاد outcome
- `GET /api/outcomes` -- لیست با فیلتر status/company
- `GET /api/outcomes/stats` -- آمار
- `GET /api/outcomes/funnel` -- funnel metrics
- `GET /api/outcomes/report/weekly` و `/monthly`
- `PATCH /api/outcomes/{id}/status` و `/feedback`
- `DELETE /api/outcomes/{id}`
- `GET /api/analytics/funnel`, `/roi`, `/trends`, `/insights`, `/platform-roi`, `/dashboard`

### 12) Frontend UI
- `use-outcomes.ts` hook با TanStack Query (7 hook)
- بخش Application Funnel در Analytics (5-stage visual)
- بخش Actionable Insights با severity color-coding
- `apiPatch` و `apiDelete` به API client اضافه شد

---

## Config

| فایل | محتوا |
|------|-------|
| `config/outcome_tracking.yaml` | storage, email, calendar, calibration, reports |
| `config/analytics.yaml` | benchmarks, insights, prediction, salary, narratives |

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_schema.py` | 18 | OutcomeStatus, create_outcome, update_status, timeline |
| `test_tracker.py` | 16 | CRUD, queries, no_reply, persistence |
| `test_analyzer.py` | 9 | funnel, score, calibration, features, compare |
| `test_reports.py` | 7 | weekly/monthly text/JSON, save |
| `test_analytics.py` | 10 | BI funnel, ROI, trends, insights, platform, dashboard |
| `test_taxonomy.py` | 8 | 4-layer record, value summary, attribution chain |
| `test_prediction.py` | 8 | rule-based, features, competition, training, explanation |
| `test_salary.py` | 13 | provider, range, position, premiums, negotiation |
| **integration** `test_outcomes_api.py` | 18 | CRUD API, stats, reports, funnel, BI endpoints |

**مجموع: 107 تست جدید**

---

## R&D پروژه‌های متن‌باز استفاده‌شده

| پروژه | کاربرد |
|-------|--------|
| smijal/Job_Application_Tracker | الگوی email parsing و status detection |
| CapsuleCatt/job-application-tracker | الگوی confidence scoring چندسیگناله |
| abhijitxy/Orbyt | الگوی CLI commands |
| animeshgoyal9/Predicting-Apply-rate | تایید رویکرد GradientBoosting |
| Levels.fyi API | منبع آینده salary data |

---

## نتیجه تست سرتاسری

```
598 passed, 12 skipped, 0 failed (before this phase)
  ↓
681 passed, 12 skipped, 0 failed (after phase 26 + 27)
```

Frontend build: موفق -- 9 صفحه بدون خطا
