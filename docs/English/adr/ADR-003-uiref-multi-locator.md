---
title: "ADR-003: UIRef as Semantic Anchor with Multi-Locator Resolution"
status: Accepted
date: "2026-01-31"
owners: Hand/Learning
---

# ADR-003: UIRef as Semantic Anchor with Multi-Locator Resolution

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Hand/Learning

## Context

در automation واقعی (خصوصاً وب و UIهای مدرن)، اتکا به یک locator ثابت (CSS/XPath) به‌صورت طبیعی شکننده است:

- **UI تغییرپذیر است:** کلاس‌ها، DOM structure، test-idها، و متن دکمه‌ها تغییر می‌کنند. A/B تست‌ها و تغییرات کوچک UI باعث شکست‌های مکرر می‌شوند.
- **یک locator کافی نیست:** CSS ممکن است در یک نسخه کار کند و در نسخه دیگر نه؛ Xpath معمولاً brittle است؛ text ممکن است localization را خراب کند؛ role/aria ممکن است ناقص باشد.
- **نیاز به fallbackهای learnable:** وقتی selector شکست می‌خورد، سیستم باید بتواند از Vision (bbox روی screenshot) و Human correction (click/type) استفاده کند و آن را به یک دارایی قابل استفاده مجدد تبدیل کند.
- **Skillها باید قابل reuse باشند:** اگر Skillها روی selectorهای خام نوشته شوند، reuse سخت می‌شود. Skill باید روی یک anchor معنایی پایدارتر ساخته شود.

## Decision

ما یک abstraction به نام **UIRef** تعریف می‌کنیم که نماینده‌ی «یک عنصر معنی‌دار» است (نه یک selector).

**UIRef ویژگی‌های کلیدی دارد:**

- ui_ref_id: شناسه پایدار داخلی
- semantic_label: برچسب معنایی (مثل apply_button, submit_application, resume_upload)
- locators[]: مجموعه‌ای از locatorها با: locator_type (css/xpath/role/aria/text/vision_bbox/...), value, confidence, source (dom/vision/human/inferred)
- (اختیاری) vision_bbox و dom_metadata
- (اختیاری) page_signature برای محدود کردن scope

**قواعد کلیدی:**

- Brain فقط ui_ref_id و در نهایت semantic_label را می‌بیند، نه selectorها.
- Resolve کردن UIRef داخل Hand انجام می‌شود: Hand locators را بر اساس confidence امتحان می‌کند؛ اگر شکست خورد و مجاز بود، مسیر vision/human فعال می‌شود.
- Human correction و vision proposals می‌توانند locatorهای جدید را به همان UIRef اضافه کنند (UIRef update).
- UIRefها و locatorهایشان به عنوان artifact در Artifact Store ذخیره می‌شوند و در events فقط ref داده می‌شود.

## Consequences

### Positive

- **Robustness بالاتر مقابل تغییر UI:** چند locator و fallback باعث کاهش failureهای شکننده می‌شود.
- **Learning-native:** Human click و vision bbox مستقیماً به update یک UIRef تبدیل می‌شود.
- **Skill reuse واقعی:** Skillها روی semantic anchors نوشته می‌شوند، نه روی selectorهای fragile.
- **Explainability بهتر:** می‌توان توضیح داد "چرا این locator انتخاب شد" (confidence/source).

### Negative / Costs

- پیچیدگی در Hand: نیاز به الگوریتم resolve و سیاست رتبه‌بندی locatorها (confidence decay, success/failure stats).
- Lifecycle و Drift: locatorها ممکن است قدیمی شوند؛ نیاز به cleanup/garbage collection و revalidation.
- Scope management: اگر page_signature/domain به‌درستی مدیریت نشود، UIRef ممکن است اشتباه reuse شود.
- Storage/Indexing: UIRefها باید قابل جستجو و versioned باشند.

## Alternatives Considered

- **فقط CSS/XPath Selector:** ✅ ساده و سریع؛ ❌ بسیار شکننده و غیرقابل یادگیری از human correction.
- **Vision-only automation:** ✅ مستقل از DOM؛ ❌ هزینه بیشتر، کندتر، خطاپذیرتر در UIهای متنی/ریز؛ ❌ برای وبی که DOM داریم، غیر بهینه.
- **Record/Replay کلاسیک (RPA Macro):** ✅ مناسب برای flows کاملاً ثابت؛ ❌ در UIهای dynamic و job boards متعدد شکست می‌خورد؛ ❌ learning و generalization محدود.

**نتیجه:** UIRef multi-locator بهترین تعادل بین robustness، learning، و reuse را می‌دهد.

## Notes / Follow-ups

- تعریف دقیق schema UIRef و UILocator در docs/ui_ref.md ثبت می‌شود.
- Hand باید یک سیاست resolve داشته باشد: sort by confidence؛ backoff/decay بر اساس failure_count؛ optional vision fallback.
- Learning engine مسئول update کردن UIRefها و تولید learning.artifact(ui_ref_update) است.
- برای جلوگیری از reuse اشتباه، domain و page_signature در strategy لحاظ می‌شود.
