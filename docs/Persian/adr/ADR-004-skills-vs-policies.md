---
title: "ADR-004: Skills and Policies as Separate Artifacts"
status: Accepted
date: "2026-01-31"
owners: Brain/Learning
---

# ADR-004: Skills and Policies as Separate Artifacts

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Brain/Learning

## Context

سیستم باید هم **کار را انجام دهد** و هم **بداند چه زمانی/چگونه انجام دهد**، اما این دو جنس تصمیم متفاوت‌اند:

- **Macro execution vs Decision rules:** گاهی می‌خواهیم یک flow را به شکل reusable اجرا کنیم (مثلاً "apply روی فرم ساده"). گاهی می‌خواهیم تصمیم بگیریم "کی اجازه داریم submit کنیم؟" یا "اگر captcha دیدیم چه کنیم؟".
- **Explainability و maintainability:** اگر macro و rule را در یک ساختار واحد قاطی کنیم، در عمل: دیباگ سخت می‌شود؛ تغییرات یک بخش روی بخش دیگر اثر ناخواسته می‌گذارد؛ یادگیری به artifactهای مبهم و غیرقابل review تبدیل می‌شود.
- **Learning signals متفاوت:** Skillها عمدتاً از success traces و human demos ساخته می‌شوند. Policyها عمدتاً از failure patterns، blockers، risk gates و supervision ساخته می‌شوند.
- **Scope متفاوت:** Skill معمولاً domain-specific یا pattern-specific است (Greenhouse/Lever/…). Policy می‌تواند global باشد (captcha → human) یا domain-specific باشد (prefer skill X).

## Decision

دو artifact مستقل تعریف می‌شود:

**1) Skill**

- یک macro اجرایی شامل: precondition (domain/page_signature/form_type…)، steps[] (sequence of capability calls + ui_ref mappings)، fallback (retry/vision/human در سطح macro)، postcondition (success indicators).
- هدف Skill: افزایش reuse، کاهش time-to-completion، کاهش نیاز به planner برای جزئیات تکراری.

**2) Policy**

- یک rule تصمیم‌گیری شامل: conditions[] (بر اساس context/history/observation/error)، actions[] (block/require_human/require_vision/set_parameter/prefer_skill/abort…).
- هدف Policy: guardrails، routing، safety gates، و واکنش سیستماتیک به failure patterns.

**قواعد کلیدی:**

- Brain قبل از اجرای هر capability ابتدا policyها را evaluate می‌کند.
- Skill selection/expansion بعد از policy evaluation انجام می‌شود (تا policy بتواند execution را محدود یا reroute کند).
- Skill و Policy هر دو به عنوان artifact versioned در Artifact Store ذخیره می‌شوند.

## Consequences

### Positive

- **Separation of concerns واضح:** Skill = "چطور انجام بده"؛ Policy = "کی/تحت چه شرایطی انجام بده".
- **Explainability بالاتر:** تصمیمات قابل audit: کدام policy trigger شد؟ کدام skill انتخاب شد؟
- **Learning pipeline واضح:** Skill induction و policy induction مسیرهای جدا و قابل بهینه‌سازی دارند.
- **Reviewability:** artifactها قابل review در PR هستند (خصوصاً در گیت‌هاب).

### Negative / Costs

- دو نوع artifact و lifecycle: باید فرآیند نسخه‌بندی، promotion، و deprecation برای هر دو داشته باشیم.
- نیاز به اولویت‌بندی policyها: conflictها باید با priority/ordering حل شوند.
- نیاز به match logic برای skills: skill matching ممکن است اشتباه انتخاب کند؛ نیاز به precondition دقیق و metrics داریم.

## Alternatives Considered

- **یک DSL واحد (Skill شامل Rules):** ✅ یک فایل برای همه چیز؛ ❌ پیچیدگی بالا، سخت برای دیباگ و یادگیری؛ ❌ مرز "macro vs guard" مخدوش می‌شود.
- **Policy embedded در prompt/planner:** ✅ سریع برای prototyping؛ ❌ قابل audit و versioning نیست؛ ❌ drift و nondeterminism بیشتر؛ ❌ یادگیری قابل اتکا سخت‌تر.
- **Hard-coded guards داخل Hand:** ✅ اجرای ساده؛ ❌ coupling و کم شدن انعطاف؛ ❌ Brain-level safety و explainability ضعیف‌تر.

**نتیجه:** جداسازی Skill و Policy بهترین گزینه برای maintainability، explainability، و learning است.

## Notes / Follow-ups

- schema Skill در docs/skills.md و schema Policy در docs/policies.md مستند می‌شود.
- policy conflict resolution با priority تعریف می‌شود.
- skill matching معیارهای حداقلی دارد: domain/page_signature match، form_type match (در MVP).
- learning باید statistics را برای: skill success rate، policy trigger outcomes ثبت کند.
