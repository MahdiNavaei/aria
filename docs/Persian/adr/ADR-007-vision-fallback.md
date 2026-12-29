---
title: "ADR-007: Vision Fallback (Eye) Only on Failure / Ambiguity Path"
status: Accepted
date: "2026-01-31"
owners: Eye/Hand/Brain
---

# ADR-007: Vision Fallback (Eye) Only on Failure / Ambiguity Path

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Eye/Hand/Brain

## Context

این سیستم هم DOM-based automation (وب) دارد و هم در آینده desktop/GUI. در وب معمولاً DOM و accessibility tree در دسترس است و نسبت به vision: **سریع‌تر**، **deterministic‌تر**، **کم‌هزینه‌تر**، **قابل log کردن دقیق‌تر** (selector/role/text).

اما vision (VLM) هم مزیت مهمی دارد: وقتی DOM/selector شکست می‌خورد یا UI تغییر کرده؛ وقتی modal/overlay نمایش داده شده؛ وقتی محیط DOM ندارد (desktop, remote desktop, canvas-heavy UIs).

اگر vision را همیشه در مسیر اصلی قرار دهیم: هزینه و latency بالا می‌رود؛ خطاپذیری در UIهای شلوغ/ریز بیشتر می‌شود؛ سیستم کمتر deterministic می‌شود؛ دیباگ سخت‌تر می‌شود. بنابراین باید یک راهبرد روشن برای "کی چشم وارد شود" داشته باشیم.

## Decision

Eye (Perception/Vision) به صورت **fallback** تعریف می‌شود و فقط در این شرایط فعال می‌شود:

**Recoverable Failure:** element_not_found، stale_element، click_intercepted، unknown_layout_change — با شرط recoverable بودن error (از Hand).

**Ambiguity:** چند عنصر مشابه (low confidence DOM resolution)؛ mismatch بین expected state و observation؛ blockers که نیاز به تشخیص بصری دارند (overlay/modal).

**Non-DOM Environments (future):** desktop automation، canvas-heavy pages، remote UI. در این حالت می‌تواند policy/config باعث شود vision در مسیر اصلی فعال‌تر باشد.

**قواعد کلیدی:**

- مسیر نرمال برای وب: **DOM-first**.
- vision خروجی "proposal" می‌دهد (bbox + semantic_label + confidence).
- resolve و retry همچنان در Hand انجام می‌شود (Brain فقط تصمیم fallback را می‌گیرد).

## Consequences

### Positive

- **Performance بهتر در happy path:** چون DOM-first سریع‌تر است.
- **هزینه کمتر:** vision فقط زمانی مصرف می‌شود که لازم است.
- **Determinism بالاتر:** رفتار معمول سیستم کمتر stochastic می‌شود.
- **Debuggability بهتر:** مسیر اصلی ساده و traceable می‌ماند؛ vision در failure trace مشخصاً دیده می‌شود.

### Negative / Costs

- پیچیدگی Recovery Logic: باید مشخص کنیم کدام errorها recoverable هستند و چه زمانی vision را صدا بزنیم.
- ممکن است بعضی سایت‌ها نیاز به vision زودتر داشته باشند (مثلاً UIهایی با DOM مبهم یا heavily dynamic).
- نیاز به metrics برای سنجش اینکه vision trigger rate چقدر است و آیا policy لازم است.

## Alternatives Considered

- **Vision-first (همیشه Eye در مسیر اصلی):** ✅ مستقل از DOM؛ ❌ هزینه و latency بالا؛ ❌ خطاپذیری بیشتر در UIهای پیچیده/ریز؛ ❌ کمتر deterministic.
- **Always-on Hybrid (DOM + Vision همزمان):** ✅ robustness بیشتر؛ ❌ هزینه و پیچیدگی بسیار بالا؛ ❌ نیاز به fusion logic دائمی.
- **No vision at all:** ✅ ساده؛ ❌ شکست‌های زیاد روی تغییر UI و blockers؛ ❌ غیر قابل توسعه به desktop.

**نتیجه:** vision fallback بهترین trade-off برای وب و MVP است و مسیر توسعه به desktop را هم باز می‌گذارد.

## Notes / Follow-ups

- taxonomy خطاها و recoverable flag در docs/failure-handling.md ثبت می‌شود.
- schema eye.perception در [docs/event-model.md](../event-model.md) تثبیت می‌شود.
- policyهای domain-specific می‌توانند "vision more aggressive" را فعال کنند (future config).
- metrics پیشنهادی: vision_trigger_rate، success_after_vision، avg_latency_added_by_vision، human_intervention_rate.
