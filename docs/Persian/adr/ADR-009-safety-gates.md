---
title: "ADR-009: Safety Gates for High-Risk Capabilities (Policy-Based Confirmation)"
status: Accepted
date: "2026-01-31"
owners: Safety/Brain
---

# ADR-009: Safety Gates for High-Risk Capabilities (Policy-Based Confirmation)

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Safety/Brain

## Context

این پروژه یک agent اجرایی است و می‌تواند اعمالی انجام دهد که اثر واقعی و غیرقابل برگشت دارند. در سناریوی Job-Apply و توسعه‌های بعدی، چند دسته اکشن پرریسک داریم:

- **Submit/Apply نهایی:** ممکن است به اشتباه روی پوزیشن اشتباه اپلای کند؛ ممکن است چند بار submit کند (spam).
- **Upload فایل‌ها:** رزومه و اطلاعات شخصی (PII) حساس‌اند؛ احتمال اشتباه در انتخاب فایل/فرمت وجود دارد.
- **Login / Credential Entry:** خطر leak و سوءاستفاده؛ نیازمند کنترل دسترسی و ثبت حداقلی.
- **Actions with external side effects:** ارسال پیام/ایمیل؛ پرداخت/خرید (فازهای آینده)؛ تغییرات سیستمی در دسکتاپ/IDE.

بدون guardrails: احتمال آسیب به کاربر/حساب‌ها وجود دارد؛ اعتماد و قابلیت انتشار پروژه پایین می‌آید؛ برای ارائه در GitHub و مصاحبه‌های شغلی ریسک بالا است.

## Decision

یک سیاست ایمنی (Safety Gate) به شکل **policy-driven** در Brain اعمال می‌شود:

- مجموعه‌ای از capabilityها به عنوان **High-Risk** تعریف می‌شوند (در MVP حداقل: submit_application, upload_resume, login).
- قبل از اجرای high-risk capability: policy می‌تواند **require_human** یا **confirmation_required** را فعال کند؛ در صورت عدم تأیید، execution block می‌شود یا task pause می‌شود.
- همه‌ی این تصمیمات و تأییدها به صورت event ثبت می‌شوند: trigger policy (در trace)؛ human confirmation (در human.action یا event مخصوص confirm)؛ نتیجه اجرای capability (hand.execution).

**قواعد کلیدی:**

- پیش‌فرض: High-risk actions نیازمند تأیید انسانی هستند (قابل پیکربندی).
- Allowlist دامنه‌ها برای اعمال high-risk توصیه می‌شود (مثلاً فقط job boards مشخص).
- rate limiting و dedup (برای جلوگیری از submit چندباره) باید لحاظ شود.

## Consequences

### Positive

- **کاهش ریسک رفتار ناخواسته:** سیستم نمی‌تواند بی‌محابا submit/upload/login انجام دهد.
- **اعتمادپذیری بالاتر برای نمایش عمومی:** برای GitHub/مصاحبه‌ها، نشان‌دهنده‌ی engineering maturity است.
- **Explainability و audit:** مشخص است چه policy تصمیم را محدود کرد و چه زمانی human تأیید داد.
- **پایه مناسب برای compliance:** در صورت استفاده جدی‌تر، این مدل قابل توسعه به قوانین سازمانی است.

### Negative / Costs

- کاهش automation کامل: کاربر باید در برخی نقاط دخالت کند.
- پیچیدگی UX: باید تجربه‌ی "درخواست تأیید" واضح باشد.
- پیکربندی بیشتر: باید allowlist/denylist و سطح ریسک‌ها مدیریت شود.
- Edge cases: اگر سایت auto-submit داشته باشد یا چند مرحله submit داشته باشد، gating باید درست طراحی شود.

## Alternatives Considered

- **بدون gates:** ✅ automation کامل‌تر؛ ❌ ریسک بسیار بالا و غیرقابل قبول برای سیستم اجرایی واقعی.
- **Hard-coded if-statements داخل Hand:** ✅ ساده؛ ❌ coupling و انعطاف کم؛ ❌ explainability و policy management ضعیف.
- **Prompt-only safety (در LLM):** ✅ سریع؛ ❌ غیرقابل اتکا و drift پذیر؛ ❌ audit و enforceability ضعیف.

**نتیجه:** policy-based safety gates بهترین گزینه برای enforceable safety است.

## Notes / Follow-ups

- لیست High-Risk capabilities و سطح‌بندی ریسک در [docs/safety-and-guardrails.md](../safety-and-guardrails.md) رسمی می‌شود.
- تعریف دقیق confirmation flow در docs/hitl.md (یا بخش HITL) می‌آید.
- metricهای پیشنهادی: number_of_high_risk_blocks، number_of_high_risk_confirmations، dedup_prevented_submits.
- allowlist/denylist دامنه‌ها باید به policy layer متصل شود.
