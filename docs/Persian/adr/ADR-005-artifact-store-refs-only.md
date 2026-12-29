---
title: "ADR-005: Artifact Store خارج از Event Bus (Refs-only Events)"
status: Accepted
date: "2026-01-31"
owners: Platform/Learning
---

# ADR-005: Artifact Store خارج از Event Bus (Refs-only Events)

**Status:** Accepted  
**Date:** 2026-01-31  
**Owners:** Platform/Learning

## Context

سیستم event-sourced است و Kafka/Redpanda برای trace استفاده می‌شود. اما دو نوع داده داریم:

**Eventها (trace):** کوچک، زیاد، real-time؛ برای join و replay و observability؛ باید سریع منتقل شوند و retention قابل کنترل داشته باشند.

**Artifactها و Snapshotها:** بزرگ‌تر و سنگین‌تر: screenshotها، DOM snapshotها، observation payloadهای مفصل، skill/policy/ui_ref/selector فایل‌ها. نیازمند: versioning، review و diff (خصوصاً در GitHub)، retention/garbage collection، دسترسی تصادفی (random access) و caching.

اگر این داده‌های سنگین را داخل Kafka نگه داریم: هزینه و فشار روی broker بالا می‌رود؛ retention پیچیده می‌شود؛ replay و دسترسی به فایل‌های حجیم ناکارآمد می‌شود؛ migration/versioning دردسرساز می‌شود.

## Decision

Kafka/Redpanda فقط رویدادهای سبک را حمل می‌کند و داده‌های سنگین خارج از آن ذخیره می‌شوند.

**Artifact Store** محل ذخیره‌ی: skills، policies، ui_refs، selectors، observations/snapshots (refs به فایل‌ها)، screenshots/dom snapshots.

**eventها فقط شامل reference هستند:** artifact_ref، screenshot_ref، dom_snapshot_ref، observation_ref.

**Storage options:** MVP: filesystem + Git (قابل PR و review)； Mid: object storage مثل MinIO/S3؛ Full: object storage + metadata DB/index.

## Consequences

### Positive

- **Event bus سبک و سالم می‌ماند:** پیام‌ها کوچک، سریع و قابل مدیریت هستند.
- **Versioning و review آسان:** skill/policy/ui_ref می‌تواند YAML در repo باشد و قابل diff/PR.
- **Replay قابل اتکا:** snapshotها با content-addressed refs (hash) قابل بازخوانی و dedup هستند.
- **Retention بهتر:** می‌توان جداگانه برای eventها و snapshotها سیاست نگهداری تعریف کرد.

### Negative / Costs

- **دو منبع حقیقت:** باید سازگاری بین event refs و artifact store تضمین شود.
- **GC و lifecycle:** نیاز به garbage collection برای snapshotهای قدیمی و artifactهای orphan داریم.
- **Access control و privacy:** snapshotها ممکن است PII داشته باشند و نیازمند retention/masking و deletion workflow هستند.
- **Tooling:** نیاز به artifact index و viewer/loader برای replay داریم.

## Alternatives Considered

- **ذخیره snapshotها داخل Kafka:** ❌ فشار شدید روی broker و storage؛ ❌ کندی و هزینه بالا؛ ❌ نامناسب برای فایل‌های بزرگ (png/html).
- **ذخیره همه چیز در یک DB (Postgres blob):** ✅ یکجا؛ ❌ blob storage در DB به مرور هزینه و performance issues ایجاد می‌کند؛ ❌ versioning/diff بدتر از git/file/object-store.
- **فقط فایل log بدون event bus:** ✅ ساده؛ ❌ real-time consumers و scaling سخت؛ ❌ correlation و replay در multi-worker پیچیده‌تر.

**نتیجه:** Artifact Store جدا با refs در eventها بهترین trade-off است.

## Notes / Follow-ups

- Naming convention و ساختار پوشه‌ها در [docs/artifact-store.md](../artifact-store.md) مشخص می‌شود.
- snapshot refs ترجیحاً content-addressed باشند (sha256).
- باید یک policy برای: retention snapshots، حذف PII، promotion artifacts (learned → validated → stable) تعریف شود.
- learning.artifact events همیشه artifact_ref بدهند، نه payload کامل artifact.
