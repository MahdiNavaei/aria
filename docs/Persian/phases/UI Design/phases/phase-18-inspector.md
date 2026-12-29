---
title: "Phase 18: Inspector Page — Trace-Grade Explorer"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Why NOT ساختارمند، Saved Searches، Compare قابل دفاع، Replay source of truth
---

# فاز ۱۸: Inspector — Trace-Grade Explorer

<div align="center">

**Why NOT ساختارمند · Saved Searches · Compare ۳ محور · Replay از Timeline**

Pivot به timeline و evidence — هم‌راستا با observability

</div>

---

## ۱. هدف فاز

ارتقای **Inspector** به **trace-grade** — Why NOT ساختارمند، Saved Searches، Compare قابل دفاع، Replay با source of truth مشخص.

---

## ۲. Why NOT — مدل ساختارمند (ثابت)

| فیلد | توضیح |
|------|-------|
| `attempted_action` | اکشن تلاش‌شده |
| `result` | NOT_EXECUTED / EXECUTED_WITH_WARN / FAILED |
| `primary_constraint` | trust gate / missing input / navigation blocked |
| `required_input` | HITL / clarification / approval |
| `evidence_refs` | event_id, snapshot_id, url, selector |
| `correlation` | trace_id, span_id |

**هدف:** pivot از Inspector به timeline و evidence — هم‌راستا با correlation در observability.

---

## ۳. Saved Searches / Saved Filters (local)

| ویژگی | توضیح |
|-------|-------|
| **Save query** | run/trace/action string |
| **Save filters** | result, constraint, plugin |
| **ذخیره‌سازی** | localStorage (مثل Temporal Web UI) |

Inspector بدون Saved queries بعداً کند می‌شود.

---

## ۴. Compare Runs — ۳ محور ثابت

| محور | محتوا |
|------|-------|
| **Plan diff** | steps, attempts |
| **Gating diff** | trust gate, approvals |
| **Evidence diff** | screenshot markers, key events |

**خروجی نهایی:** «Run B succeeded because …» (۱–۲ bullet) — برای ارائه پروژه طلایی.

---

## ۵. Replay — Source of Truth

| قانون | توضیح |
|-------|-------|
| **Source** | Replay از **timeline events** تغذیه می‌کند (نه حدس از UI state) |
| **هر frame** | snapshot closest, active step, last action, blockers |
| **View-only** | اگر backend replay کامل ندارد — از timeline events |

---

## ۶. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | Inspector Page | `app/inspector/page.tsx` |
| 2 | WhyNotResults | با مدل ساختارمند |
| 3 | CompareRunsModal | ۳ محور + «succeeded because» |
| 4 | ReplayControls | از timeline events |
| 5 | SavedSearches | `molecules/saved-searches.tsx` |
| 6 | Developer mode | L4 Raw log |

---

## ۷. API

- `GET /api/why-not/trace/:id` — خروجی با مدل ساختارمند
- `GET /api/why-not/:action`
- `POST /api/replay`, `GET /api/replay/:trace_id`

---

## ۸. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Why NOT با فیلدهای ساختارمند | Manual |
| 2 | Saved Search ذخیره/لود | Manual |
| 3 | Compare با ۳ محور + «succeeded because» | Manual |
| 4 | Replay از timeline events | Manual |
| 5 | [Open Run] [Open Inbox] — No dead ends | Manual |

---

*مرجع: [phase-00 بخش ۴.۷](../phase-00-ui-redesign.md#۴۷-inspector-inspector--trace-explorer)*
