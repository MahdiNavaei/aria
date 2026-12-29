---
title: "Phase 14: HITL Center — Enterprise-grade"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06", "phase-08"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Decision record کامل، Timeout/Escalation، Safer alternatives، Evidence-first layout
---

# فاز ۱۴: HITL Center — Enterprise-grade

<div align="center">

**Decision record · Timeout · Safer alternatives · Evidence-first**

قابل دفاع و audit-ready

</div>

---

## ۱. هدف فاز

ارتقای **HITL Center** به سطح **enterprise/ops-grade** — Decision record کامل، Timeout/Escalation، Safer alternatives اجباری، Evidence-first layout.

---

## ۲. Decision Record (Audit واقعی)

برای هر تصمیم ثبت/نمایش:

| فیلد | توضیح |
|------|-------|
| **who** | actor/user |
| **when** | timestamp |
| **what was proposed** | اکشن پیشنهادی agent |
| **what was chosen** | Done/Skip/Abort/Retry |
| **why** | Audit note (اختیاری) |
| **evidence refs** | screenshot/event ids |

این HITL را **قابل دفاع** می‌کند.

---

## ۳. Timeout + Escalation Policy

| پارامتر | مقدار پیشنهادی | رفتار |
|---------|----------------|-------|
| **Timeout** | X دقیقه (قابل config) | اگر تا X دقیقه جواب نیامد |
| **Run behavior** | pause ادامه‌دار / auto-abort / auto-snooze | قابل تنظیم |
| **Escalation** | Inbox critical + Dashboard strip | HITL به Inbox critical ارتقا |

---

## ۴. Safer Alternatives (قانون اجباری)

اگر action **irreversible / payment / credential**:

- **الزام:** alternative باید وجود داشته باشد (مثل Abort/Skip)
- **UI:** همیشه نشان دهد — حتی برای actions کم‌ریسک

---

## ۵. Evidence-first Layout

| المان | موقعیت |
|-------|---------|
| **Screenshot** | نزدیک تصمیم — با highlight اگر موجود |
| **Last 5 events** | مرتبط با این HITL |
| **Evidence refs** | لینک به snapshot/event ids |

**هدف:** کاهش خطای انسانی — شواهد نزدیک تصمیم.

---

## ۶. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | HITL Page | `app/hitl/page.tsx` |
| 2 | HITLDecisionCard v2 | `organisms/hitl-decision-card.tsx` |
| 3 | DecisionRecord | `molecules/decision-record.tsx` |
| 4 | RiskSummary | `molecules/risk-summary.tsx` |
| 5 | Pending List | با timeout indicator |

---

## ۷. Layout HITLDecisionCard

```
┌─────────────────────────────────────────────────────────────────────┐
│ HITL: Run #219 — Captcha detected                                    │
├─────────────────────────────────────────────────────────────────────┤
│ Evidence                                                             │
│ [Screenshot + highlight]  Last 5 events [expand]                     │
├─────────────────────────────────────────────────────────────────────┤
│ Risk: Irreversible — submit form requires human confirmation         │
│ Proposed: Click "I'm not a robot"                                    │
│ Alternatives: [Skip step] [Abort run]  ← همیشه برای irreversible    │
│ Impact: Form will be submitted; 1 job application sent               │
├─────────────────────────────────────────────────────────────────────┤
│ Audit note: [Optional]                                                │
│ [Done] [Skip] [Abort] [Retry]                                        │
├─────────────────────────────────────────────────────────────────────┤
│ Decision record: who, when, what chosen, evidence refs                │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ۸. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Decision record: who, when, what, why, evidence | Manual |
| 2 | Timeout + Escalation | Manual |
| 3 | Irreversible action → Abort/Skip همیشه | Manual |
| 4 | Evidence (screenshot + events) نزدیک تصمیم | Manual |
| 5 | Audit note ذخیره می‌شود | Manual |

---

## ۹. Audit Standard

هر HITL decision = record با: who, when, what proposed, what chosen, why, evidence refs.

---

*مرجع: [phase-00 بخش ۴.۳](../phase-00-ui-redesign.md#۴۳-hitl-center-hitl)*
