---
title: "Phase 21: i18n & RTL"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-19"]
enables: []
type: implementation-phase
changelog:
  - v1.1: LTR Islands رسمی، ICU message rules، RTL QA checklist
---

# فاز ۲۱: i18n & RTL

<div align="center">

**LTR Islands · ICU Messages · RTL QA Checklist**

در UIهای ops خیلی دردسر می‌شوند — از اول درست

</div>

---

## ۱. هدف فاز

پیاده‌سازی **i18n** و **RTL** با **LTR Islands** رسمی، **ICU message rules**، و **RTL QA checklist** — تا آخر پروژه RTL نیمه‌کاره دیده نشود.

---

## ۲. LTR Islands (رسمی)

| الزام | توضیح |
|-------|-------|
| **محتوا** | runId, traceId, url, selector — همیشه LTR |
| **Component** | `<Ltr>` wrapper برای هر چیز code-like |
| **اجباری در** | Inspector, Timeline, Artifacts, Chat |

---

## ۳. ICU Message Rules

| قاعده | توضیح |
|-------|-------|
| **Pluralization** | با ICU format |
| **Numbers** | با formatter |
| **Date formatting** | با next-intl |
| **هدف** | جلوی ترجمه‌های ناهمخوان |

next-intl از ICU messages پشتیبانی می‌کند.

---

## ۴. RTL QA Checklist (مخصوص ARIA)

| # | مورد | بررسی |
|---|------|-------|
| 1 | Timeline connectors | جهت خط اتصال |
| 2 | Chat alignment | پیام‌ها در سمت درست |
| 3 | Chevron/Arrow mirror | آیکون‌های جهت‌دار |
| 4 | Truncation فارسی/انگلیسی | ellipsis درست |
| 5 | LTR Islands | runId, traceId, url, selector |
| 6 | Progress bar | LTR |
| 7 | اعداد در کارت‌ها | LTR |

---

## ۵. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | next-intl setup | `app/layout.tsx` |
| 2 | messages | `messages/en.json`, `fa.json` با ICU |
| 3 | Ltr component | `components/ltr.tsx` |
| 4 | RTL | `dir="rtl"` برای fa |
| 5 | Vazirmatn | font load |
| 6 | toPersianNumber | util |
| 7 | تقویم جلالی | date-fns-jalali |
| 8 | RTL QA checklist | این سند |

---

## ۶. Ltr Component Usage

```tsx
<Ltr>{runId}</Ltr>
<Ltr>{traceId}</Ltr>
<Ltr>{url}</Ltr>
<Ltr>{selector}</Ltr>
```

اجباری در: Inspector, Timeline, Artifacts, Chat (برای IDها و code).

---

## ۷. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | زبان از Settings تغییر می‌کند | Manual |
| 2 | RTL برای fa | Manual |
| 3 | Ltr در Inspector/Timeline/Artifacts/Chat | Manual |
| 4 | ICU pluralization/numbers | Manual |
| 5 | RTL QA checklist ۷/۷ | Manual |

---

*مرجع: [phase-00 بخش ۷ و ۸.۵](../phase-00-ui-redesign.md)*
