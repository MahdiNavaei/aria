---
title: "Phase 08: Inbox Page — صندوق ورودی عملیاتی"
version: v2.0
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06", "phase-07"]
enables: ["phase-13", "phase-20"]
type: implementation-phase
changelog:
  - v2.0: Dedupe/Bundling/Threading، Severity یک‌دست، snoozedUntil، Undo/Audit، Filters شفاف، Evidence-first، CTA استاندارد، 2-click دقیق، WS burst/out-of-order
---

# فاز ۰۸: Inbox Page — محصولی (نه دمویی)

<div align="center">

**Threaded · Deduped · Evidence-first · Action-safe**

تفاوت Inbox دمویی با Inbox محصولی

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Inbox** (`/inbox`) به‌عنوان **router تصمیم** — Threaded، Deduped، Evidence-first، با CTAهای استاندارد و قابل برگشت.

---

## ۲. Dedupe / Bundling / Threading

### ۲.۱ Dedupe Rule

| قانون | رفتار |
|-------|-------|
| **همان dedupeKey ظرف X دقیقه** | آیتم جدید نساز → همان آیتم را `updatedAt` کن و **counter** بده |
| **X** | ۵ دقیقه (قابل تنظیم) |

**هدف:** جلوگیری از نابودی Inbox با event burst.

### ۲.۲ Bundling / Threading

اگر یک Run چند clarification پشت‌سرهم داد:

```
Run #218 — 3 clarifications  [▼ expand]
  ├── "choose title" (2m ago)
  ├── "which company?" (1m ago)
  └── "apply now?" (now)
```

- **Inbox:** یک «Thread» نشان بده با expand → لیست داخلی
- **DetailPanel:** «Related items (n)» نمایش بده

---

## ۳. InboxItem Schema (کامل)

```typescript
interface InboxItem {
  id: string;
  type: "clarification" | "hitl" | "approval" | "failure";
  severity: "low" | "medium" | "high" | "critical";  // یک‌دست با Filters
  status: "open" | "snoozed" | "resolved";
  createdAt: string;
  updatedAt: string;
  snoozedUntil?: string;   // ISO timestamp — snooze بدون این عملی نیست
  assignedTo?: "me" | string;
  runId?: string;
  taskId?: string;
  title: string;
  summary: string;
  ctas: Array<{ label: string; action: string; href?: string }>;
  dedupeKey: string;
  count?: number;          // برای dedupe — چند بار همان event آمده
  relatedIds?: string[];  // برای threading
}
```

### ۳.۱ Severity Mapping Rule

| type | severity پیش‌فرض |
|------|-------------------|
| HITL | critical |
| Clarification | medium (یا warn اگر بخواهی info/warn/error) |
| Failure | high یا critical (بسته به recoverable) |
| Approval | medium یا high |

**یک‌دستی:** Filters و Schema هر دو `low | medium | high | critical`.

---

## ۴. State Model — snoozed و Default View

| فیلد | نقش |
|------|-----|
| `snoozedUntil` | تا کی snoozed — بدون این snooze عملی نیست |
| `assignedTo` | "me" یا آینده |
| `updatedAt` | برای dedupe و audit |

**قانون Default View:** فقط `open` و `snoozed` که `snoozedUntil` گذشته (expired) را نشان بده.

---

## ۵. Actions — قابل برگشت / قابل Audit

| عمل | رفتار |
|-----|-------|
| **Resolve** | `resolveItem(id)` + API — بعد: **Toast با [Undo]** (۵–۱۰ ثانیه) |
| **Snooze** | 5m / 30m / 1h → `snoozedUntil` set |
| **Assign** | به «Me» |
| **Audit note** | (فقط hitl/approval) فیلد کوچک اختیاری در DetailPanel — کنار Resolve ارسال شود |

---

## ۶. Filters — شفاف و عملی

| فیلتر | گزینه‌ها | توضیح |
|-------|----------|-------|
| **Severity** | low, medium, high, critical | یک‌دست با Schema |
| **Age** | 1h, 24h, 7d | — |
| **Source** | **Actor:** Brain / Eye / Hand / System / User **یا** **Plugin:** Jobs / LinkedIn / … | شفاف — نه «Run» |
| **Run** | **Searchable combobox** | نه dropdown صرف — runId زیاد می‌شود |

