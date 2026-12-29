---
title: "Phase 09: Runs List → Runs Explorer"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: ["phase-10"]
type: implementation-phase
changelog:
  - v1.1: Runs Explorer — Saved Views، Quick Peek، Row actions هوشمند، RunSummary v1.1
---

# فاز ۰۹: Runs Explorer

<div align="center">

**از لیست به تریاژ — محل ورود سریع به علت**

Saved Views · Quick Peek · Row Actions · Action Required

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Runs Explorer** (`/runs`) — محل تریاژ و ورود سریع به علت. نه صرفاً جدول، بلکه **triage station**.

**مرجع Data Contract:** [runs-data-contracts.md](./runs-data-contracts.md) — RunSummary v1.1

---

## ۲. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | RunsExplorerPage | `app/runs/page.tsx` | صفحه |
| 2 | RunsTable | `organisms/runs-table.tsx` | جدول با ستون‌های عملیاتی |
| 3 | RunRow | `molecules/run-row.tsx` | با Quick Peek trigger |
| 4 | QuickPeekDrawer | `organisms/quick-peek-drawer.tsx` | hover/click panel |
| 5 | SavedViews | `molecules/saved-views.tsx` | ذخیره/لود فیلترها |
| 6 | useRunsList | `hooks/use-runs.ts` | TanStack Query |

---

## ۳. Saved Views (Local-first)

| ویژگی | توضیح |
|-------|-------|
| **ذخیره** | فیلترهای فعلی + search + sort |
| **لود** | کلیک روی Saved View → اعمال |
| **مدیریت** | Rename / Delete |
| **ذخیره‌سازی** | localStorage (v1.1) — API deferred |

**الگو:** Temporal، Datadog — فیلترهای پرکاربرد مثل «Blocked + ACT»، «Failed last 24h»، «Needs HITL».

---

## ۴. ستون‌ها / چیپ‌های عملیاتی

| ستون | منبع | توضیح |
|------|------|-------|
| Run ID | `runId` | + trace_id_short + Copy |
| Status | `status` | idle, running, blocked, completed, failed |
| Goal | `goal` | خلاصه |
| Action required | `action_required` | چیپ: Clarification / HITL / Approval / Failure / None |
| Blocked reason | `blocked_reason` | truncate + tooltip |
| Plugin | `plugin` | LinkedIn, Indeed, … |
| Started | `started_at` | |
| Last event age | `last_event_at` | «12s ago» — Run زنده یا گیر کرده؟ |
| Trust | `trust` | |
| Actions | — | Row actions هوشمند |

---

## ۵. Row Actions هوشمند

| شرط | Primary CTA | Secondary |
|-----|-------------|-----------|
| blocked + clarification | Open Chat | Open Run |
| blocked + hitl | Go HITL | Open Run |
| blocked + approval | Review Plan | Open Run |
| failed | **Open Inspector (Why NOT)** | Open Run |
| running / بقیه | Open Run | Open Inspector |

---

## ۶. Quick Peek (Preview Drawer)

با hover یا کلیک روی row:

| محتوا | منبع |
|-------|------|
| آخرین screenshot | thumbnail |
| Last 5 timeline events | events |
| CTAs | Open Chat / Go HITL / Open Inspector |

**هدف:** تصمیم بدون رفتن به Run Detail.

---

## ۷. API

```
GET /api/runs?status=&q=&limit=&cursor=&view=
```

خروجی با **RunSummary v1.1**.

*(اختیاری) GET/POST /api/runs/views برای saved views server-side — v1.1 فقط localStorage.*

---

## ۸. State Handling

| State | رفتار |
|-------|-------|
| Loading | Skeleton table |
| Empty | «No runs yet» |
| Error | Inline + Retry |

---

## ۹. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Saved View ذخیره/لود می‌شود | Manual |
| 2 | Row با action_required صحیح CTA درست | Manual |
| 3 | Last event age برای active/blocked | Manual |
| 4 | Quick Peek با screenshot + events + CTAs | Manual |
| 5 | Failed → Open Inspector primary | Manual |

---

## ۱۰. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| فقط [Open] برای همه | Row actions هوشمند |
| بدون Quick Peek | Preview drawer |
| فیلترها هر بار دستی | Saved Views |
| Failed بدون Inspector | Open Inspector primary |

---

*مرجع: [phase-00 بخش ۴.۲](../phase-00-ui-redesign.md) · [runs-data-contracts](./runs-data-contracts.md)*
