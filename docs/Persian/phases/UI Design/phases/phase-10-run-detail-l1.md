---
title: "Phase 10: Run Detail L1 — Ops Header کامل"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06", "phase-09"]
enables: ["phase-11"]
type: implementation-phase
changelog:
  - v1.1: لینک Inbox item، Correlation IDs، Build/Model context، Freshness، CTA Matrix
---

# فاز ۱۰: Run Detail L1 — Ops Header

<div align="center">

**قابل اتکا برای Debug و Presentation**

لینک Inbox · Correlation IDs · Build/Model · Freshness

</div>

---

## ۱. هدف فاز

پیاده‌سازی **L1 Summary Strip** به‌عنوان **Ops Header کامل** — کاربر در ۱۰ ثانیه بفهمد وضعیت، context، و **کجا اقدام کند**. قابل اتکا برای debug و ارائه.

**مرجع Data Contract:** [runs-data-contracts.md](./runs-data-contracts.md) — RunContext v1.1

---

## ۲. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | RunDetailPage | `app/runs/[runId]/page.tsx` | صفحه |
| 2 | RunL1SummaryStrip | `organisms/run-l1-summary-strip.tsx` | نوار L1 |
| 3 | RunActions | `organisms/run-actions.tsx` | Pause, Stop, Replay, Inspector |
| 4 | CorrelationIdsBlock | `molecules/correlation-ids-block.tsx` | trace_id + Copy |

---

## ۳. L1 Content Additions

### ۳.۱ لینک مستقیم به Inbox item

اگر blocked:

```
Blocked by: HITL #H-31  [Open Inbox Item]
یا
Blocked by: Clarification #C-14  [Open Inbox Item]
```

- CTA: Open Inbox Item → `/inbox?item=blocked_inbox_item_id`
- جلوی سردرگمی «کجا اقدام کنم؟»

### ۳.۲ Correlation IDs + Copy

قسمت کوچک (collapsible یا tooltip):

| فیلد | نمایش | Copy |
|------|-------|------|
| trace_id | short | ✓ |
| session_id | اگر هست | ✓ |
| browser_session_id | اگر هست | ✓ |

**هدف:** pivot بین run ↔ logs/traces (OpenTelemetry-style).

### ۳.۳ Build / Model / Plugin context

یک خط ریز (یا در «Details ▾»):

```
Agent build: v1.2 | Model: llama-3.1 | Plugin: LinkedIn v0.4
```

برای debug و ارائه — داوران بفهمند سیستم production-minded است.

### ۳.۴ Freshness indicator

```
Last event: 8s ago
```

اگر بیش از threshold (مثلاً 30s): **«Possibly stuck»** (بدون false alarm زیاد).

---

## ۴. CTA Matrix (قانون سفت)

| action_required | Primary CTA | Secondary |
|-----------------|-------------|-----------|
| clarification | Open Chat | Open Run, Open Inbox |
| hitl | Go HITL | Open Run, Open Inbox |
| approval | Review Plan | Open Run, Open Inbox |
| failure | Open Inspector | Open Run |
| none (running) | Open Run | Open Inspector |

---

## ۵. محتوای L1 Strip (کامل)

```
Run #218 — LinkedIn Apply (blocked)
Status: Blocked | Trust: ACT | Started: 10:21 | Latency: 45ms
Blocked by: HITL #H-31  [Open Inbox Item]
Next: "Awaiting HITL decision"
Last event: 8s ago  [Possibly stuck اگر >30s]
[Pause] [Stop] [Replay ▾] [Open Inspector]

Details ▾  trace_id: abc123 [Copy] | Agent v1.2 | Model llama-3.1
```

---

## ۶. State Handling

| State | رفتار |
|-------|-------|
| Run not found | 404 + لینک Runs List |
| Run completed/failed | Read-only، CTA: Open Inspector |
| Run blocked | Highlight Action CTA + لینک Inbox item |

---

## ۷. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | اگر blocked، L1 حتماً لینک Inbox item دارد | Manual |
| 2 | Copy روی trace_id کار می‌کند | Manual |
| 3 | Last event indicator به‌روز می‌شود | Manual |
| 4 | Build/Model/Plugin نمایش داده می‌شود | Manual |
| 5 | Possibly stuck وقتی >30s | Manual |

---

## ۸. No Dead Ends

- هر Run blocked → لینک به Inbox item
- هر Run failed → CTA اصلی Open Inspector

---

*مرجع: [phase-00 بخش ۴.۲](../phase-00-ui-redesign.md) · [runs-data-contracts](./runs-data-contracts.md)*
