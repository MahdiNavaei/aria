---
title: "Phase 05: Atoms — اتم‌های UI"
version: v2.0
date: "2026-02-15"
status: final
depends_on: ["phase-03"]
enables: ["phase-06", "phase-07"]
type: implementation-phase
changelog:
  - v2.0: IconButton، Separator، Spinner، Kbd، Chip، TrustBadge، CopyButton، State contracts، Non-goals
---

# فاز ۰۵: Atoms

<div align="center">

**Button · StatusBadge · TrustBadge · Input · IconButton · Chip · Kbd · CopyButton · …**

کامپوننت‌های پایه — کامل برای Mission Control

</div>

---

## ۱. هدف فاز

پیاده‌سازی **Atoms** کامل — شامل Atomهای حیاتی که بدون آن‌ها Molecule/Organism ناقص می‌ماند یا دوباره‌کاری می‌شود.

---

## ۲. تحویلی‌ها

| # | کامپوننت | Variants | فایل |
|---|----------|----------|------|
| 1 | Button | default, secondary, outline, ghost, danger, success | `atoms/button.tsx` |
| 2 | IconButton | sm, md, lg | `atoms/icon-button.tsx` |
| 3 | StatusBadge | idle, running, paused, completed, failed, blocked | `atoms/status-badge.tsx` |
| 4 | TrustBadge | DELEGATE, ACT, OBSERVE, ASSIST | `atoms/trust-badge.tsx` |
| 5 | Input | sm, md, lg, error, icon | `atoms/input.tsx` |
| 6 | TextArea | sm, md, lg, error | `atoms/textarea.tsx` |
| 7 | Avatar | sm, md, lg, status | `atoms/avatar.tsx` |
| 8 | Tooltip | — | `atoms/tooltip.tsx` |
| 9 | Skeleton | — | `atoms/skeleton.tsx` |
| 10 | Separator | horizontal, vertical | `atoms/separator.tsx` |
| 11 | Spinner / Progress | indeterminate, determinate | `atoms/spinner.tsx` |
| 12 | Kbd | — | `atoms/kbd.tsx` |
| 13 | Chip / Tag | default, filter, removable | `atoms/chip.tsx` |
| 14 | CopyButton | — | `atoms/copy-button.tsx` |

---

## ۳. State Contracts

### ۳.۱ Button

| Prop | مقادیر | توضیح |
|------|--------|-------|
| `size` | sm (32px), md (36px), lg (40px) | ارتفاع دقیق |
| `loading` | boolean | **Width ثابت** — برای calmness دکمه جمع نمی‌شود |
| `icon` | left, right | قرارداد RTL: آیکن در سمت درست (مثلاً send در راست برای LTR) |

### ۳.۲ Input

| Prop | توضیح |
|------|-------|
| `error` | border قرمز + `aria-invalid` |
| `icon` | left/right با قرارداد RTL |

### ۳.۳ StatusBadge vs TrustBadge

| کامپوننت | نقش | رنگ‌ها |
|----------|-----|--------|
| **StatusBadge** | lifecycle: idle, running, paused, completed, failed, blocked | zinc, blue, amber, emerald, red |
| **TrustBadge** | Trust level: DELEGATE, ACT, OBSERVE, ASSIST | `--trust-high`, `--trust-medium`, `--trust-low`, `--trust-assist` |

**تفکیک الزامی:** Status ≠ Trust — semantics قاطی نشود.

### ۳.۴ IconButton

- برای TopBar actions و row actions
- size: sm (32px), md (36px), lg (40px)
- فقط آیکن، بدون متن

### ۳.۵ Chip / Tag

- برای filters، Timeline labels، source chips
- variant: default, filter (انتخاب‌پذیر), removable

### ۳.۶ Kbd

- نمایش shortcut در Command Palette و tooltip
- مثال: `<Kbd>⌘</Kbd><Kbd>K</Kbd>`

### ۳.۷ CopyButton

- برای runId، traceId، URL
- کلیک → copy به clipboard + toast «Copied»

---

## ۴. جزئیات هر Atom

*(مطابق جدول تحویلی — هر کدام با props و variants مستند)*

---

## ۵. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Button loading با width ثابت | Manual |
| 2 | StatusBadge فقط lifecycle | Manual |
| 3 | TrustBadge جدا با trust tokens | Manual |
| 4 | IconButton، Chip، Kbd، CopyButton | Manual |
| 5 | WCAG: focus visible | A11y |

---

## ۶. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| Mix کردن Trust با Status | TrustBadge جدا |
| Button loading با width متغیر | width ثابت |
| آیکن در سمت اشتباه RTL | قرارداد icon left/right |
| ad-hoc loading در هر جا | Spinner استاندارد |

---

## ۷. وابستگی

- phase-03 Design Tokens
- shadcn/ui (Radix) — در صورت استفاده

---

*مرجع: [phase-00 بخش ۳.۱](../phase-00-ui-redesign.md#۳۱-atoms)*
