---
title: "Phase 04: App Shell — پوسته اصلی اپلیکیشن"
version: v2.0
date: "2026-02-15"
status: final
parent: phase-02-ui-technical-spec
depends_on: ["phase-03"]
enables: ["phase-07", "phase-08", "phase-09"]
type: implementation-phase
changelog:
  - v2.0: State persistence، Keyboard shortcuts، ConnectionBar thresholds، Run mini-indicator، Error Boundary، lastUpdated، Non-goals
---

# فاز ۰۴: App Shell

<div align="center">

**Layout · Sidebar · TopBar · ConnectionBar · Persistence · Shortcuts**

ساختار ثابت + حس «ابزار واقعی»

</div>

---

## ۱. هدف فاز

پیاده‌سازی **App Shell** با **State Persistence** و **Keyboard-first** — Mission Control حرفه‌ای که حالت کاربر را حفظ می‌کند.

---

## ۲. State Persistence (الزامی)

| کلید | مقدار | ذخیره | Restore |
|------|-------|-------|---------|
| `sidebarCollapsed` | boolean | localStorage | on mount |
| `chatSheetOpen` | boolean | localStorage | on mount |
| `chatContextRunId` | string | localStorage | on mount |
| `lastVisitedMainRoute` | string | localStorage | — |
| `inboxTab` | string | localStorage | on /inbox |
| `inboxFilters` | object | localStorage | on /inbox |
| `runsFilters` | object | localStorage | on /runs |

**قرارداد:** ذخیره در `localStorage` با prefix `aria-ui:`؛ restore در `useEffect` بعد از hydration.

---

## ۳. تحویلی‌ها

| # | تحویلی | فایل | توضیح |
|---|--------|------|-------|
| 1 | AppShell | `layout/app-shell.tsx` | Layout اصلی |
| 2 | Sidebar | `layout/sidebar.tsx` | ناوبری + collapse persist |
| 3 | TopBar | `layout/top-bar.tsx` | Breadcrumb + Run mini-indicator |
| 4 | ConnectionBar | `organisms/connection-bar.tsx` | WS + thresholds + lastUpdated |
| 5 | PageHeader | `layout/page-header.tsx` | Title، Description، Actions |
| 6 | ErrorBoundary | `components/error-boundary.tsx` | Route-level |
| 7 | usePersistedState | `hooks/use-persisted-state.ts` | localStorage sync |

---

## ۴. جزئیات بخش‌ها

### ۴.۱ AppShell

**ساختار:** (مطابق قبلی)

**Error Boundary:** هر route داخل ErrorBoundary؛ fallback: «Something went wrong» + [Reload] + [Hard refresh].

### ۴.۲ Sidebar

- Badge از `inbox-store.getOpenCount()`
- **Collapse persist** در localStorage
- Active state برای route

### ۴.۳ TopBar

**المان‌ها:**
- Logo + Breadcrumb
- **Run mini-indicator** (وقتی Run فعال): `Active run: #218 blocked` — کلیک → Run Detail
- Chat Button + Badge
- Connection Status Dot
- Theme، Language، Cmd+K، User Avatar

### ۴.۴ ConnectionBar — آستانه‌ها (قرارداد ثابت)

| آستانه | مقدار | رفتار |
|-------|-------|-------|
| **delayed** | lag > 2s | نمایش «Events delayed»؛ timeline updates batch شود |
| **critical** | lag > 10s یا disconnected > 30s | نمایش «Critical»؛ CTA: [Reload WS] [Hard refresh] |
| **normal** | lag ≤ 2s | `Latency: 45ms` |

**نمایش اضافی:**
- `Last event: 12s ago` (timestamp آخرین event)
- دکمه [Reload socket] همیشه در دسترس

### ۴.۵ Focus Management

| الزام | توضیح |
|-------|-------|
| **Focus trap** | Sheet/Modal با focus trap (Radix یا custom) |
| **Focus order** | Tab منطقی؛ Skip link برای main content |
| **Inbox critical** | فقط Badge/Strip — **نه** auto-focus مگر حالت «Presentation» خاموش باشد |

### ۴.۶ Keyboard Shortcuts (پایه)

| Shortcut | عمل |
|----------|-----|
| `Cmd+K` / `Ctrl+K` | Command Palette |
| `g` سپس `i` | Go to Inbox |
| `g` سپس `r` | Go to Runs |
| `g` سپس `d` | Go to Dashboard |
| `c` | Toggle ChatSheet |
| `Escape` | Close Sheet/Modal |

---

## ۵. Global Recoverability

| الزام | پیاده‌سازی |
|-------|------------|
| **ErrorBoundary** | هر route |
| **Reload WS** | ConnectionBar CTA |
| **Hard refresh** | در ErrorBoundary fallback |
| **Fallback UI** | صفحه‌های بدون data: EmptyState + Retry |

---

## ۶. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Sidebar collapse persist | Manual |
| 2 | Chat context persist | Manual |
| 3 | Inbox/Runs filters persist | Manual |
| 4 | ConnectionBar delayed/critical با آستانه | Manual |
| 5 | `g i`, `g r`, `g d`, `c` کار می‌کند | Manual |
| 6 | Focus trap در Sheet | Manual |
| 7 | ErrorBoundary fallback | Manual |
| 8 | Last event timestamp | Manual |

---

## ۷. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| Auto-focus روی Inbox critical | فقط Badge/Strip (مگر Presentation mode) |
| فراموشی state بعد از refresh | Persistence |
| ConnectionBar بدون آستانه | آستانه‌های ثابت |
| خطا بدون راه فرار | ErrorBoundary + CTA |

---

## ۸. فایل‌های مرتبط

- `frontend/src/app/layout.tsx`
- `frontend/src/components/layout/*`
- `frontend/src/stores/ui-store.ts`
- `frontend/src/hooks/use-persisted-state.ts`

---

*مرجع: [phase-00 بخش ۲](../phase-00-ui-redesign.md#بخش-۲-global-layout)*
