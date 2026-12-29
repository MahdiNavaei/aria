---
title: "Artifact Store Specification"
version: v1
date: "2026-01-31"
---

# Artifact Store Specification

**Version:** v1 (2026-01-31)

## 1) Purpose

Artifact Store مخزن رسمی داده‌های **غیر-رویدادی** است که باید:

- versioned باشند
- قابل review/diff باشند (خصوصاً در GitHub)
- برای replay و learning قابل استفاده باشند
- خارج از Kafka نگهداری شوند (refs-only events)

## 2) Artifact Categories

### 2.1 Knowledge Artifacts (قابل reuse)

این‌ها "دارایی‌های یادگرفته‌شده" هستند:

- **Skills:** macroهای اجرایی (sequence از capabilityها)، اغلب domain-specific
- **Policies:** قوانین guard/route/safety، global یا domain-specific
- **UIRefs:** semantic anchors با multi-locator، learnable از human/vision
- **Selectors (optional):** locator packs یا locator strategies که از UIRef جدا نگهداری می‌شوند

### 2.2 Runtime Artifacts (برای replay/debug/learning)

وابسته به run هستند:

- **Observations:** خلاصه وضعیت محیط + metadata؛ معمولاً JSON و می‌تواند به snapshotها ref بدهد
- **Snapshots:** screenshot؛ DOM snapshot (html)؛ (اختیاری) accessibility tree snapshot

## 3) Storage Backends

### 3.1 MVP Mode (Local + Git) — تصمیم MVP

**در MVP فقط از این حالت استفاده می‌شود:**

- **مسیر:** `artifacts/` در repo (یا کنار repo).
- **Knowledge Artifacts (skills، policies، ui_refs، selectors):** داخل Git و در مسیر `artifacts/` نگهداری می‌شوند تا PR review و versioning ممکن باشد.
- **Snapshotها (screenshot، DOM، observations):** **خارج از repo** نگهداری می‌شوند (مثلاً پوشهٔ لوکال `artifacts/snapshots/` که در `.gitignore` است، یا مسیر موقت با retention کوتاه). در MVP snapshotها داخل Git commit نمی‌شوند تا repo سنگین نشود.
- **جمع‌بندی:** MVP = Local + Git برای Knowledge Artifacts؛ Snapshots فقط لوکال و خارج از Git.

### 3.2 Local Object Store (MinIO) + Git hybrid (پس از MVP)

skills/policies/ui_refs در Git؛ snapshots/observations در MinIO.

- **Pros:** هم review داری هم storage scalable.
- **Cons:** نیاز به config و credentials لوکال.

## 4) Folder Layout & Naming Convention

### 4.1 Root Structure

```text
artifacts/
  skills/v1/...
  policies/v1/...
  ui_refs/v1/...
  selectors/v1/...
  observations/v1/...
  snapshots/v1/...
```

### 4.2 Scope Segmentation

Artifacts می‌توانند: **global/** باشند (قابل استفاده در همه جا)؛ **domain/<domain>/** باشند (مثلاً greenhouse/lever)؛ (اختیاری) **page_signature/** برای محدود کردن reuse.

### 4.3 Canonical Filenames

قاعده پیشنهادی: **&lt;type&gt;__&lt;semantic_or_name&gt;__&lt;date&gt;__&lt;shortid&gt;.&lt;ext&gt;**

مثال‌ها:

- skill__apply_greenhouse_simple__20260131__f91d2a.yaml
- policy__captcha_requires_human__20260131__91aa0f.yaml
- ui_ref__apply_button__pageSig_7b91__20260131__7a2c.yaml

**Rules:** همه lowercase؛ جداکننده: __؛ بدون فاصله؛ domain در مسیر، نه در filename.

## 5) Reference Formats (artifact_ref / snapshot_ref)

### 5.1 Supported URI Schemes

- Local file: `file://artifacts/ui_refs/v1/domain/boards.greenhouse.io/ui_ref__apply_button__...yaml`
- Object store: `s3://agentic-artifacts/snapshots/v1/sessions/.../screenshot__...png`

### 5.2 Snapshot Refs (Content-Addressed)

برای snapshotها ref باید content-addressed باشد (ADR-008): **shot_sha256_&lt;first16&gt;**، **dom_sha256_&lt;first16&gt;**، **obs_sha256_&lt;first16&gt;**.

**Contract:** ref باید بتواند به مسیر فیزیکی resolve شود (loader mapping)؛ integrity check با re-hash باید ممکن باشد.

## 6) Artifact Lifecycle (Learning → Stable)

### 6.1 States

- **learned:** از human correction یا traces تولید شده؛ ممکن است noisy باشد
- **validated:** حداقل N بار موفقیت در replay/real-run؛ conflictها با policyها بررسی شده
- **stable:** ready برای reuse عمومی؛ تغییرات روی آن با review انجام می‌شود

### 6.2 Promotion Rules (نمونه)

- **UIRef:** learned → validated اگر 3 بار در domain/pageSig موفق resolve شد
- **Skill:** learned → validated اگر success rate > 80% در golden traces
- **Policy:** validated → stable اگر false-positive پایین باشد و safety regression ندهد

## 7) Retention & Privacy

### 7.1 Data Minimization

eventها نباید PII خام حمل کنند؛ snapshotها ممکن است PII داشته باشند → ذخیره با محدودیت.

### 7.2 Retention Defaults (پیشنهادی)

- **snapshots:** کوتاه‌مدت (مثلاً 7–30 روز) یا فقط برای runهای منتخب
- **observations:** متوسط (مثلاً 30–90 روز)
- **skills/policies/ui_refs:** بلندمدت و versioned

### 7.3 Deletion Workflow

حذف یک session باید شامل: حذف فایل‌های snapshot و observation مرتبط؛ invalidate کردن refs (اگر index داری)؛ حفظ حداقلی metadata فقط در صورت نیاز.

## 8) Access & Integrity

- artifact store باید read-after-write قابل اتکا باشد
- در object store باید bucket policy/ACL روشن باشد
- برای snapshots: verify hash هنگام load

## 9) Operational Notes

- **Artifact Index (اختیاری ولی توصیه‌شده):** نگهداری mapping ref → path/metadata؛ کمک به GC و search.
- **Garbage Collection:** حذف snapshotهایی که دیگر referenced نیستند؛ یا حذف بر اساس retention window.

## 10) Appendix: Artifact Type Summary

| Artifact Type   | Format | Where        | Produced by           | Used by                 |
|-----------------|--------|--------------|------------------------|-------------------------|
| Skill           | YAML   | skills/      | Learning / Human demo  | Brain                   |
| Policy          | YAML   | policies/    | Learning / Manual      | Brain                   |
| UIRef           | YAML   | ui_refs/     | Learning / Human/Vision| Hand                    |
| Selector        | JSON   | selectors/   | Learning               | Hand                    |
| Observation     | JSON   | observations/| Hand                   | Brain/Replay/Learning    |
| Snapshot (shot/dom) | PNG/HTML | snapshots/ | Hand                   | Replay/Eye              |
