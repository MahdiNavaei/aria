---
title: "ADR-002: Separation of Brain and Hand via Capability Contract"
status: Accepted
date: "2026-01-31"
owners: Brain/Runtime
---

# ADR-002: Separation of Brain and Hand via Capability Contract

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Brain/Runtime

## Context

هدف پروژه ساخت یک سیستم Agentic است که بتواند وظایف واقعی را در محیط (وب/دسکتاپ/IDE) انجام دهد، با این قیود:

- **Backendهای متنوع و قابل تعویض:** در MVP ممکن است Browser automation با Playwright باشد؛ در فازهای بعدی ممکن است Desktop RPA یا ابزارهای Molbot یا Cursor integration اضافه شود. اگر "مغز" مستقیماً ابزارها را صدا بزند، با تغییر backend باید Brain را تغییر دهیم و این به‌مرور پروژه را شکننده می‌کند.
- **تست‌پذیری و توسعه‌ی مستقل:** Brain باید قابل تست باشد بدون اجرای واقعی UI؛ Hand باید قابل تست باشد بدون تغییر logic تصمیم‌گیری.
- **Determinism و Observability:** اجرای UI نیازمند timeouts، retries، selector resolution، و ثبت observation است؛ این concerns بهتر است در یک لایه‌ی اجرایی متمرکز شوند تا trace استاندارد تولید شود.
- **پشتیبانی از Learning:** Learning به خروجی‌های استاندارد "execution/observation" نیاز دارد. اگر هر ابزار، خروجی‌اش را با فرمت خودش بدهد، learning سخت و متزلزل می‌شود.

## Decision

سیستم به دو لایه اصلی تقسیم می‌شود:

- **Brain (Orchestrator):** تصمیم‌گیر و برنامه‌ریز
- **Hand (Executor):** مجری capabilityها

رابط رسمی بین این دو لایه، یک **Capability Contract** است:

- **Brain فقط یک CapabilityCall می‌سازد:** capability (نام قابلیت)، parameters (ورودی‌ها)، context (ExecutionContext شامل session/step/page refs).
- **Hand فقط یک ExecutionResult برمی‌گرداند:** success، output (نتیجه منطقی capability)، observation یا observation_ref (وضعیت محیط + refs)، error (code/message/recoverable).

**قواعد کلیدی:**

- Brain **حق ندارد** ابزارها (Playwright/Molbot/Desktop/Cursor) را مستقیم صدا بزند.
- Hand **حق ندارد** planning یا تصمیم‌سازی سطح بالا انجام دهد.
- انتخاب ابزار (tool_id) کاملاً داخل Hand انجام می‌شود (tool routing).
- resolve کردن ui_ref و locator strategy داخل Hand است.

## Consequences

### Positive

- **Backend-agnostic Brain:** اضافه شدن Desktop/Molbot/Cursor فقط با افزودن adapter، بدون تغییر Brain.
- **Isolation of concerns:** retries/timeouts/selector resolution/observation capturing در Hand متمرکز می‌شود.
- **Consistent observability:** trace استاندارد برای learning و replay تولید می‌شود.
- **تست‌پذیری بهتر:** Brain با mock Hand تست می‌شود؛ Hand با mock environment تست می‌شود.
- **قابلیت توسعه‌ی تیمی:** افراد مختلف می‌توانند Brain و Hand را مستقل توسعه دهند.

### Negative / Costs

- نیاز به طراحی دقیق capability catalog: اگر capabilityها بد طراحی شوند، یا خیلی granular شوند یا خیلی مبهم، هزینه نگهداری بالا می‌رود.
- Overhead قرارداد و schemaها: باید schema و versioning و backward compatibility را مدیریت کنیم.
- Debugging cross-layer: نیاز به correlation IDs قوی و tooling (replay viewer) برای trace کردن رفت‌وبرگشت‌ها داریم.

## Alternatives Considered

- **Brain مستقیم tool calls بزند:** ✅ سریع‌تر برای MVP کوچک؛ ❌ coupling شدید به ابزار و backend؛ ❌ سخت شدن تغییر ابزار و توسعه فازهای بعدی؛ ❌ کاهش قابلیت تست و replay استاندارد.
- **Monolithic agent (framework-centric):** ✅ development ساده‌تر در ابتدا؛ ❌ در مقیاس و تغییرات UI/ابزار شکننده؛ ❌ learning و observability پراکنده و وابسته به implementation.
- **Workflow engine سنتی (RPA کلاسیک):** ✅ مناسب برای deterministic flows؛ ❌ برای environmentهای dynamic و نیاز به reasoning/learning کافی نیست؛ ❌ Human correction به داده‌ی آموزشی تبدیل نمی‌شود مگر با معماری جدا.

**نتیجه:** جداسازی Brain و Hand با قرارداد capability بهترین تعادل بین توسعه‌پذیری، تست‌پذیری، و آینده‌نگری را فراهم می‌کند.

## Notes / Follow-ups

- تعریف Capability Catalog و schemaها در docs/capabilities.md (یا [capability-catalog.md](../capability-catalog.md)) تثبیت می‌شود.
- تعریف ExecutionState و policy/skill integration در docs/orchestration-loop.md می‌آید.
- ابزارهای جدید فقط از طریق adapters/ و ثبت tool_id اضافه می‌شوند.
- استانداردهای error codes و recoverability در docs/failure-handling.md مشخص می‌شود.
