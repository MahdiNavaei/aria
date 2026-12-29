---
title: "Phase 07: Dashboard — صفحه اصلی Ops-first"
version: v2.0
date: "2026-02-15"
status: final
depends_on: ["phase-04", "phase-06"]
enables: ["phase-08"]
type: implementation-phase
changelog:
  - v2.0: Now/Next/Blocked، ActionRequiredPanel، KPI tooltips، Health summary، Recent Runs triage، Activity filter+CTAs، Quick Start، State definitions دقیق
---

# فاز ۰۷: Dashboard — Ops-first

<div align="center">

**در ۵ ثانیه: الان چی؟ بعدش چی؟ چرا گیر کرده؟**

از «نمایش اطلاعات» به «کنترل عملیاتی»

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Dashboard** (`/`) به‌عنوان **Ops-first Mission Control** — کاربر در ۵ ثانیه جواب بگیرد: «الان چی داره می‌شه؟ بعدش چی؟ چرا گیر کرده؟»

---

## ۲. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | ActionRequiredStrip + **ActionRequiredPanel** | `organisms/action-required-strip.tsx` | Strip + پنل preview |
| 2 | **Now/Next/Blocked** block | `organisms/now-next-blocked.tsx` | ۳ خط استاندارد |
| 3 | Metric Cards Row + **KPI tooltips** | — | Definition، Window، Source |
| 4 | Active Run Summary | — | با Now/Next/Blocked |
| 5 | System Health + **Health Summary** | `organisms/system-health.tsx` | Badge + Degrade reason |
| 6 | Recent Runs **triage** | `organisms/recent-runs-table.tsx` | ستون‌های استاندارد + CTAs |
| 7 | Recent Activity + **filter + CTAs** | `organisms/activity-log.tsx` | All/Brain/Eye/Hand/User/System |
| 8 | **Quick Start** (نه فقط دکمه) | `organisms/quick-start.tsx` | entrypoint استاندارد |
| 9 | Empty State | — | با Quick Start |

---

## ۳. Now / Next / Blocked (باکس طلایی)

**هدف:** داشبورد در ۵ ثانیه جواب دهد: الان چی؟ بعدش چی؟ چرا گیر کرده؟

```
┌─────────────────────────────────────────────────────────────────────┐
│ Now:    fill_form (step 3/7)           ← از WS step.started/execution │
│ Next:   submit_application            ← از plan                       │
│ Blocked by: clarification — title selection  [Open Chat]             │
└─────────────────────────────────────────────────────────────────────┘
```

| خط | منبع | نمایش |
|----|------|-------|
| **Now** | WS `step.started` / `execution` | current step |
| **Next** | `plan` | next step |
| **Blocked by** | `block_reason` | دلیل + CTA (Open Chat / Go HITL) |

- کنار یا داخل Active Run Summary
- اگر blocked نیست: فقط Now + Next

---

## ۴. ActionRequiredStrip + ActionRequiredPanel

### ۴.۱ Strip (موجود)

```
2 HITL | 1 Clarification | 1 Approval | 0 Failures
```

کلیک هرکدام → `/inbox?tab=...`

### ۴.۲ Panel (جدید)

با کلیک روی Strip یا caret ▼ یک **پنل کوچک** باز می‌شود:

```
HITL (1): "captcha on LinkedIn"        [Go HITL]
Clarification (1): "choose title"      [Open Chat]
Approval (1): "plan pending approval"  [Review]
```

- **۳ آیتم اول** هر دسته
- CTA مستقیم — بدون رفتن به Inbox
- Inbox همچنان مقصد اصلی برای تریاژ کامل

---

## ۵. KPI Cards — Definition + Window + Source

هر MetricCard با **tooltip استاندارد**:

| فیلد | مثال |
|------|------|
| **Definition** | «تعداد تسک‌های شروع‌شده در ۲۴ ساعت گذشته» |
| **Time window** | today / last 24h / last 7d |
| **Source** | `GET /api/metrics/` |

**اضافه:** لینک «Last 7 days trend» → `/analytics` (حتی بدون sparkline)

