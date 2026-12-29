---
title: "Phase 12: Run Detail Timeline — Trace-Grade"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-11"]
enables: []
type: implementation-phase
changelog:
  - v1.1: View modes، Grouping، TimelineEvent v2، Dynamic Jump، Event Drawer، Saved filters، Virtualization
---

# فاز ۱۲: Run Detail Timeline — Trace-Grade

<div align="center">

**سطح جزئیات متغیر · Noise control · Evidence · Jump هوشمند**

الگوی Temporal / Sentry / OpenTelemetry

</div>

---

## ۱. هدف فاز

ارتقای **Timeline** به **trace-grade** — schema قوی، view modes، noise control، jump هوشمند، Run↔Inbox↔Inspector loop بسته.

**مرجع Data Contract:** [runs-data-contracts.md](./runs-data-contracts.md) — TimelineEvent v2

---

## ۲. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | RunTimeline | `organisms/run-timeline.tsx` | Timeline با view modes |
| 2 | JumpAnchors | `molecules/jump-anchors.tsx` | دینامیک + Latest blocker |
| 3 | TimelineEventRow | `molecules/timeline-event-row.tsx` | با TimelineEvent v2 |
| 4 | EventDetailDrawer | `organisms/event-detail-drawer.tsx` | کلیک روی event |
| 5 | TimelineGroup | `molecules/timeline-group.tsx` | Grouping expandable |

---

## ۳. View Modes

| Mode | محتوا |
|------|-------|
| **Compact** | فقط key events (blockers, failures, step boundaries) |
| **Timeline** | حالت فعلی |
| **Full history** | همه events + attributes |

**هدف:** PM/دمو قابل فهم، مهندسی برای دیباگ.

---

## ۴. Noise Control — Grouping / Collapse

| گروه | مثال |
|------|------|
| tool calls (n) | expandable |
| dom actions (n) | expandable |
| vision observations (n) | expandable |
| retries (n) | expandable |

«کمتر ولی باکیفیت‌تر» بهتر از نویز زیاد.

---

## ۵. TimelineEvent v2 Schema

```typescript
interface TimelineEvent {
  event_id: string;
  ts: string;
  actor: "brain" | "eye" | "hand" | "user" | "system";
  kind: "plan" | "vision" | "action" | "gate" | "error" | "info";
  severity: "low" | "medium" | "high" | "critical";
  step_id?: string;
  summary: string;
  duration_ms?: number;
  evidence_refs?: Array<{ type: "snapshot"|"url"|"selector"|"artifact"; id: string }>;
  cta?: { primary: "open_chat"|"go_hitl"|"open_inbox"|"open_inspector"|"open_run"; ref?: string };
}
```

**Fallback:** اگر backend v2 کامل نداد: `kind="info"`, `severity="medium"`, `evidence_refs=[]`.

---

## ۶. Dynamic Jump Anchors

| Anchor | رفتار |
|--------|-------|
| **ثابت** | Clarification, HITL, Failure, Plan approved |
| **جدید** | Jump to latest blocker |
| **جدید** | All blockers (n) ▾ — لیست با timestamp |

---

## ۷. Event Detail Drawer

با کلیک روی event:

| محتوا | توضیح |
|-------|-------|
| event_id, actor, kind, step_id, duration | |
| evidence links | لینک به snapshot/url |
| CTA | Open Chat / Go HITL / Open Inspector |

---

## ۸. Saved Filters (Timeline)

- ذخیره فیلترهای timeline (actor/kind/step) در localStorage
- مثل Saved Views، در سطح timeline

---

## ۹. Performance Contracts

| الزام | پیاده‌سازی |
|-------|------------|
| **Virtualization** | لیست طولانی |
| **Cursor pagination** | + prefetch صفحه بعد |
| **Jump to time** | اگر timeline بزرگ شد |

---

## ۱۰. Run ↔ Inbox ↔ Inspector Loop (بسته)

| قانون | الزام |
|-------|-------|
| **هر blocked در Run Detail** | لینک به Inbox item + لینک به اولین event مرتبط در Timeline |
| **هر failed** | CTA اصلی → Inspector |
| **Inspector** | back-link به همان event و همان run |
| **هر blocker event** | CTA: Open Chat / Go HITL |

**No dead ends.**

---

## ۱۱. API

```
GET /api/runs/:id/timeline?cursor=&view=&actor=&kind=
```

---

## ۱۲. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Compact/Full modes تعداد eventها را تغییر می‌دهند | Manual |
| 2 | Latest blocker jump کار می‌کند | Manual |
| 3 | Group collapse/expand | Manual |
| 4 | Event drawer evidence را نشان می‌دهد | Manual |
| 5 | Saved filters در localStorage | Manual |
| 6 | Virtualization برای لیست طولانی | Manual |

---

## ۱۳. Backward Compatibility

| مورد | Fallback |
|------|----------|
| TimelineEvent v2 ناقص | kind="info", severity="medium", evidence=[] |
| blocked_inbox_item_id نبود | CTA به /inbox کلی |
| Saved filters | فقط localStorage |

---

*مرجع: [phase-00 بخش ۴.۲](../phase-00-ui-redesign.md) · [runs-data-contracts](./runs-data-contracts.md)*
