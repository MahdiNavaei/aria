---
title: "ADR-008: Content-Addressed Snapshot References (SHA-256 Refs)"
status: Accepted
date: "2026-01-31"
owners: Platform/Replay
---

# ADR-008: Content-Addressed Snapshot References (SHA-256 Refs)

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Platform/Replay

## Context

برای replay، debugging و learning، ما snapshotهایی مثل: **screenshot**، **DOM snapshot**، **observation payload** را ذخیره می‌کنیم. این داده‌ها: حجم قابل توجه دارند؛ ممکن است تکراری باشند (صفحه‌های مشابه/refresh)؛ باید integrity داشته باشند (tamper-proof تا حدی)؛ باید با event trace قابل ارجاع باشند.

اگر snapshotها صرفاً با timestamp یا UUID نام‌گذاری شوند: dedup سخت می‌شود؛ cache کردن سخت می‌شود؛ تضمین اینکه "این ref واقعاً همان محتواست" نداریم؛ replay ممکن است با داده‌های اشتباه یا جابه‌جا شده انجام شود.

## Decision

Snapshotها با رویکرد **content-addressed** ذخیره می‌شوند:

- شناسه‌ی ref بر اساس **sha256(content)** تولید می‌شود.
- eventها فقط ref را حمل می‌کنند: shot_sha256_<first16>، dom_sha256_<first16>، obs_sha256_<first16>.

**قواعد کلیدی:**

- اگر دو snapshot محتوای یکسان داشته باشند، ref یکسان می‌شود → dedup طبیعی.
- loader می‌تواند integrity را با re-hash verify کند.
- mapping hash → path در artifact store مدیریت می‌شود.

## Consequences

### Positive

- **Dedup و کاهش storage:** صفحات/DOMهای تکراری دوباره ذخیره نمی‌شوند.
- **Integrity و اعتماد به replay:** ref نشان‌دهنده‌ی محتواست؛ replay deterministic‌تر می‌شود.
- **Caching ساده:** ref ثابت است، cache hit rate بالا می‌رود.
- **تسهیل debugging:** با ref ثابت، می‌توان snapshot را سریع پیدا کرد.

### Negative / Costs

- هزینه محاسبه hash: باید hash برای فایل‌ها گرفته شود (برای screenshot/DOM).
- GC و lifecycle: باید garbage collection داشته باشیم (hashهایی که دیگر referenced نیستند).
- PII/Privacy: هنوز محتوا ممکن است حساس باشد؛ hash کردن جایگزین retention policy نیست.
- Collision concern (عملاً ناچیز): SHA-256 collision بسیار بعید است، اما در طراحی باید فرض کنیم "عملاً امن" است نه مطلق.

## Alternatives Considered

- **Timestamp-based naming:** ✅ ساده؛ ❌ dedup سخت؛ ❌ integrity ضعیف؛ ❌ cache و replay ضعیف‌تر.
- **UUID-only references:** ✅ ساده و unique؛ ❌ هیچ ارتباطی با محتوا ندارد؛ ❌ dedup و integrity از بین می‌رود.
- **Store snapshots in DB:** ✅ یکجا؛ ❌ هزینه و performance issues برای blobهای بزرگ؛ ❌ dedup و caching سخت‌تر.

**نتیجه:** content-addressed refs بهترین trade-off برای replay و storage است.

## Notes / Follow-ups

- فرمت ref و مسیر ذخیره در [docs/artifact-store.md](../artifact-store.md) مشخص می‌شود.
- باید یک index سبک داشته باشیم: hash → file path، content type (png/html/json).
- garbage collection: بر اساس referenced refs در event log یا metadata DB؛ retention window برای snapshotها تعریف شود.
- برای امنیت/حریم خصوصی، docs/security-and-privacy.md باید مشخص کند چه snapshotهایی ذخیره می‌شوند و چگونه حذف می‌شوند.
