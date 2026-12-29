---
title: "Phase 20: WebSocket → Inbox Integration"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-08", "phase-13"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Connection lifecycle، Idempotency با event_id، Re-sync بعد reconnect، Ownership rule
---

# فاز ۲۰: WebSocket → Inbox Integration

<div align="center">

**Singleton Manager · State Machine · Idempotency · Re-sync · Server Source of Truth**

هیچ چیز گم نشه — دوباره‌کاری نشه

</div>

---

## ۱. هدف فاز

اتصال **WebSocket** به **Inbox** با **Connection lifecycle** مشخص، **Idempotency** واقعی، **Re-sync** بعد reconnect، و **Ownership** rule.

---

## ۲. Connection Lifecycle Contract

| الزام | توضیح |
|-------|-------|
| **Manager واحد** | Singleton برای WS |
| **State machine** | connected / reconnecting(backoff) / disconnected / delayed |
| **Publish** | state به UI (ConnectionBar) |

Best-practice برای پایداری realtime.

---

## ۳. Idempotency — event_id اجباری

| الزام | توضیح |
|-------|-------|
| **هر WS event** | باید `event_id` داشته باشد |
| **Client** | `seenEventIds` (LRU) — تکراری‌ها ignore |
| **هدف** | reconnect + burst — بدون duplicate |

---

## ۴. Re-sync بعد Reconnect (خیلی مهم)

بعد از reconnect صرفاً ادامه stream کافی نیست:

| Sync | Endpoint |
|------|----------|
| 1 | `GET /api/inbox?status=open` |
| 2 | `GET /api/overview` |
| 3 | (اختیاری) `GET /api/runs?status=active` |

اگر چند event در قطعی از دست رفت، UI درست شود.

---

## ۵. Ownership Rule — Server Source of Truth

| قانون | رفتار |
|-------|-------|
| **Backend می‌فرستد** | `inbox.item_created` / `inbox.item_updated` |
| **Client** | از `clarification.requested` آیتم **نسازد** — فقط **patch** کند |
| **Backend نمی‌فرستد** | Client fallback: از `clarification.requested` مستقیم InboxItem بسازد |

جلوگیری از تضاد و دوباره‌کاری.

---

## ۶. Event → InboxItem (به‌روز)

| رویداد | InboxItem type | dedupe_key | Ownership |
|--------|----------------|------------|-----------|
| `inbox.item_created` | از payload | — | Server — client فقط add |
| `inbox.item_updated` | — | — | Server — client فقط patch |
| `clarification.requested` | clarification | `clarification:{request_id}` | Fallback اگر server نفرستاد |
| `hitl.requested` | hitl | `hitl:{id}` | Fallback |
| `plan.approval_required` | approval | `approval:{task_id}` | Fallback |
| `task.failed` | failure | `failure:{run_id}` | Fallback |

---

## ۷. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | WS Manager (singleton) | `lib/websocket/manager.ts` |
| 2 | WS Handlers | `lib/websocket/handlers.ts` |
| 3 | seenEventIds (LRU) | در manager یا store |
| 4 | reSyncAfterReconnect | `lib/websocket/re-sync.ts` |
| 5 | inbox-store | با ownership logic |

---

## ۸. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | State machine: connected/reconnecting/disconnected/delayed | Manual |
| 2 | event_id → seenEventIds → ignore duplicate | Manual |
| 3 | Reconnect → re-sync (inbox, overview) | Manual |
| 4 | inbox.item_created → client فقط add | Manual |
| 5 | clarification.requested fallback وقتی server نفرستاد | Manual |

---

*مرجع: [phase-00 بخش ۵](../phase-00-ui-redesign.md#بخش-۵-معماری-real-time)*
