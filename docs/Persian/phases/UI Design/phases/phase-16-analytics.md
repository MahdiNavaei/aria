---
title: "Phase 16: Analytics Page — Trace-inspired"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Metric definition، Breakdownهای ARIA، Trace-inspired analytics
---

# فاز ۱۶: Analytics Page — Trace-inspired

<div align="center">

**تعریف متریک · Breakdownهای ARIA · Top failures · Outliers**

الهام از Sentry / observability tools

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Analytics** (`/analytics`) با **Metric definition**، **Breakdownهای ضروری**، و **Trace-inspired** insights — نه فقط نمودار تزئینی.

---

## ۲. Metric Definition (برای هر نمودار/متریک)

| فیلد | مثال |
|------|------|
| **تعریف دقیق** | «تعداد Runهای موفق به‌ازای Runهای شروع‌شده» |
| **بازه زمانی** | 7d / 30d / 90d |
| **منبع داده** | `GET /api/analytics/funnel` |

**هدف:** جلوگیری از برداشت غلط داور/کاربر.

---

## ۳. Breakdownهای ضروری برای ARIA

| Breakdown | سوال |
|-----------|------|
| **Success rate by plugin** | LinkedIn vs Indeed |
| **Blocked rate by reason** | clarification / hitl / trust gate |
| **Avg time-to-resolve** | HITL و clarification |

این‌ها کیفیت agent را نشان می‌دهند.

---

## ۴. Trace-inspired Analytics (الهام Sentry)

| Insight | توضیح |
|---------|-------|
| **Top failure steps** | کدام step بیشتر fail می‌کند |
| **Most frequent blockers** | clarification / hitl / trust |
| **Outlier runs** | Runهای با duration خیلی طولانی |

از نمودارهای صرفاً تزئینی مفیدتر.

---

## ۵. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | Analytics Page | `app/analytics/page.tsx` |
| 2 | PeriodSelector | `molecules/period-selector.tsx` |
| 3 | MetricCardWithTooltip | با Definition, Window, Source |
| 4 | Charts | Funnel, Success, Learning + breakdowns |
| 5 | TopFailuresPanel | `organisms/top-failures-panel.tsx` |
| 6 | OutlierRunsPanel | `organisms/outlier-runs-panel.tsx` |
| 7 | LearningBreakdown | — |

---

## ۶. Charts + Panels

| المان | محتوا |
|-------|-------|
| Application Funnel | با tooltip تعریف |
| Success Rate Over Time | با breakdown by plugin |
| Blocked Rate by Reason | clarification / hitl / trust |
| Avg Time-to-Resolve | HITL, clarification |
| Top Failure Steps | لیست stepها با count |
| Outlier Runs | Runهای طولانی |
| Learning Progress | — |

---

## ۷. API

- `GET /api/analytics/`
- `GET /api/analytics/learning`
- `GET /api/analytics/funnel`
- `GET /api/analytics/breakdowns` (پیشنهادی)
- `GET /api/analytics/top-failures` (پیشنهادی)
- `GET /api/analytics/outliers` (پیشنهادی)

---

## ۸. Performance

- Lazy-load برای Recharts
- LCP < 1.5s

---

## ۹. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | هر متریک با tooltip (تعریف، بازه، منبع) | Manual |
| 2 | Success by plugin | Manual |
| 3 | Blocked by reason | Manual |
| 4 | Top failure steps | Manual |
| 5 | Outlier runs | Manual |
| 6 | Period تغییر می‌دهد داده | Manual |

---

*مرجع: [phase-00 بخش ۴.۵](../phase-00-ui-redesign.md#۴۵-analytics-analytics)*