---

## ۷. DetailPanel — Evidence-first

**هدف:** کاربر سریع‌تر تصمیم بگیرد — چرا این آیتم ایجاد شده و شواهدش چیست.

| بلوک | محتوا |
|------|-------|
| **Evidence** | لینک به آخرین screenshot مرتبط (اگر هست) |
| | لینک به eventIdها |
| **Block reason** | یک خط |
| **Recommended action** | یک خط |
| **Related items** | (n) — برای threading |
| **Activity context** | last 5 events (موجود) |
| **Audit note** | فیلد اختیاری (hitl/approval) |

---

## ۸. CTAها — استاندارد و action-safe

| type | Primary CTA | Secondary CTA |
|------|-------------|---------------|
| **clarification** | Open Chat | Open Run |
| **hitl** | Go HITL | Open Run |
| **failure** | Open Inspector | Open Run |
| **approval** | Review Plan | Open Run |

Inbox = **router تصمیم** — نه فقط لیست.

---

## ۹. 2-Click — تعریف دقیق (قابل تست QA)

| type | Click 1 | Click 2 |
|------|---------|---------|
| **Clarification** | Open Chat | انتخاب chip (یا Enter) |
| **HITL** | Go HITL | Approve/Reject |

---

## ۱۰. State Handling — کامل

| State | رفتار |
|-------|-------|
| Loading | Skeleton List + Detail |
| Empty | «No items requiring action» + لینک Dashboard |
| Error | Inline + Retry |
| Optimistic resolve | آیتم فوراً حذف، rollback اگر API fail |
| **WS disconnected** | «Live paused» + [Refresh] CTA |
| **Out-of-order** | اگر item برای run ناشناخته آمد → باز هم ساخته شود (با `runId` placeholder) |
| **WS burst** | Dedupe + Threading |

---

## ۱۱. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | InboxPage | `app/inbox/page.tsx` | صفحه |
| 2 | InboxQueue | `organisms/inbox-queue.tsx` | List + Detail + Thread |
| 3 | InboxItemRow | `molecules/inbox-item-row.tsx` | با Thread expand |
| 4 | InboxDetailPanel | `organisms/inbox-detail-panel.tsx` | Evidence-first + Audit note |
| 5 | inbox-store | `stores/inbox-store.ts` | Dedupe، Threading، Undo |
| 6 | InboxThread | `molecules/inbox-thread.tsx` | Run #218 — n items (expand) |

---

## ۱۲. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Dedupe: همان dedupeKey در X min → counter | Manual |
| 2 | Thread: چند clarification از یک Run → یک Thread | Manual |
| 3 | Severity یک‌دست در Schema و Filters | Grep |
| 4 | snoozedUntil + default view فقط open + expired | Manual |
| 5 | Resolve + Undo toast | Manual |
| 6 | Audit note برای hitl/approval | Manual |
| 7 | DetailPanel Evidence-first | Manual |
| 8 | CTAها مطابق جدول type | Manual |
| 9 | 2-click مطابق تعریف (QA testable) | Manual |
| 10 | WS disconnected: «Live paused» | Manual |
| 11 | Out-of-order: runId placeholder | Manual |

---

## ۱۳. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| Inbox بدون dedupe در burst | Dedupe rule |
| چند clarification پراکنده | Threading |
| Severity متناقض | یک‌دست + Mapping |
| Snooze بدون زمان | snoozedUntil |
| Resolve بدون Undo | Undo toast |
| Source مبهم | Actor یا Plugin |
| Run dropdown برای داده زیاد | Searchable combobox |
| DetailPanel فقط activity | Evidence-first |
| CTA generic | CTA استاندارد per type |

---

*مرجع: [phase-00 بخش ۲.۶](../phase-00-ui-redesign.md#بخش-۲۶-ops-inbox-صندوق-ورودی-عملیاتی) · [phase-01 Inbox](../phase-01-ui-implementation-spec.md)*
