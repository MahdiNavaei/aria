# UI Design — مستندات طراحی رابط کاربری ARIA

<div align="center">

**ARIA Mission Control v2.2**

Run-centric · Ops Inbox · Trace Explorer

</div>

---

## ساختار فازها

### سندهای طراحی (۰۰–۰۲)

| فاز | فایل | محتوا | مخاطب |
|-----|------|-------|-------|
| **00** | [phase-00-ui-redesign.md](./phase-00-ui-redesign.md) | سند کامل طراحی — فلسفه، Design System، IA، Component Catalog، همه صفحات، واژه‌نامه | Design + Frontend |
| **01** | [phase-01-ui-implementation-spec.md](./phase-01-ui-implementation-spec.md) | مشخصات اجرایی — Use When، State Handling، Wireframes، Flows، Acceptance Criteria | تیم فرانت |
| **02** | [phase-02-ui-technical-spec.md](./phase-02-ui-technical-spec.md) | مشخصات فنی — Route Map، API/WS Mapping، Stores، Component Mapping، Gap Analysis | تیم فرانت |

### فهرست فازهای پیاده‌سازی (۰۳–۲۳)

| سند | توضیح |
|-----|-------|
| **[phase-index.md](./phase-index.md)** | فهرست کامل ۲۱ فاز پیاده‌سازی با وابستگی‌ها و ترتیب اجرا |
| **[phases/](./phases/)** | گزارش تفصیلی هر فاز (phase-03 تا phase-23) |
| **[component-api-conventions.md](./component-api-conventions.md)** | Naming، RTL، Truncation، States — یک‌صفحه‌ای |
| **[UI-UX-Handbook.md](./phases/UI-UX-Handbook.md)** | راهنمای حرفه‌ای UI/UX — رعایت در تمام فازها، زیبایی بصری، QA |
| **[phases/runs-data-contracts.md](./phases/runs-data-contracts.md)** | RunSummary، RunContext، TimelineEvent v2 — پایه فازهای ۰۹–۱۲ |

---

## مسیر خواندن پیشنهادی

```
phase-00 (کلیات) → phase-01 (چگونه پیاده کنیم) → phase-02 (جزئیات فنی) → phase-index (فهرست پیاده‌سازی)
```

| نقش | مسیر پیشنهادی |
|-----|---------------|
| **طراح** | phase-00 کامل |
| **فرانت‌اند** | phase-00 (بخش‌های ۰–۴) → phase-01 → phase-02 → [phase-index](./phase-index.md) |
| **بک‌اند** | phase-02 (API/WS Contracts) |
| **پیاده‌ساز** | [phase-index](./phase-index.md) → phases/phase-XX |

---

## رابطه با phase-extra-01

این فولدر نسخهٔ سازمان‌یافتهٔ محتوای [phase-extra-01-react-ui-redesign.md](../phase-extra-01-react-ui-redesign.md) است:

- **phase-00** = سند کامل (معادل phase-extra-01 v2.2)
- **phase-01** = خلاصهٔ اجرایی + Use When + States + Errors
- **phase-02** = مشخصات فنی + API/WS Mapping + Gap Analysis

---

## مفاهیم کلیدی

| مفهوم | تعریف خلاصه |
|-------|-------------|
| **Run-centric** | ویترین اصلی = Run Detail با trace، timeline، replay |
| **Ops Inbox** | صندوق ورودی تصمیم‌ها — Clarifications، HITL، Approvals، Failures |
| **Context-aware Chat** | یک چت با Context Pill و Run tag |
| **Progressive Disclosure** | L1 → L2 → L3 → L4 (enforced) |

---

*آخرین به‌روزرسانی: 2026-02-15*
