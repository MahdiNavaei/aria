---
title: "Phase 23: Migration & Cutover"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-07", "phase-22"]
enables: []
type: implementation-phase
changelog:
  - v1.1: Canary rollout، Cutover monitoring، Data contract freeze
---

# فاز ۲۳: Migration & Cutover — Production-grade

<div align="center">

**Canary · Monitoring · Data Contract Freeze**

واقعاً production-grade

</div>

---

## ۱. هدف فاز

اجرای **مهاجرت** با **Canary rollout**، **Cutover monitoring**، و **Data contract freeze** — برای real-time stability.

---

## ۲. Canary Rollout (حتی داخلی)

| مرحله | درصد | توضیح |
|-------|------|-------|
| 1 | 10% | تست اولیه |
| 2 | 50% | نیمه |
| 3 | 100% | Cutover کامل |

**Rollback criteria:**
- Error rate بالا رفت → revert
- WS disconnect rate بالا رفت → revert

---

## ۳. Cutover Monitoring (نه فقط تست دستی)

| متریک | توضیح |
|-------|-------|
| **Client errors** | ثبت و مانیتور |
| **WS reconnect** | شمارش |
| **Latency** | endpoints مهم: overview, inbox, runs |

---

## ۴. Data Contract Freeze (قبل از Cutover)

| الزام | زمان |
|-------|------|
| **Freeze** | WS event schema، InboxItem، TimelineEvent |
| **قبل از** | یک هفته/چند روز قبل cutover |
| **هدف** | هیچ تغییر لحظه‌آخری — real-time stability |

---

## ۵. تحویلی‌ها

| # | تحویلی | توضیح |
|---|--------|-------|
| 1 | Feature flag | `NEXT_PUBLIC_UI_V2` |
| 2 | Canary config | 10% → 50% → 100% |
| 3 | Monitoring | client errors، WS reconnect، latency |
| 4 | Data contract freeze | سند + تاریخ |
| 5 | Rollback plan | با criteria |
| 6 | Documentation | راهنمای مهاجرت |

---

## ۶. Cutover Checklist (به‌روز)

| # | اقدام |
|---|-------|
| 1 | Data contract freeze (۱ هفته قبل) |
| 2 | Feature flag فعال |
| 3 | Canary 10% → مانیتور |
| 4 | Canary 50% → مانیتور |
| 5 | تست تمام صفحات |
| 6 | تست WebSocket → Inbox |
| 7 | تست 2-click flow |
| 8 | Cutover 100% |
| 9 | مانیتور: errors، WS reconnect، latency |
| 10 | Rollback اگر criteria |

---

## ۷. Rollback Criteria

| شرط | اقدام |
|-----|-------|
| Error rate > X | Revert |
| WS disconnect rate > Y | Revert |
| Latency overview > Z ms | بررسی |

---

## ۸. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Feature flag کار می‌کند | Manual |
| 2 | Canary 10% → 50% → 100% | Manual |
| 3 | Monitoring ثبت می‌شود | Manual |
| 4 | Data contract freeze قبل cutover | Doc |
| 5 | Rollback با criteria تست شده | Manual |

---

*مرجع: [phase-00 بخش ۱۲](../phase-00-ui-redesign.md#بخش-۱۲-برنامه-مهاجرت)*
