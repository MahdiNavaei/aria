---
title: "Phase 17: Artifacts Page — Production-minded"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Versioning/Provenance، Diff view، Rollout strategy، Usage metrics
---

# فاز ۱۷: Artifacts Page — Production-minded

<div align="center">

**Provenance · Diff · Rollout · Usage metrics**

بدون provenance، Promote/Rollback ترسناک است

</div>

---

## ۱. هدف فاز

ارتقای **Artifacts** (`/artifacts`) به **production-minded** — Versioning، Provenance، Diff قبل از Promote، Rollout strategy، Usage metrics.

---

## ۲. Versioning + Provenance (کلیدی)

هر Artifact نمایش دهد:

| فیلد | توضیح |
|------|-------|
| **Created from** | کدام run(s) / task(s) |
| **Version history** | v1, v2, … |
| **Last promoted** | توسط whom / when |

**بدون provenance:** Promote/Rollback در عمل ترسناک می‌شود.

---

## ۳. Diff View (قبل از Promote)

| ویژگی | توضیح |
|-------|-------|
| **View diff** | بین نسخه فعلی و نسخه جدید |
| **قبل از Promote** | کاربر ببیند چه تغییر می‌کند |
| **برای** | Policies, Rules, Skills |

حس ابزار واقعی.

---

## ۴. Rollout Strategy

Promote فقط یک دکمه نباشد:

| گزینه | توضیح |
|-------|-------|
| **Promote globally** | اعمال روی همه |
| **Promote to sandbox / dev only** | تست قبل از production |

جلوگیری از خراب کردن سیستم با یک artifact بد.

---

## ۵. Usage Metrics per Artifact

| متریک | توضیح |
|-------|-------|
| **Used in N runs** | تعداد استفاده |
| **Success impact** | +x% (اگر داده داریم) |
| **حداقل** | count استفاده |

خیلی حرفه‌ای دیده می‌شود.

---

## ۶. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | Artifacts Page | `app/artifacts/page.tsx` |
| 2 | ArtifactTabs | Skills \| Policies \| Rules |
| 3 | ArtifactCard v2 | با Provenance, Usage, Diff |
| 4 | PromoteDialog | با Rollout options + Diff |
| 5 | Filter, Sort | — |

---

## ۷. ArtifactCard (کامل)

- عنوان، نوع
- **Confidence**
- **Provenance:** created from run X, last promoted by Y at Z
- **Usage:** used in N runs
- **Version:** v1, v2, …
- [View Diff] [Promote ▾] [Rollback]

---

## ۸. Promote Flow

1. کاربر [Promote] کلیک می‌کند
2. Dialog: [View Diff] + Rollout: [Global] [Sandbox only]
3. تأیید → Promote

---

## ۹. API

- `GET /api/analytics/learning` — artifacts
- `GET /api/artifacts/:id/versions` (پیشنهادی)
- `GET /api/artifacts/:id/diff` (پیشنهادی)
- `POST /api/artifacts/:id/promote` — با param `scope=global|sandbox`
- `POST /api/artifacts/:id/rollback`

---

## ۱۰. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Provenance نمایش داده می‌شود | Manual |
| 2 | Diff قبل از Promote | Manual |
| 3 | Rollout: Global vs Sandbox | Manual |
| 4 | Usage metrics (used in N runs) | Manual |
| 5 | Promote/Rollback کار می‌کند | Manual |

---

## ۱۱. پیشنهادات مشترک (فازهای ۱۳–۱۷)

| قانون | الزام |
|-------|-------|
| **Cross-link** | Chat ↔ Inbox ↔ Run ↔ Inspector — هیچ dead end |
| **Stable IDs + Copy** | run_id, trace_id, inbox_item_id با Copy |
| **Evidence refs** | snapshot/event ids در Chat, HITL, Timeline, Artifacts |
| **Saved Views/Filters** | حداقل local |
| **Audit record** | استاندارد برای HITL |

---

*مرجع: [phase-00 بخش ۴.۶](../phase-00-ui-redesign.md#۴۶-artifacts-artifacts)*
