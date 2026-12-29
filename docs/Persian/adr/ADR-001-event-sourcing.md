---
title: "ADR-001: Event-Sourcing for Execution Trace (Kafka/Redpanda)"
status: Accepted
date: "2026-01-31"
owners: Brain/Platform
---

# ADR-001: Event-Sourcing for Execution Trace (Kafka/Redpanda)

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Brain/Platform

## Context

این پروژه یک Agentic Automation Engine است که باید هم‌زمان چند نیاز کلیدی را پوشش دهد:

- **Replay و Regression Testing:** اجرای خودکار روی UI/وب ذاتاً nondeterministic است (UI تغییر می‌کند، شبکه کند می‌شود، pop-up می‌آید). برای اینکه بتوانیم کیفیت را ثابت نگه داریم، باید بتوانیم یک run را "timeline" وار بازپخش کنیم و رفتار سیستم را روی traceهای شناخته‌شده بسنجیم.
- **Observability و Debuggability:** بدون trace ساخت‌یافته، تشخیص اینکه «کدام step، با کدام ابزار، روی کدام صفحه، با چه observationی» شکست خورده سخت می‌شود. مخصوصاً وقتی fallbackها (vision/human) وارد می‌شوند.
- **Learning از اجرای واقعی:** هدف پروژه این است که از: success traces → Skill بسازد؛ failure patterns → Policy بسازد؛ human correction → UIRef/Selector را update کند. این بدون یک log استاندارد و قابل join شدن، قابل اتکا نیست.
- **Decoupling سرویس‌ها:** Brain، Hand، Eye، HITL و Learning باید به‌صورت loosely-coupled توسعه داده شوند و وابستگی‌های هم‌زمان (sync) حداقلی باشد.

## Decision

سیستم از **Event-Sourcing** برای ثبت اجرای کارها استفاده می‌کند:

- هر اکشن و نتیجه‌ی آن به شکل eventهای نسخه‌دار و append-only ثبت می‌شود.
- Kafka/Redpanda به عنوان **Event Bus** استفاده می‌شود.
- پیام‌ها سبک هستند و فقط **refs** را حمل می‌کنند (نه فایل‌های سنگین).
- snapshotهای حجیم (screenshot/dom/observation payloadهای بزرگ) و artifactهای یادگیری (skill/policy/ui_ref/selector) در **Artifact Store** ذخیره می‌شوند و در eventها فقط *_ref ثبت می‌شود.

**Event Types کلیدی:** agent.command, agent.plan, hand.execution, hand.observation, eye.perception, human.action, learning.artifact, agent.error.

**Correlation IDs:** برای اینکه timeline قابل بازسازی باشد، هر event شامل session_id, trace_id, step_id, execution_id (در صورت وجود) است.

## Consequences

### Positive

- **Replay-ready by design:** replay-cli می‌تواند با join کردن hand.execution و hand.observation روی execution_id یک run را بازسازی کند.
- **Regression testing قابل اتکا:** golden traces به صورت dataset از eventها تعریف می‌شوند و تغییرات الگوریتم/skill/policy روی آن‌ها سنجیده می‌شود.
- **Learning pipeline طبیعی:** learning engine می‌تواند مصرف‌کننده‌ی eventها باشد و بدون coupling مستقیم به runtime، artifact تولید کند.
- **Decoupling و توسعه‌پذیری:** Brain/Hand/Eye/HITL مستقل توسعه می‌یابند؛ فقط قرارداد event و capability مشترک است.
- **Explainability بهتر:** تصمیم‌ها و نتایج (خصوصاً policy-triggerها و human handoff) قابل audit هستند.

### Negative / Costs

- پیچیدگی زیرساخت و نگهداری: نیاز به broker (Kafka/Redpanda)، consumer groupها، و مدیریت retention وجود دارد.
- Ordering / Idempotency: با at-least-once delivery باید consumerها idempotent باشند و همبستگی (correlation) دقیق رعایت شود.
- Data governance: snapshotها ممکن است PII داشته باشند؛ باید masking/retention و deletion workflow تعریف شود.
- Tooling اضافی: نیاز به ابزارهایی مثل replay، event viewer، و artifact index داریم.

## Alternatives Considered

- **فقط logging در DB (Postgres):** ✅ ساده‌تر برای MVP؛ ❌ replay و ordering پیچیده‌تر می‌شود؛ ❌ decoupling ضعیف‌تر و coupling runtime به storage بیشتر.
- **فایل‌های log ساده (JSONL):** ✅ سریع و بدون infra؛ ❌ multi-worker و multi-service را سخت می‌کند؛ ❌ consumerهای real-time و observability دشوارتر.
- **Monolithic agent بدون event bus:** ✅ ساده برای شروع؛ ❌ مقیاس‌پذیری، replay، learning و audit ضعیف.

**نتیجه:** با توجه به نیازهای replay/learning/decoupling، Event-Sourcing بهترین گزینه است.

## Notes / Follow-ups

- تعریف دقیق topic map و schema versioning در [docs/event-model.md](../event-model.md) انجام می‌شود.
- Artifact Store و naming convention در [docs/artifact-store.md](../artifact-store.md) مشخص می‌شود.
- برای PII و snapshot retention، یک سند docs/security-and-privacy.md لازم است.
- replay determinism و golden traces در docs/replay-and-regression.md تعریف می‌شوند.
