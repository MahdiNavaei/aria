---
title: "Phase 11: Run Detail L2 — Cross-linked Exploration"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-10"]
enables: ["phase-12"]
type: implementation-phase
changelog:
  - v1.1: Step→Timeline filter، Vision evidence history، Reasoning safe summary، Activity→Timeline
---

# فاز ۱۱: Run Detail L2 — Cross-linked Exploration

<div align="center">

**از نمایش به کاوش**

Step ↔ Timeline · Evidence ↔ Event · Safe Summary

</div>

---

## ۱. هدف فاز

ارتقای **L2 Panels** از حالت «نمایش» به **کاوش** — پنل‌ها قابل کلیک و cross-linked با Timeline و Evidence.

---

## ۲. تحویلی‌ها

| # | پنل | ارتقا v1.1 |
|---|-----|------------|
| 1 | Plan Steps | step_id، کلیک→Timeline filter، retries/attempts |
| 2 | Vision | Screenshot history (last 5)، evidence links |
| 3 | Reasoning | Safe summary + Dev mode |
| 4 | Activity | پنجره به Timeline |

---

## ۳. Plan Steps Panel

| ویژگی | توضیح |
|-------|-------|
| **step_id** | برای هر step |
| **کلیک روی step** | Timeline فیلتر شود به همان step_id |
| **Retries/attempts** | هر step اگر retry شده، count نمایش (مهم برای agent) |
| **Collapsed** | «Step 3/7: fill form» |
| **Expanded** | لیست کامل با ✓/▶/⏸ |

---

## ۴. Vision Panel → Evidence History

| ویژگی | توضیح |
|-------|-------|
| **Screenshot history** | Last 5 با timestamp |
| **کلیک thumbnail** | Timeline jump به اولین event مرتبط با همان snapshot (via evidence_refs) |
| **Evidence links** | اگر event به screenshot مربوطه، از Timeline روی thumbnail jump |

**هدف:** Vision دیباگ‌پذیر، نه صرفاً نمایشی.

---

## ۵. Reasoning Panel → Safe Summary + Dev Toggle

| حالت | محتوا |
|------|-------|
| **پیش‌فرض (Safe)** | Reasoning Summary — ۱–۳ bullet «why next» |
| **Dev mode** | trace کامل ReAct (فقط اگر devMode=true) |

**هدف:** جلوگیری از overload کاربر نهایی؛ برای تیم داخلی trace کامل.

---

## ۶. Activity Panel

| ویژگی | توضیح |
|-------|-------|
| **پنجره به Timeline** | Activity = pre-filtered Timeline |
| **Pre-filter** | All یا فقط blockers |
| **دکمه** | «Open full timeline» |
| **Collapsed** | آخرین ۳ event |
| **Expanded** | Timeline کامل (phase-12) |

---

## ۷. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Step click → Timeline filter | Manual |
| 2 | Evidence thumbnail → jump به event | Manual |
| 3 | Reasoning safe summary در حالت normal | Manual |
| 4 | Activity با pre-filter و «Open full timeline» | Manual |
| 5 | Retries/attempts در Plan Steps | Manual |

---

## ۸. Cross-linking Rule

- هر blocker event در Timeline → CTA: Open Chat / Go HITL
- Vision thumbnail ↔ Timeline event (evidence_refs)

---

*مرجع: [phase-00 بخش ۴.۲](../phase-00-ui-redesign.md) · [runs-data-contracts](./runs-data-contracts.md)*
