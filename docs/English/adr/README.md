# ایندکس ADR (Architecture Decision Records)

این سند نقشهٔ ADRهای WorkFinder است: **کدام ADR به کدام لایه وصل است** و **غیراهداف صریح (Non-Goals)** پروژه.

---

## ۱) نقشهٔ ADR به لایه‌ها

| ADR | موضوع | Brain | Hand | Eye | Learning | Safety | Data/Cross |
|-----|--------|:-----:|:----:|:---:|:--------:|:------:|:----------:|
| [ADR-001](ADR-001-event-sourcing.md) | Event-Sourcing (Kafka/Redpanda) | ● | ● | ● | ● | — | ● Event Bus |
| [ADR-002](ADR-002-brain-hand-capability-contract.md) | جداسازی Brain و Hand با Capability Contract | ● | ● | — | — | — | — |
| [ADR-003](ADR-003-uiref-multi-locator.md) | UIRef به‌عنوان Semantic Anchor با Multi-Locator | ● | ● | — | ● | — | — |
| [ADR-004](ADR-004-skills-vs-policies.md) | Skills و Policies به‌عنوان Artifactهای جدا | ● | — | — | ● | — | — |
| [ADR-005](ADR-005-artifact-store-refs-only.md) | Artifact Store خارج از Event Bus (refs-only) | — | ● | — | ● | — | ● Artifact Store |
| [ADR-006](ADR-006-hitl-first-class.md) | Human-in-the-Loop به‌عنوان ابزار رسمی | ● | ● | — | ● | ● | — |
| [ADR-007](ADR-007-vision-fallback.md) | Vision (Eye) فقط در مسیر Failure/Ambiguity | ● | ● | ● | — | — | — |
| [ADR-008](ADR-008-content-addressed-refs.md) | ارجاع‌های Content-Addressed (SHA-256) برای Snapshot | — | ● | — | ● | — | ● Artifact Store |
| [ADR-009](ADR-009-safety-gates.md) | Safety Gates برای قابلیت‌های پرریسک | ● | — | — | — | ● | — |
| [ADR-010](ADR-010-metrics-and-success-criteria.md) | معیارهای موفقیت و متریک‌های سیستم | ● | ● | — | ● | — | ● Observability |

**توضیح:** ● = این لایه مستقیماً تحت تأثیر تصمیم است یا مالک اجرای آن.

---

## ۲) غیراهداف صریح (Explicit Non-Goals)

پروژه **عمداً** این کارها را انجام نمی‌دهد. تعریف صریح Non-Goals نشان‌دهندهٔ بلوغ طراحی و محدودهٔ مسئولیت است.

| غیرهدف | توضیح کوتاه |
|--------|-------------|
| **Bypass Captcha** ❌ | سیستم برای دور زدن یا شکستن captcha طراحی نشده است. در مواجهه با captcha/anti-bot: **require_human** و pause؛ پس از اقدام انسانی ادامه. |
| **Full Automation Without Human** ❌ | اتوماسیون کامل بدون هیچ نقطهٔ تأیید انسانی هدف نیست. اکشن‌های پرریسک (submit، upload، login) به‌طور پیش‌فرض نیاز به تأیید انسانی دارند. |
| **Replace Human Judgment on Apply/Skip** ❌ | تصمیم نهایی «اپلای کنیم یا نه» می‌تواند به انسان واگذار شود (agent.decide → review). سیستم «کورکورانه» روی همهٔ آگهی‌ها اپلای نمی‌کند. |
| **Store Raw PII in Events** ❌ | دادهٔ خام PII (مثلاً متن فرم‌ها، رزومه) در eventها ذخیره نمی‌شود؛ فقط refها و metadata برای audit. |
| **Tool as Decision-Maker** ❌ | ابزارها (Hand adapters) تصمیم‌گیری یا یادگیری انجام نمی‌دهند؛ فقط اجرای primitive actions. Brain و Learning جدا هستند. |
| **Vision-First for Every Step** ❌ | Eye فقط در مسیر failure/ambiguity فعال می‌شود؛ نه به‌عنوان مسیر پیش‌فرض برای هر step (طبق ADR-007). |

**مرجع:** جزئیات Safety و Captcha در [safety-and-guardrails.md](../safety-and-guardrails.md)؛ Safety Gates در [ADR-009](ADR-009-safety-gates.md).

---

## ۳) متریک‌ها و معیار موفقیت

یک ADR سبک برای تعریف **چه متریک‌هایی موفقیت سیستم را می‌سنجند** در سند جداگانه آمده است:

→ **[ADR-010: Metrics and Success Criteria](ADR-010-metrics-and-success-criteria.md)**

---

## ۴) مسیر مطالعه پیشنهادی ADRها

1. **اساس اجرا و داده:** ADR-001 → ADR-002 → ADR-005 → ADR-008  
2. **UI و Fallback:** ADR-003 → ADR-007  
3. **یادگیری و سیاست:** ADR-004 → ADR-006  
4. **ایمنی:** ADR-009 + [safety-and-guardrails.md](../safety-and-guardrails.md)  
5. **ارزیابی:** ADR-010 (متریک‌ها)