| کارت | Definition | Window | Source |
|------|------------|--------|--------|
| Tasks Today | تسک‌های شروع‌شده | 24h | metrics |
| Success Rate | درصد موفق | 24h/7d | metrics |
| HITL Interventions | تعداد HITL | 24h | metrics |
| Jobs Applied | درخواست‌های ارسالی | 24h | metrics |

---

## ۶. System Health — Summary + Degrade Reason

| المان | توضیح |
|-------|-------|
| **Health summary badge** | Healthy / Degraded / Down |
| **Degrade reason** | اگر Degraded: «Redis latency بالا» یا «Ollama timeout» |
| **لیست سرویس‌ها** | API، Redis، Ollama، ... (موجود) |

**هدف:** کاربر فوراً بفهمد مشکل از سیستم است یا از جریان کار.

---

## ۷. Recent Runs — قابل اسکن و تریاژ

**ستون‌های استاندارد:**

| ستون | منبع |
|------|------|
| status | idle/running/blocked/completed/failed |
| trust | DELEGATE/ACT/OBSERVE/ASSIST |
| duration | زمان اجرا |
| blocked reason | اگر blocked |
| plugin/source | Jobs، LinkedIn، ... |
| CTA | [Open Run] / [Open Inspector] اگر failed/blocked |

**ویترین trace/inspector** — کاربر سریع triage کند.

---

## ۸. Recent Activity — پل به Deep Dive

| ویژگی | توضیح |
|-------|-------|
| **فیلتر** | All / Brain / Eye / Hand / User / System (خیلی کوچک) |
| **هر رویداد blocking** | CTA: [Open Chat] یا [Go HITL] یا [Open Run] |
| **L2 expandable** | (موجود) |

داشبورد فقط «تاریخچه» نباشد — **کنترل** هم باشد.

---

## ۹. Quick Start (نه فقط دکمه)

**Empty State** با **entrypoint استاندارد**:

```
Quick Start
├── "Apply to roles from saved jobs"
├── "Search & apply with filters"
└── "Run eval / dry-run"
```

- حتی اگر فعلاً فقط یک گزینه واقعی داشته باشی، UI مسیرش آماده است
- برای demo و تجربه واقعی

---

## ۱۰. State Definitions (دقیق)

| State | رفتار | تفاوت |
|-------|-------|-------|
| **No active run** | «No active run» — سیستم سالم، فقط کاری اجرا نمی‌شود | عادی |
| **No data (WS down)** | Banner کوچک «WebSocket disconnected» + [Retry socket] | مشکل اتصال |
| **API metrics failed** | فقط MetricCardها error + Retry — **نه** کل صفحه | جزئی |
| **Loading** | Skeleton برای هر بخش | — |
| **Empty** | Empty State با Quick Start | — |

**هدف:** جلوی UX مبهم — کاربر دقیقاً بداند مشکل کجاست.

---

## ۱۱. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Now/Next/Blocked در ۵ ثانیه خوانده می‌شود | Manual |
| 2 | ActionRequiredPanel با ۳ آیتم اول + CTA | Manual |
| 3 | هر KPI با tooltip (Definition، Window، Source) | Manual |
| 4 | Health summary + Degrade reason | Manual |
| 5 | Recent Runs با ستون‌های triage + Inspector CTA | Manual |
| 6 | Activity با filter + CTA برای blocking | Manual |
| 7 | Quick Start با ۳ گزینه | Manual |
| 8 | No active run ≠ WS down ≠ API fail | Manual |

---

## ۱۲. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| داشبورد فقط نمایش | Now/Next/Blocked + CTAs |
| KPI بدون تعریف | tooltip استاندارد |
| Health فقط لیست | Summary + Degrade reason |
| Recent Runs ساده | ستون‌های triage + Inspector |
| Start فقط دکمه | Quick Start entrypoint |
| State مبهم | تعریف دقیق هر state |

---

*مرجع: [phase-00 بخش ۴.۱](../phase-00-ui-redesign.md#۴۱-dashboard-)*
