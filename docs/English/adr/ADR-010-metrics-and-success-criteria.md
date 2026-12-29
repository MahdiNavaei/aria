---
title: "ADR-010: Metrics and Success Criteria (Light)"
status: Accepted
date: "2026-02-02"
owners: Brain / Learning / Platform
---

# ADR-010: Metrics and Success Criteria (Light)

**Status:** Accepted  
**Date:** 2026-02-02  
**Owners:** Brain / Learning / Platform

این ADR سبک است: **چه متریک‌هایی موفقیت سیستم WorkFinder را تعریف می‌کنند** و برای ارزیابی، regression و بهبود Learning به‌کار می‌روند.

---

## Context

برای یک موتور Agentic که Job-Apply را اتوماسیون می‌کند، نیاز داریم بدانیم:

- **کی سیستم «خوب» کار می‌کند؟** (success rate، زمان تا تکمیل، تعداد دخالت انسانی)
- **کی regression داریم؟** (مقایسه با golden traces، شکست locatorها)
- **Learning چقدر مؤثر است؟** (کاهش human interventions، افزایش موفقیت locatorها)

بدون تعریف صریح متریک‌ها: ارزیابی ذهنی می‌شود؛ نمی‌توان بهبود را اندازه گرفت؛ برای MVP و نمایش عمومی (GitHub / مصاحبه) کم‌رنگ است.

---

## Decision

مجموعه‌ای از **متریک‌های سطح سیستم** و **معیارهای موفقیت** به‌صورت زیر تعریف می‌شوند. این‌ها الزاماً در MVP همه پیاده نمی‌شوند؛ ولی به‌عنوان **تعریف موفقیت** و **هدف Observability** ثبت می‌شوند.

### ۱) متریک‌های اجرا (Execution)

| متریک | تعریف | هدف (نمونه) |
|-------|--------|-------------|
| **Task completion rate** | درصد sessionها که به «تکمیل موفق task» (مثلاً یک اپلای کامل) رسیده‌اند. | افزایش در طول زمان؛ مقایسه قبل/بعد از Learning. |
| **Step success rate** | درصد stepهای hand.execution با success=true نسبت به کل stepها. | baseline برای تشخیص regression. |
| **Human intervention count** | تعداد دفعاتی که human.action یا human.confirm در یک session فراخوانی شده. | کاهش با Learning و بهبود UIRef/Skill. |
| **Vision fallback rate** | درصد stepهایی که با eye.perception (vision fallback) به موفقیت رسیده‌اند. | کاهش با بهبود locatorها و Learning. |
| **Time to completion** | زمان از agent.command:start تا تکمیل task (یا agent.error). | کاهش با Skill و بهینه‌سازی. |

### ۲) متریک‌های خطا و بازیابی (Failure & Recovery)

| متریک | تعریف | هدف (نمونه) |
|-------|--------|-------------|
| **Recoverable failure rate** | درصد شکست‌های hand.execution که با vision یا human به موفقیت منجر شده‌اند. | نشان‌دهندهٔ اثربخشی fallback. |
| **Blocker rate (captcha/login)** | درصد sessionها یا stepهایی که blocker_type=captcha یا login_wall گزارش شده. | برای policy و HITL؛ نه برای «کاهش» با bypass. |
| **Locator failure by ui_ref** | تعداد شکست‌های element_not_found به‌ازای هر ui_ref یا domain. | شناسایی نقاطی که Learning باید UIRef را به‌روز کند. |

### ۳) متریک‌های Learning و Artifact

| متریک | تعریف | هدف (نمونه) |
|-------|--------|-------------|
| **Artifact promotion rate** | تعداد learning.artifactهایی که به «validated» یا «production» ارتقا یافته‌اند. | نشان‌دهندهٔ اثربخشی Learning. |
| **UIRef coverage** | تعداد ui_refهای دارای حداقل یک locator موفق در N اجرای اخیر. | پوشش و سلامت UIRefها. |
| **Skill reuse count** | تعداد دفعاتی که یک skill از Artifact Store استفاده شده و موفق بوده. | ارزش دارایی‌های یادگیری. |

### ۴) متریک‌های ایمنی و سیاست (Safety)

| متریک | تعریف | هدف (نمونه) |
|-------|--------|-------------|
| **High-risk actions with confirmation** | درصد اکشن‌های پرریسک که با human.confirm انجام شده‌اند. | باید ۱۰۰٪ باشد مگر override صریح. |
| **Safety gate triggers** | تعداد دفعاتی که policy باعث block یا pause شده. | برای audit و بررسی سیاست. |

### ۵) معیار موفقیت (Success Criteria) — سطحی

- **MVP «موفق»:** تکمیل حداقل یک flow end-to-end (search → extract → match → decide → apply با تأیید انسانی) بدون crash؛ eventها و trace قابل replay باشند.
- **Learning «موفق»:** حداقل یک learning.artifact (مثلاً ui_ref_update یا policy) از یک session واقعی تولید و در Artifact Store ذخیره شده باشد.
- **Regression «پایدار»:** اجرای مجدد روی یک golden trace (یا subset) نرخ موفقیت step را حفظ کند یا بهبود دهد.

این معیارها جایگزین تست دستی و قضاوت انسانی نمی‌شوند؛ بلکه **تعریف مشترک موفقیت** برای تیم و ارزیابی هستند.

---

## Consequences

### Positive

- تعریف روشن «موفقیت» برای نمایش و ارزیابی.
- پایه برای dashboard و Observability (مثلاً Grafana / Kafka consumer برای aggregations).
- هم‌تراز با ADR-001 (event-sourcing) و learning-loop: متریک‌ها از همان eventها و artifactها مشتق می‌شوند.

### Negative / Neutral

- پیاده‌سازی کامل متریک‌ها در MVP ممکن است سبک باشد (مثلاً فقط task completion و human intervention count).
- تعریف «golden trace» و محیط regression نیاز به نگهداری دارد.

---

## Notes / Follow-ups

- متریک‌های دقیق (آستانه، واحد، retention) در سند جدا یا در پیکربندی تعریف شوند.
- در صورت استفاده از بنچمارک‌های خارجی (مثلاً OSWorld-style)، می‌توان متریک‌های مشابه را برای مقایسه تعریف کرد.
- **هم‌خوانی با Learning:** متریک‌های اجرا و Learning در این ADR با متریک‌های بخش ۷ سند [learning-loop.md](../learning-loop.md) (Core KPIs و Learning KPIs) هم‌خوان هستند؛ برای تعریف دقیق همان مقادیر به learning-loop §7 رجوع شود.
- **وابستگی:** [learning-loop.md](../learning-loop.md) (واحدهای یادگیری و §7 متریک‌ها)، [event-model.md](../event-model.md) (event types برای aggregation)، [safety-and-guardrails.md](../safety-and-guardrails.md) (high-risk و confirmation).
