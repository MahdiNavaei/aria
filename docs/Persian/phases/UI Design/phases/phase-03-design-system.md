---
title: "Phase 03: Design System Foundation — بنیاد Design System"
version: v2.0
date: "2026-02-15"
status: final
parent: phase-02-ui-technical-spec
depends_on: ["phase-02"]
enables: ["phase-04", "phase-05"]
type: implementation-phase
changelog:
  - v2.0: Semantic tokens، Motion، Shadows، Typography کامل، A11y token-level، Data-viz، Density، Bidi، Design Tokens Contract، Non-goals
---

# فاز ۰۳: Design System Foundation

<div align="center">

**بنیاد بصری ARIA UI v2.0**

Raw → Semantic · Motion · Shadows · Typography کامل · A11y · Data-viz · Density · Bidi

</div>

---

## ۱. هدف فاز

ایجاد **Design Tokens** با لایه **Semantic** که تمام کامپوننت‌ها **فقط** از semantic استفاده کنند. تغییر تم/پالت یا high-contrast نباید UI را خراب کند.

---

## ۲. Design Tokens Contract (قرارداد الزامی)

| قانون | الزام |
|-------|-------|
| **ممنوع رنگ خام** | کامپوننت‌ها حق ندارند `text-zinc-50` یا `bg-blue-500` استفاده کنند → فقط token/semantic |
| **Surface** | `--surface-1` برای صفحه اصلی، `--surface-2` برای پانل، `--surface-3` برای nested |
| **Border** | `--border-1` مرز ظریف، `--border-2` مرز hover/active |
| **Hover/Focus/Disabled** | استاندارد برای همه: `--surface-hover`, `--focus-ring`, `--surface-disabled` |

---

## ۳. لایه Semantic (استفاده اجباری در کامپوننت‌ها)

### ۳.۱ Surface

| Token | نقش | جایگزین raw |
|-------|-----|-------------|
| `--surface-1` | صفحه اصلی | `--background` |
| `--surface-2` | پانل‌ها، کارت‌ها | `--background-subtle` |
| `--surface-3` | المان‌های تودرتو | `--background-muted` |
| `--surface-hover` | hover state | `--background-hover` |
| `--surface-disabled` | disabled state | — |

### ۳.۲ Text

| Token | نقش |
|-------|-----|
| `--text-1` | متن اصلی |
| `--text-2` | متن ثانویه |
| `--text-3` | متن کم‌رنگ |

### ۳.۳ Border

| Token | نقش |
|-------|-----|
| `--border-1` | مرز ظریف |
| `--border-2` | مرز hover/active |

### ۳.۴ Focus

| Token | نقش |
|-------|-----|
| `--focus-ring` | outline با کنتراست کافی در هر دو تم (≥ 3:1) |

### ۳.۵ Intent (عمل/معنا)

| Token | نقش |
|-------|-----|
| `--intent-primary` | عمل اصلی |
| `--intent-danger` | حذف، Stop، خطا |
| `--intent-warning` | هشدار، Clarification |
| `--intent-success` | تأیید، موفقیت |
| `--intent-info` | اطلاعات |

---

## ۴. Raw Tokens (فقط برای تعریف semantic، نه استفاده مستقیم)

### ۴.۱ Color Palette (Dark/Light)

مقادیر raw برای `--background`, `--foreground`, `--accent`, `--success`, `--warning`, `--danger`, `--info` — و mapping به semantic در هر تم.

### ۴.۲ ARIA-specific (Trust, Source, Notif)

`--trust-high`, `--trust-medium`, `--trust-low`, `--trust-assist`  
`--source-brain`, `--source-eye`, `--source-hand`, `--source-user`  
`--notif-clarification`, `--notif-hitl`

---

## ۵. Typography کامل

### ۵.۱ Font Scale

| Token | size | line-height | font-weight | کاربرد |
|-------|------|-------------|-------------|--------|
| `--text-xs` | 0.75rem | 1rem | regular | Caption، Badge |
| `--text-sm` | 0.875rem | 1.25rem | regular | Body secondary |
| `--text-base` | 1rem | 1.5rem | regular | Body |
| `--text-lg` | 1.125rem | 1.5rem | medium | Lead |
| `--text-xl` | 1.25rem | 1.5rem | medium | H3 |
| `--text-2xl` | 1.5rem | 1.25rem | semibold | H2 |
| `--text-3xl` | 1.875rem | 1.2rem | semibold | H1 |

### ۵.۲ Font Weights

