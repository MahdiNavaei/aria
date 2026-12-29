---
title: "Phase 22: Performance & Quality Bar"
version: v1.1
date: "2026-02-15"
status: final
depends_on: ["phase-07", "phase-16"]
enables: ["phase-23"]
type: implementation-phase
changelog:
  - v1.1: Web Vitals استاندارد، Next.js lazy-load قرارداد، Run Detail virtualized
---

# فاز ۲۲: Performance & Quality Bar

<div align="center">

**Web Vitals · Lazy-load قرارداد · Run Detail virtualized**

هم‌راستا با معیارهای رایج

</div>

---

## ۱. هدف فاز

اعمال **بودجه عملکرد** هم‌تراز با **Web Vitals** استاندارد، **Next.js lazy-load** به‌عنوان قرارداد، و **Run Detail** virtualized + throttled.

---

## ۲. بودجه‌ها — Web Vitals استاندارد

| متریک | هدف ARIA | استاندارد عمومی (مرجع) |
|-------|----------|-------------------------|
| **LCP** | < 1.5s (سخت‌گیرانه) | خوب: ≤ 2.5s |
| **CLS** | < 0.05 (سخت‌گیرانه) | خوب: ≤ 0.1 |
| **INP** | — | خوب: ≤ 200ms |

قابل دفاع با مرجع عمومی.

---

## ۳. Next.js Lazy-load — قرارداد پیاده‌سازی

| الزام | توضیح |
|-------|-------|
| **Charts / Heavy libs** | فقط در viewport — `dynamic import` |
| **Modal / Drawer** | lazy import |
| **راهنما** | رسمی Next.js برای lazy loading در App Router |
| **Run Detail** | Timeline + Screenshot **virtualized + throttled** |

---

## ۴. بودجه per-route

| صفحه | هدف |
|------|-----|
| Dashboard | بدون charts سنگین |
| Analytics | lazy-load برای Recharts |
| Run Detail | Screenshot throttle، Timeline virtualized |
| Inspector | Compare/Replay lazy |

---

## ۵. Quality Bar (چک‌لیست)

| # | معیار | الزام |
|---|-------|-------|
| 1 | Zero Dead Ends | از هر InboxItem با CTA به اقدام واقعی |
| 2 | 2-click resolution | Inbox → action → resolve |
| 3 | Run-centric narrative | Run Detail در ۱۰ ثانیه داستان اجرا |
| 4 | Inspector credibility | حداقل یک Why NOT با constraint + evidence |
| 5 | Calm | حداکثر ۲ ناحیه متحرک همزمان (WS throttling) |

---

## ۶. تحویلی‌ها

| # | تحویلی | توضیح |
|---|--------|-------|
| 1 | LCP/CLS/INP | مطابق بودجه |
| 2 | dynamic import | Charts, Modal, Drawer |
| 3 | Run Detail | Timeline virtualized، Screenshot throttled |
| 4 | Quality Bar | ۵/۵ قبل از دمو |

---

## ۷. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | LCP < 1.5s در Dashboard | Lighthouse |
| 2 | CLS < 0.05 | Lighthouse |
| 3 | INP ≤ 200ms (مرجع) | Lighthouse |
| 4 | Charts/Modal lazy | Code review |
| 5 | Run Detail virtualized | Manual |
| 6 | Quality Bar ۵/۵ | Manual |

---

*مرجع: [phase-00 بخش ۱۱](../phase-00-ui-redesign.md#بخش-۱۱-بودجه-عملکرد)*
