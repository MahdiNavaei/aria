---
title: "Phase 15: Jobs Page — Workflow محصولی"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Status workflow، Dry-run، Dedupe/canonicalization، Notes/Tags
---

# فاز ۱۵: Jobs Page — Workflow محصولی

<div align="center">

**Status workflow · Dry-run · Dedupe · Notes/Tags**

از مینیمال به محصولی

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Jobs** (`/jobs`) به‌عنوان **workflow واقعی** — با statusهای دقیق، Dry-run، Dedupe، و Notes/Tags.

---

## ۲. Status Workflow (جایگزین Applied/Pending/Failed)

| Status | توضیح |
|--------|-------|
| **Saved** | جمع‌آوری شده (URL اضافه شده) |
| **Extracted** | اطلاعات کامل استخراج شده |
| **Ready to apply** | آماده ارسال |
| **Applying** | در حال Apply |
| **Applied** | ارسال شده |
| **Rejected / No response** | رد یا بدون پاسخ |
| **Needs review** | موارد ناقص |

---

## ۳. Dry-run / Preview Apply

| ویژگی | توضیح |
|-------|-------|
| **Simulate apply steps** | یک Run ایجاد می‌کند |
| **Gate** | در مرحله submit حتماً gate می‌شود (بدون ارسال واقعی) |
| **هدف** | demo + کاهش ریسک |

---

## ۴. Dedupe + Canonicalization

| الزام | رفتار |
|-------|-------|
| **Canonical URL** | نرمال‌سازی URL قبل از ذخیره |
| **Dedupe** | بر اساس company + title + location |
| **هدف** | جلوگیری از لیست کثیف |

---

## ۵. Notes / Tags

| المان | توضیح |
|-------|-------|
| **Tags** | Remote, Senior, Visa, … (چیپ‌های قابل انتخاب) |
| **Note** | متن کوتاه برای هر job |
| **ارزش** | برای کاربر واقعی چندبرابر |

---

## ۶. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | Jobs Page | `app/jobs/page.tsx` |
| 2 | JobSearch | `molecules/job-search.tsx` |
| 3 | JobCard | با status workflow + tags + note |
| 4 | AddURLForm | با canonicalization |
| 5 | DryRunButton | یا در JobCard |
| 6 | JobTags | `molecules/job-tags.tsx` |
| 7 | StatsBar | با breakdown per status |

---

## ۷. JobCard (کامل)

- عنوان، شرکت، لینک
- **Status** (از workflow)
- **Tags** (Remote, Senior, …)
- **Note** (کوتاه)
- CTA: [Apply] [Dry-run] [View]

---

## ۸. API

- `GET /api/jobs/` — با dedupe
- `POST /api/jobs/extract` — با canonical URL
- `POST /api/jobs/apply` — Apply واقعی
- `POST /api/jobs/dry-run` — (پیشنهادی) Simulate

---

## ۹. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Status workflow نمایش داده می‌شود | Manual |
| 2 | Dry-run بدون submit واقعی | Manual |
| 3 | Dedupe با company+title+location | Manual |
| 4 | Tags و Note | Manual |
| 5 | Add URL با canonicalization | Manual |

---

*مرجع: [phase-00 بخش ۴.۴](../phase-00-ui-redesign.md#۴۴-jobs-jobs)*
