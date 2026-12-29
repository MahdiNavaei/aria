---
title: "ADR-006: Human-in-the-Loop as First-Class Tool (HITL)"
status: Accepted
date: "2026-01-31"
owners: Brain/Safety/Learning
---

# ADR-006: Human-in-the-Loop as First-Class Tool (HITL)

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Brain/Safety/Learning

## Context

در automation واقعی (به‌خصوص job-apply روی وب)، سناریوهایی وجود دارد که **کاملاً اتوماتیک** یا **امن/قابل اعتماد** نیستند:

**Blockerهای واقعی:** captcha، login wall / email verification، consent/cookie modals پیچیده، anti-bot challenges. این‌ها یا به‌صورت فنی سخت‌اند یا از نظر اخلاقی/قانونی نباید bypass شوند.

**اکشن‌های پرریسک:** submit نهایی، upload رزومه/فایل‌های شخصی، وارد کردن credential، اعمالی که اثر خارجی و غیرقابل برگشت دارند.

**نیاز به یادگیری از اصلاح انسانی:** اگر انسان دخالت کند ولی سیستم آن را فقط "خارج از سیستم" انجام شده حساب کند، ما: data برای learning از دست می‌دهیم؛ selector drift را حل نمی‌کنیم؛ skill/policy تولید نمی‌شود. پس دخالت انسانی باید یک **signal رسمی** باشد.

**Explainability و audit:** در پروژه‌ای که ممکن است public باشد (GitHub)، باید مشخص باشد: کجا سیستم تصمیم گرفت توقف کند؛ کجا نیاز به تأیید انسانی داشت؛ چه چیزی توسط انسان انجام شد.

## Decision

Human-in-the-Loop به عنوان یک **ابزار رسمی و first-class** در معماری تعریف می‌شود، نه یک workaround.

- Brain می‌تواند در شرایط خاص **require_human** را فعال کند (با Policy یا Safety Gate).
- UI/Interface انسانی اکشن را دریافت می‌کند (click/type/confirm).
- نتیجه به شکل event نسخه‌دار ثبت می‌شود: **human.action**
- Learning engine از human.action برای: UIRef update، selector update، policy induction استفاده می‌کند.

**قواعد کلیدی:**

- bypass کردن captcha یا دور زدن محدودیت‌ها هدف سیستم نیست. مسیر استاندارد: **human solve** + ثبت event.
- اکشن‌های high-risk بدون confirmation انسانی اجرا نمی‌شوند (در حالت پیش‌فرض).
- human action همیشه شامل correlation IDs است تا در replay قابل بازسازی باشد.

## Consequences

### Positive

- **Robustness عملیاتی بالاتر:** سیستم در مواجهه با blockerها "نمی‌میرد" و مسیر مشخص دارد.
- **Safety و compliance بهتر:** رفتار سیستم قابل کنترل و قابل audit است.
- **Learning signal واقعی:** اصلاح انسانی به artifact تبدیل می‌شود و در اجرای بعدی failure کمتر می‌شود.
- **Explainability:** مشخص است کجا automation متوقف شد و چرا.

### Negative / Costs

- کاهش اتوماسیون کامل: برخی وظایف همیشه نیاز به دخالت انسانی خواهند داشت.
- نیاز به UX مناسب برای handoff: باید تجربه انسانی خوب باشد (چه چیزی لازم است؟ کجا کلیک کنم؟).
- پیچیدگی state machine: brain باید حالت‌های pause/resume و human gating را مدیریت کند.
- حریم خصوصی: human action ممکن است در context شامل اطلاعات حساس باشد؛ باید حداقل‌گرایی و masking رعایت شود.

## Alternatives Considered

- **حذف HITL و تلاش برای full automation:** ❌ در عمل روی captcha/login شکست می‌خورد یا وارد حوزه‌های پرریسک/نامناسب می‌شود؛ ❌ safety پایین و احتمال رفتار ناخواسته بالا.
- **HITL خارج از سیستم (manual بدون ثبت):** ✅ ساده‌تر؛ ❌ learning از بین می‌رود؛ ❌ replay و audit ناقص می‌شود.
- **Hard-coded rules بدون human action event:** ✅ اجرای deterministic؛ ❌ رفتار در UIهای متنوع قابل تعمیم نیست؛ ❌ data feedback loop از دست می‌رود.

**نتیجه:** HITL به عنوان ابزار رسمی بهترین trade-off بین robustness، safety، و learning است.

## Notes / Follow-ups

- تعریف schema human.action در [docs/event-model.md](../event-model.md) تثبیت می‌شود.
- لیست "high-risk capabilities" در [docs/safety-and-guardrails.md](../safety-and-guardrails.md) رسمی می‌شود.
- سیاست پیش‌فرض: captcha → require_human؛ submit/upload/login → confirmation/human (configurable).
- learning artifactهای مرتبط: learning.artifact(type=ui_ref_update)، learning.artifact(type=policy) برای الگوهای تکراری.