| Token | مقدار |
|-------|-------|
| `--font-regular` | 400 |
| `--font-medium` | 500 |
| `--font-semibold` | 600 |
| `--font-bold` | 700 |

### ۵.۳ Letter-spacing (تیترها)

| Token | مقدار |
|-------|-------|
| `--tracking-tight` | -0.025em |
| `--tracking-normal` | 0 |

---

## ۶. Elevation (Shadows)

| Token | کاربرد |
|-------|--------|
| `--shadow-1` | Card، subtle |
| `--shadow-2` | Dropdown |
| `--shadow-3` | Modal |
| `--shadow-4` | Popover، Tooltip |

مقادیر: سایه‌های ظریف با `rgba(0,0,0,0.1)` تا `0.2` بسته به elevation.

---

## ۷. Motion Tokens

| Token | مقدار | کاربرد |
|-------|-------|--------|
| `--ease-standard` | cubic-bezier(0.4, 0, 0.2, 1) | transitions معمول |
| `--ease-emphasized` | cubic-bezier(0.2, 0, 0, 1) | ورود/خروج |
| `--dur-fast` | 120ms | micro-interactions |
| `--dur-normal` | 180ms | state change |
| `--dur-slow` | 240ms | sheet/modal |

**قانون:** انیمیشن فقط برای **state change**، نه تزئین.

### ۷.۱ prefers-reduced-motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## ۸. A11y — Token-level ضمانت

| الزام | پیاده‌سازی |
|-------|------------|
| **Contrast ≥ 4.5:1** | `--text-1` روی `--surface-1` در هر دو تم |
| **Focus ring** | `--focus-ring` با کنتراست کافی |
| **Reduced motion** | Motion tokens با `prefers-reduced-motion` override |
| **Playground** | `/playground/tokens` برای تست contrast و states |

---

## ۹. Data-viz Tokens (Charts)

| Token | کاربرد |
|-------|--------|
| `--chart-1` … `--chart-6` | رنگ‌های سری داده (dark/light) |
| `--chart-gridline` | خطوط grid |
| `--chart-axis` | محورها |
| `--chart-tooltip-bg` | پس‌زمینه tooltip |

---

## ۱۰. Density Modes

| Mode | اثر |
|------|-----|
| `compact` | spacing کوچک‌تر، row height کمتر، table padding کمتر |
| `comfortable` | پیش‌فرض |

Mission controlها معمولاً `compact` می‌خواهند (Timeline، Inbox، Runs).

```css
[data-density="compact"] {
  --row-height: 32px;
  --table-padding-x: 12px;
  --table-padding-y: 6px;
}
```

---

## ۱۱. Direction & Bidi Rules

| قانون | توضیح |
|-------|-------|
| **URL/Code/IDs** | همیشه LTR — `dir="ltr"` یا `unicode-bidi: isolate` |
| **اعداد در کارت‌ها** | معمولاً LTR |
| **Truncation** | متن فارسی: `text-overflow: ellipsis` + `direction` از parent |
| **Icon direction** | chevron/arrow در RTL mirror |

---

## ۱۲. Spacing، Radius، Z-Index

*(مطابق نسخه قبلی — واحد ۴px، radius 6–16px، z-index scale)*

---

## ۱۳. تحویلی‌ها

| # | تحویلی | فایل |
|---|--------|------|
| 1 | design-tokens.css | Raw + Semantic + Motion + Shadows |
| 2 | tailwind.config.ts | extend با tokens |
| 3 | ThemeProvider | Dark/Light |
| 4 | /playground/tokens | تست contrast، states، density |

---

## ۱۴. Non-goals / Anti-patterns

| Anti-pattern | جایگزین |
|--------------|---------|
| استفاده مستقیم از رنگ خام در کامپوننت | فقط semantic tokens |
| انیمیشن تزئینی | فقط state change |
| Mix کردن Trust با Status | TrustBadge جدا، StatusBadge جدا |
| سلیقه‌ای شدن spacing | density modes |

---

## ۱۵. Acceptance Criteria

| # | معیار | بررسی |
|---|-------|-------|
| 1 | Semantic tokens تعریف شده | Grep |
| 2 | کامپوننت‌ها فقط semantic استفاده می‌کنند | Code review |
| 3 | Motion با prefers-reduced-motion | Manual |
| 4 | /playground/tokens کار می‌کند | Manual |
| 5 | Contrast ≥ 4.5:1 | ابزار |

---

*مرجع: [phase-00 بخش ۱](../phase-00-ui-redesign.md#بخش-۱-design-system)*
