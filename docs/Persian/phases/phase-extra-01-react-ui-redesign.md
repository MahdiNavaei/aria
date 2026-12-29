---
title: "Phase Extra-01: React/Next.js UI Redesign — بازطراحی کامل UI با فریم‌ورک مدرن"
version: v1.0
date: "2026-02-06"
status: final
priority: critical
depends_on: ["phase-24", "phase-25"]
enables: ["phase-26", "phase-35"]
tech_stack: "Next.js 15 · TypeScript · shadcn/ui · Tailwind CSS v4 · Zustand · TanStack Query"
---

# فاز Extra-01: بازطراحی UI با React / Next.js

<div align="center">

**ARIA Control Room — Redesigned**

یک داشبورد حرفه‌ای، مدرن و دوزبانه برای کنترل و نظارت بر عامل هوشمند ARIA.
جایگزین Streamlit با یک فرانت‌اند React/Next.js سطح Production.

**سبک طراحی:** Modern SaaS (الهام از Linear / Vercel / Raycast)
**فلسفه:** Control Panel, not Consumer App

</div>

---

## فهرست مطالب

- [بخش ۰: فلسفه طراحی](#بخش-۰-فلسفه-طراحی)
- [بخش ۱: Design System](#بخش-۱-design-system)
- [بخش ۲: Global Layout](#بخش-۲-global-layout)
- [بخش ۳: Component Catalog](#بخش-۳-component-catalog)
- [بخش ۴: مشخصات صفحه‌به‌صفحه](#بخش-۴-مشخصات-صفحهبهصفحه)
- [بخش ۵: معماری Real-time](#بخش-۵-معماری-real-time)
- [بخش ۶: لایه یکپارچه‌سازی API](#بخش-۶-لایه-یکپارچهسازی-api)
- [بخش ۷: بین‌المللی‌سازی (i18n)](#بخش-۷-بینالمللیسازی-i18n)
- [بخش ۸: دسترس‌پذیری و UX](#بخش-۸-دسترسپذیری-و-ux)
- [بخش ۹: ساختار پروژه](#بخش-۹-ساختار-پروژه)
- [بخش ۱۰: اعمال UI Contract](#بخش-۱۰-اعمال-ui-contract)
- [بخش ۱۱: بودجه عملکرد](#بخش-۱۱-بودجه-عملکرد)
- [بخش ۱۲: برنامه مهاجرت](#بخش-۱۲-برنامه-مهاجرت)

---

## بخش ۰: فلسفه طراحی

### ۰.۱ چشم‌انداز

ARIA UI یک **Mission Control حرفه‌ای** برای یک عامل هوشمند اتوماسیون است. این یک اپلیکیشن مصرف‌کننده نیست — یک **ابزار قدرتمند** برای ناظران انسانی است که باید:

- وضعیت سیستم را **در یک نگاه** درک کنند
- در لحظات حساس **تصمیم‌گیری** کنند (HITL)
- روند اجرای عامل را **نظارت** و **کنترل** کنند
- به داده‌ها و یادگیری عامل **اعتماد** کنند

### ۰.۲ اصول طراحی (Design Principles)

```
┌─────────────────────────────────────────────────────────────────┐
│                    ARIA UI Design Principles                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. CALMNESS (آرامش)                                             │
│     • انیمیشن‌های هدفمند، نه نمایشی                              │
│     • رنگ‌های محافظه‌کارانه، لهجه‌رنگ فقط برای اطلاعات مهم       │
│     • فضای سفید کافی، بدون شلوغی بصری                          │
│                                                                  │
│  2. PREDICTABILITY (پیش‌بینی‌پذیری)                                │
│     • لایه‌بندی ثابت، هیچ عنصری جابجا نمی‌شود                    │
│     • رفتار یکسان در تمام صفحات                                  │
│     • الگوهای تعاملی تکرارشونده                                  │
│                                                                  │
│  3. SAFETY VISIBILITY (نمایان بودن ایمنی)                         │
│     • نشانگر Trust همیشه قابل مشاهده                              │
│     • خطاها هرگز پنهان نمی‌شوند                                  │
│     • HITL همیشه execution را block می‌کند                        │
│                                                                  │
│  4. PROGRESSIVE DISCLOSURE (افشای تدریجی)                         │
│     • L1: وضعیت (یک نگاه)                                        │
│     • L2: پیشرفت (جزئیات متوسط)                                  │
│     • L3: جزئیات (اطلاعات کامل)                                  │
│     • L4: لاگ خام (فقط توسعه‌دهنده)                               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### ۰.۳ سبک بصری: Modern SaaS

الهام از بهترین داشبوردهای مدرن:

| ویژگی | الهام از | توضیح |
|-------|---------|-------|
| **ناوبری** | Linear | Sidebar تمیز با آیکون‌های مینیمال، Command Palette |
| **تایپوگرافی** | Vercel | فونت‌های تمیز، سلسله‌مراتب واضح |
| **رنگ‌بندی** | Raycast | تم تاریک حرفه‌ای با لهجه‌های رنگی ظریف |
| **Data Display** | Linear | جداول تمیز، متریک‌کارت‌های شیک |
| **انیمیشن** | Framer | حرکات نرم و هدفمند |
| **RTL** | ARIA-specific | پشتیبانی کامل فارسی با فونت Vazirmatn |

### ۰.۴ قانون طلایی (از فاز ۲۴)

```
UI هیچ‌وقت تصمیم نمی‌گیرد.
UI هیچ‌وقت اجرا نمی‌کند.
UI فقط می‌بیند و درخواست می‌کند.

UI = Mirror + Intent Sender
```

### ۰.۵ انتخاب Technology Stack

| فناوری | نسخه | دلیل انتخاب |
|--------|-------|-------------|
| **Next.js** | 15 (App Router) | SSR/SSG، File-based routing، API proxy، Image optimization |
| **TypeScript** | 5.x (strict) | Type safety، DX بهتر، refactoring ایمن |
| **shadcn/ui** | latest | کامپوننت‌های Accessible بر پایه Radix UI، قابل سفارشی‌سازی کامل |
| **Tailwind CSS** | v4 | Utility-first، طراحی سریع، Dark mode built-in |
| **next-intl** | latest | i18n با پشتیبانی RTL، Server Components |
| **next-themes** | latest | Dark/Light mode بدون flash |
| **Zustand** | v5 | State management سبک، بدون boilerplate |
| **TanStack Query** | v5 | Server state، caching، real-time invalidation |
| **Recharts** | v2 | نمودارهای واکنش‌گرا و قابل سفارشی |
| **Framer Motion** | latest | انیمیشن‌های declarative و performant |
| **Lucide Icons** | latest | آیکون‌های مینیمال و یکپارچه با shadcn |

**چرا نه Streamlit؟**

| محدودیت Streamlit | راه‌حل Next.js |
|-------------------|---------------|
| Rerenders کامل در هر تعامل | React reconciliation، partial updates |
| CSS محدود و override سخت | Tailwind CSS با کنترل کامل |
| بدون Component tree واقعی | React component composition |
| WebSocket محدود | Native WebSocket + TanStack Query |
| بدون Code splitting | Next.js automatic code splitting |
| SEO و Performance ضعیف | SSR + Core Web Vitals optimization |
| RTL/i18n محدود | next-intl با RTL کامل |

---

## بخش ۱: Design System

### ۱.۱ Color Palette

ARIA از یک پالت رنگی **خنثی با لهجه‌های معنادار** استفاده می‌کند. رنگ‌ها فقط برای انتقال اطلاعات استفاده می‌شوند، نه تزیین.

#### تم تاریک (پیش‌فرض)

```css
/* Background Layers */
--background:        #09090B;    /* zinc-950 — صفحه اصلی */
--background-subtle: #18181B;    /* zinc-900 — پانل‌ها و کارت‌ها */
--background-muted:  #27272A;    /* zinc-800 — المان‌های تودرتو */
--background-hover:  #3F3F46;    /* zinc-700 — hover states */

/* Border */
--border:            #27272A;    /* zinc-800 — مرزهای ظریف */
--border-hover:      #3F3F46;    /* zinc-700 — مرزهای hover */

/* Text */
--foreground:        #FAFAFA;    /* zinc-50  — متن اصلی */
--foreground-muted:  #A1A1AA;    /* zinc-400 — متن ثانویه */
--foreground-subtle: #71717A;    /* zinc-500 — متن کم‌رنگ */

/* Accent — Blue (عمل اصلی) */
--accent:            #3B82F6;    /* blue-500 */
--accent-hover:      #2563EB;    /* blue-600 */
--accent-muted:      #1E3A5F;    /* blue-900/60 */

/* Semantic Colors */
--success:           #10B981;    /* emerald-500 — موفقیت */
--success-muted:     #064E3B;    /* emerald-900 */
--warning:           #F59E0B;    /* amber-500 — هشدار */
--warning-muted:     #78350F;    /* amber-900 */
--danger:            #EF4444;    /* red-500 — خطر / خطا */
--danger-muted:      #7F1D1D;    /* red-900 */
--info:              #06B6D4;    /* cyan-500 — اطلاعات */
--info-muted:        #164E63;    /* cyan-900 */
```

#### تم روشن

```css
--background:        #FFFFFF;
--background-subtle: #F4F4F5;    /* zinc-100 */
--background-muted:  #E4E4E7;    /* zinc-200 */
--background-hover:  #D4D4D8;    /* zinc-300 */

--border:            #E4E4E7;    /* zinc-200 */
--border-hover:      #D4D4D8;    /* zinc-300 */

--foreground:        #09090B;    /* zinc-950 */
--foreground-muted:  #52525B;    /* zinc-600 */
--foreground-subtle: #A1A1AA;    /* zinc-400 */

--accent:            #2563EB;    /* blue-600 */
--accent-hover:      #1D4ED8;    /* blue-700 */
--accent-muted:      #DBEAFE;    /* blue-100 */
```

#### رنگ‌های اختصاصی ARIA

```css
/* Trust Level Colors */
--trust-high:        #10B981;    /* DELEGATE — سبز */
--trust-medium:      #F59E0B;    /* ACT — زرد */
--trust-low:         #EF4444;    /* OBSERVE — قرمز */
--trust-assist:      #3B82F6;    /* ASSIST — آبی */

/* Source Colors (Brain/Eye/Hand/User) */
--source-brain:      #8B5CF6;    /* violet-500 */
--source-eye:        #06B6D4;    /* cyan-500 */
--source-hand:       #F59E0B;    /* amber-500 */
--source-user:       #10B981;    /* emerald-500 */
--source-system:     #6B7280;    /* gray-500 */

/* Confidence Gradient */
--confidence-high:   #10B981;    /* 0.7-1.0 — Reliable */
--confidence-medium: #F59E0B;    /* 0.4-0.7 — Caution */
--confidence-low:    #6B7280;    /* 0.2-0.4 — Uncertain */
--confidence-quarantined: #EF4444; /* <0.2 — Disabled */
```

### ۱.۲ Typography

```css
/* Font Families */
--font-sans:    "Inter", system-ui, -apple-system, sans-serif;
--font-persian: "Vazirmatn", "Inter", system-ui, sans-serif;
--font-mono:    "JetBrains Mono", "Fira Code", "Cascadia Code", monospace;

/* Font Scale (Minor Third — 1.2 ratio) */
--text-xs:   0.75rem;   /* 12px */
--text-sm:   0.875rem;  /* 14px */
--text-base: 1rem;      /* 16px */
--text-lg:   1.125rem;  /* 18px */
--text-xl:   1.25rem;   /* 20px */
--text-2xl:  1.5rem;    /* 24px */
--text-3xl:  1.875rem;  /* 30px */

/* Font Weights */
--font-normal:   400;
--font-medium:   500;
--font-semibold: 600;
--font-bold:     700;

/* Line Heights */
--leading-tight:  1.25;
--leading-normal: 1.5;
--leading-relaxed: 1.625;

/* Letter Spacing */
--tracking-tight:  -0.025em;
--tracking-normal:  0;
--tracking-wide:    0.025em;
```

**قوانین تایپوگرافی:**

| استفاده | فونت | سایز | وزن |
|---------|------|------|-----|
| عنوان صفحه | Inter / Vazirmatn | text-2xl | semibold |
| عنوان بخش | Inter / Vazirmatn | text-lg | semibold |
| متن اصلی | Inter / Vazirmatn | text-sm | normal |
| برچسب / Caption | Inter / Vazirmatn | text-xs | medium |
| کد / Mono | JetBrains Mono | text-xs | normal |
| متریک عددی | JetBrains Mono | text-2xl | bold |

### ۱.۳ Spacing Scale

مبتنی بر واحد پایه ۴px (Tailwind-compatible):

```css
--space-0:   0;
--space-0.5: 0.125rem;  /* 2px */
--space-1:   0.25rem;   /* 4px */
--space-1.5: 0.375rem;  /* 6px */
--space-2:   0.5rem;    /* 8px */
--space-3:   0.75rem;   /* 12px */
--space-4:   1rem;      /* 16px */
--space-5:   1.25rem;   /* 20px */
--space-6:   1.5rem;    /* 24px */
--space-8:   2rem;      /* 32px */
--space-10:  2.5rem;    /* 40px */
--space-12:  3rem;      /* 48px */
--space-16:  4rem;      /* 64px */
```

### ۱.۴ Border Radius

```css
--radius-sm:   0.375rem;  /* 6px — badges, small elements */
--radius-md:   0.5rem;    /* 8px — buttons, inputs */
--radius-lg:   0.75rem;   /* 12px — cards, panels */
--radius-xl:   1rem;      /* 16px — modals, large cards */
--radius-full: 9999px;    /* circle / pill */
```

### ۱.۵ Shadows & Elevation

```css
/* تم تاریک — سایه‌های بسیار ظریف */
--shadow-xs:  0 1px 2px  rgba(0, 0, 0, 0.3);
--shadow-sm:  0 1px 3px  rgba(0, 0, 0, 0.4);
--shadow-md:  0 4px 6px  rgba(0, 0, 0, 0.4);
--shadow-lg:  0 10px 15px rgba(0, 0, 0, 0.4);
--shadow-xl:  0 20px 25px rgba(0, 0, 0, 0.5);

/* Ring (focus states) */
--ring:       0 0 0 2px var(--accent);
--ring-offset: 2px;
```

### ۱.۶ Z-Index Scale

```css
--z-base:      0;
--z-dropdown:  100;
--z-sticky:    200;
--z-overlay:   300;
--z-modal:     400;
--z-popover:   500;
--z-toast:     600;
--z-tooltip:   700;
--z-command:   800;   /* Command Palette */
```

### ۱.۷ Motion & Animation

```css
/* Durations */
--duration-fast:   100ms;
--duration-normal: 200ms;
--duration-slow:   300ms;
--duration-slower: 500ms;

/* Easings */
--ease-in:      cubic-bezier(0.4, 0, 1, 1);
--ease-out:     cubic-bezier(0, 0, 0.2, 1);
--ease-in-out:  cubic-bezier(0.4, 0, 0.2, 1);
--ease-spring:  cubic-bezier(0.175, 0.885, 0.32, 1.275);

/* Predefined Animations */
--animate-fade-in:   fadeIn var(--duration-normal) var(--ease-out);
--animate-slide-up:  slideUp var(--duration-normal) var(--ease-out);
--animate-slide-in:  slideIn var(--duration-normal) var(--ease-out);
--animate-pulse:     pulse 2s var(--ease-in-out) infinite;
--animate-spin:      spin 1s linear infinite;
```

**قوانین Motion:**
- هیچ انیمیشنی بدون هدف اطلاعاتی نباشد
- از `prefers-reduced-motion` احترام بگذارید
- انیمیشن فقط برای: ورود/خروج، بارگذاری، تغییر وضعیت
- **ممنوع:** انیمیشن‌های تزئینی، bouncing، لرزش

### ۱.۸ Icon System

- **کتابخانه:** Lucide Icons (یکپارچه با shadcn/ui)
- **سایز پیش‌فرض:** 16px (text-sm context)، 20px (text-base context)
- **استایل:** Outline (نه filled) برای یکپارچگی با سبک مینیمال
- **رنگ:** `currentColor` — ارث‌بری از والد

---

## بخش ۲: Global Layout

### ۲.۱ App Shell

```
┌─────────────────────────────────────────────────────────────────┐
│ Top Bar (h: 48px)                                                │
│ [Logo] [Breadcrumb]               [Status] [Theme] [Lang] [User]│
├──────────────┬──────────────────────────────────────────────────┤
│ Sidebar      │ Main Content                                      │
│ (w: 240px)   │ (flex-1, overflow-y: auto)                        │
│              │                                                    │
│ [Dashboard]  │  ┌─────────────────────────────────────────────┐  │
│ [Tasks]      │  │ Page Header                                  │  │
│ [HITL]       │  │ [Title] [Description]         [Page Actions] │  │
│ [Jobs]       │  ├─────────────────────────────────────────────┤  │
│ [Analytics]  │  │                                              │  │
│ [Artifacts]  │  │ Page Content                                 │  │
│ [Inspector]  │  │ (max-width: 1280px, mx: auto)               │  │
│ [Settings]   │  │                                              │  │
│              │  │                                              │  │
│ ─────────── │  │                                              │  │
│ [Trust: MED] │  │                                              │  │
│ [Status: OK] │  └─────────────────────────────────────────────┘  │
├──────────────┴──────────────────────────────────────────────────┤
│ Connection Bar (h: 28px, conditional)                            │
│ [WebSocket: Connected] [Latency: 45ms] [Session: abc123]        │
└─────────────────────────────────────────────────────────────────┘
```

### ۲.۲ Sidebar

**عرض:** 240px (گسترده) / 60px (جمع‌شده) / 0px (موبایل — overlay)

**ساختار ناوبری:**

```
ARIA Logo + Version

──────────────────
MAIN
  Dashboard        (LayoutDashboard icon)
  Task View        (Play icon)
  HITL Center      (ShieldAlert icon)    [badge: count]

WORKSPACE
  Jobs             (Briefcase icon)
  Analytics        (BarChart3 icon)
  Artifacts        (Boxes icon)
  Inspector        (Search icon)

SYSTEM
  Settings         (Settings icon)
──────────────────

FOOTER
  Trust Level      [badge: HIGH/MED/LOW]
  System Status    [dot: green/yellow/red]
  Collapse Toggle  (ChevronLeft icon)
```

**قوانین:**
- آیتم فعال: `bg-accent-muted` + `text-accent` + `border-l-2 border-accent`
- Hover: `bg-background-hover`
- Badge عددی روی HITL Center برای تعداد تصمیمات منتظر
- Sidebar در حالت جمع‌شده: فقط آیکون + tooltip
- Trust Level و System Status همیشه نمایان (پایین sidebar)

### ۲.۳ Top Bar

```
[ARIA Logo] [Breadcrumb: Dashboard > Active Task]

                              [Connection Status Dot]
                              [Theme Toggle: Sun/Moon]
                              [Language: EN/FA]
                              [Command Palette: Cmd+K]
                              [User Avatar]
```

**ویژگی‌ها:**
- ارتفاع: 48px
- پس‌زمینه: `var(--background)` با `border-bottom: 1px solid var(--border)`
- Breadcrumb: نشان‌دهنده مسیر ناوبری فعلی
- Command Palette: دسترسی سریع به تمام عملیات (`Cmd+K` / `Ctrl+K`)

### ۲.۴ Responsive Breakpoints

```css
/* Tailwind Breakpoints */
--screen-sm:   640px;   /* موبایل بزرگ */
--screen-md:   768px;   /* تبلت */
--screen-lg:   1024px;  /* لپ‌تاپ */
--screen-xl:   1280px;  /* دسکتاپ */
--screen-2xl:  1536px;  /* صفحه‌نمایش بزرگ */
```

**رفتار Responsive:**

| Breakpoint | Sidebar | Layout | Top Bar |
|-----------|---------|--------|---------|
| `>= 1280px` | گسترده (240px) | دو/سه ستونه | کامل |
| `1024-1279px` | جمع‌شده (60px) | دو ستونه | فشرده |
| `768-1023px` | Overlay (drawer) | تک ستونه | همبرگر |
| `< 768px` | پنهان | تک ستونه، stack | همبرگر |

### ۲.۵ RTL Mirror Rules

هنگام تغییر زبان به فارسی:

```
[dir="rtl"] {
  /* تمام جهت‌ها معکوس می‌شوند */
  Sidebar: راست → چپ
  Breadcrumb: راست‌به‌چپ
  Text alignment: right
  Margins/Paddings: mirrored
  Icons: flipped (where semantic)
  
  /* استثنا — تغییر نمی‌کنند: */
  Numbers: همیشه LTR
  Code blocks: همیشه LTR
  Progress bars: همیشه LTR
  Charts: همیشه LTR
  URLs: همیشه LTR
}
```

### ۲.۶ Content Grid

```css
/* Main Content Area */
.page-content {
  max-width: 1280px;
  margin: 0 auto;
  padding: var(--space-6);
}

/* Grid System */
.grid-2   { grid-template-columns: repeat(2, 1fr); }
.grid-3   { grid-template-columns: repeat(3, 1fr); }
.grid-4   { grid-template-columns: repeat(4, 1fr); }
.grid-2-1 { grid-template-columns: 2fr 1fr; }
.grid-1-2 { grid-template-columns: 1fr 2fr; }
.grid-3-2 { grid-template-columns: 3fr 2fr; }

/* Gap */
gap: var(--space-4); /* default */
gap: var(--space-6); /* between major sections */
```

---

## بخش ۳: Component Catalog

### ۳.۱ Atoms (اتم‌ها)

این کامپوننت‌ها از **shadcn/ui** extend می‌شوند:

#### Button

```typescript
interface ButtonProps {
  variant: "default" | "secondary" | "outline" | "ghost" | "danger" | "success";
  size: "sm" | "md" | "lg" | "icon";
  loading?: boolean;
  disabled?: boolean;
  icon?: LucideIcon;
  children: React.ReactNode;
}
```

**Variants:**
- `default`: پس‌زمینه آبی (`--accent`)، متن سفید — عمل اصلی
- `secondary`: پس‌زمینه `--background-muted`، متن عادی — عمل ثانویه
- `outline`: بدون پس‌زمینه، مرز `--border` — عمل سوم
- `ghost`: بدون مرز، فقط hover — عمل مینیمال
- `danger`: پس‌زمینه قرمز — عمل مخرب (Stop، Delete)
- `success`: پس‌زمینه سبز — عمل تأییدی (Approve)

#### Badge / StatusBadge

```typescript
interface StatusBadgeProps {
  status: "idle" | "running" | "paused" | "completed" | "failed" | "blocked";
  size?: "sm" | "md";
  pulse?: boolean; /* فعال برای running */
}
```

**رنگ‌بندی:**
- `idle`: خاکستری (`--foreground-subtle`) + مرز
- `running`: آبی (`--accent`) + pulse animation
- `paused`: زرد (`--warning`)
- `completed`: سبز (`--success`)
- `failed`: قرمز (`--danger`)
- `blocked`: بنفش (`--source-brain`) + آیکون قفل

#### Input / TextArea

```typescript
interface InputProps {
  size?: "sm" | "md" | "lg";
  error?: string;
  icon?: LucideIcon;
  dir?: "ltr" | "rtl" | "auto"; /* auto-detect for bilingual */
}
```

#### Avatar

```typescript
interface AvatarProps {
  src?: string;
  fallback: string; /* حرف اول نام */
  size?: "sm" | "md" | "lg";
  status?: "online" | "offline" | "busy";
}
```

#### Tooltip / Popover

- از Radix UI primitives استفاده می‌شود
- RTL-aware positioning
- Delay: 300ms (hover)، 0ms (focus)

#### Skeleton

- برای loading states
- شکل مطابق المان واقعی (کارت، متن، نمودار)
- انیمیشن: shimmer gradient

### ۳.۲ Molecules (مولکول‌ها)

#### MetricCard

```typescript
interface MetricCardProps {
  title: string;
  value: string | number;
  change?: { value: number; direction: "up" | "down"; };
  icon?: LucideIcon;
  trend?: "positive" | "negative" | "neutral";
  loading?: boolean;
}
```

```
┌─────────────────────────┐
│ 📊 Tasks Today          │
│                         │
│     47                  │  (text-2xl, font-mono, font-bold)
│     +12% from yesterday │  (text-xs, success/danger color)
└─────────────────────────┘
```

#### ConfidenceBadge

```typescript
interface ConfidenceBadgeProps {
  confidence: number; /* 0.0 - 1.0 */
  showLabel?: boolean;
  showBar?: boolean;
  size?: "sm" | "md";
}
```

**قوانین نمایش:**
- `0.7-1.0`: سبز + "Reliable"
- `0.4-0.7`: زرد + "Caution"
- `0.2-0.4`: خاکستری + "Uncertain"
- `<0.2`: قرمز + "Disabled" + خط‌خورده

**ممنوعیت‌ها:**
- نمایش درصد عددی
- نمایش عدد خام confidence
- اصطلاحات فنی مدل
- فلش روند بدون توضیح

#### TimelineEvent

```typescript
interface TimelineEventProps {
  timestamp: string;
  type: string;
  source: "brain" | "eye" | "hand" | "user" | "system";
  message: string;
  details?: Record<string, unknown>;
  expandable?: boolean;
}
```

```
● 12:30:45  [Brain]  Plan created with 7 steps
│
● 12:30:47  [Eye]    Screenshot captured — linkedin.com/jobs
│
● 12:30:52  [Hand]   Clicked "Apply" button
│
◉ 12:31:01  [HITL]   CAPTCHA detected — waiting for human
```

- نقطه رنگی بر اساس source
- خط عمودی اتصال‌دهنده
- HITL events با نقطه بزرگ‌تر و رنگ متفاوت
- Read-only — هیچ‌وقت قابل ویرایش نیست

#### ConnectionStatus

```typescript
interface ConnectionStatusProps {
  state: "connected" | "connecting" | "reconnecting" | "disconnected" | "failed";
  latency?: number; /* ms */
}
```

- `connected`: نقطه سبز + "Connected" + latency
- `connecting`: نقطه زرد + "Connecting..." + spinner
- `reconnecting`: نقطه زرد + "Reconnecting (attempt N)..."
- `disconnected`: نقطه خاکستری + "Disconnected"
- `failed`: نقطه قرمز + "Connection Failed"

### ۳.۳ Organisms (ارگانیسم‌ها)

#### TaskControlPanel

```typescript
interface TaskControlPanelProps {
  state: "idle" | "running" | "paused" | "blocked";
  goal?: string;
  onStart: (goal: string) => void;
  onPause: () => void;
  onResume: () => void;
  onStop: () => void; /* باید confirmation داشته باشد */
}
```

```
State: idle
┌──────────────────────────────────────────────────┐
│  🎯 Enter your goal...                           │
│  ┌──────────────────────────────────┐ [▶ Start]  │
│  │ Apply to Senior React Developer  │            │
│  │ positions on LinkedIn            │            │
│  └──────────────────────────────────┘            │
└──────────────────────────────────────────────────┘

State: running
┌──────────────────────────────────────────────────┐
│  ● Running: Apply to Senior React Developer...   │
│                                                   │
│  Step 3/7: Filling application form              │
│  ████████████░░░░░░░░░░░░░░ 43%                  │
│                                                   │
│  [⏸ Pause]  [⏹ Stop]                             │
└──────────────────────────────────────────────────┘

State: blocked (HITL)
┌──────────────────────────────────────────────────┐
│  ◉ Waiting for Human Input                       │
│                                                   │
│  CAPTCHA detected on login page                  │
│  ⏱ Timeout: 4:32 remaining                       │
│                                                   │
│  [✓ Done]  [↻ Retry]  [⏭ Skip]  [✗ Abort]       │
└──────────────────────────────────────────────────┘
```

**قوانین:**
- Stop **همیشه** Confirmation Modal نیاز دارد
- در حالت blocked، فقط HITL actions نمایش داده می‌شوند
- Goal input حداقل 10 کاراکتر
- UI نمی‌تواند Step jump کند

#### HITLDecisionCard

```typescript
interface HITLDecisionCardProps {
  id: string;
  reason: "captcha" | "login" | "confirmation" | "error" | "unknown";
  context: {
    action: string;
    url?: string;
    screenshot?: string;
    error?: string;
  };
  riskLevel: "low" | "medium" | "high";
  timeout: number; /* seconds remaining */
  validActions: ("done" | "skip" | "abort" | "retry")[];
  defaultAction: string;
  onRespond: (action: string, reason?: string) => void;
}
```

```
┌──────────────────────────────────────────────────┐
│ ⚠ HITL Decision Required              [HIGH] 🔴 │
├──────────────────────────────────────────────────┤
│                                                   │
│  CAPTCHA Detected                                │
│                                                   │
│  The agent encountered a CAPTCHA on the login    │
│  page at linkedin.com. Please complete it        │
│  manually.                                       │
│                                                   │
│  ┌────────────────────────────────────────────┐  │
│  │  [Screenshot of CAPTCHA]                    │  │
│  └────────────────────────────────────────────┘  │
│                                                   │
│  ⏱ Time remaining: 4:32                          │
│  ██████████████░░░░░░░░░ 65%                     │
│                                                   │
│  ┌────────────────────────────────────────────┐  │
│  │ Rejection reason (optional)...              │  │
│  └────────────────────────────────────────────┘  │
│                                                   │
│  [✓ Done]  [↻ Retry]  [⏭ Skip]  [✗ Abort]       │
│   ▲ default                                      │
└──────────────────────────────────────────────────┘
```

**قوانین:**
- Risk Level با رنگ مشخص: HIGH=قرمز، MEDIUM=زرد، LOW=سبز
- Countdown timer همیشه نمایان
- **نمی‌توان** بدون انتخاب action بست (dismiss ممنوع)
- Default action با رنگ متفاوت مشخص
- Focus mode: فقط یک تصمیم در لحظه

#### ArtifactCard

```typescript
interface ArtifactCardProps {
  type: "skill" | "policy" | "rule";
  name: string;
  confidence: number;
  modelSource: string;
  tier: "stable" | "experimental";
  lastValidated: string;
  onPromote?: () => void; /* gated */
  onRollback?: () => void; /* gated */
}
```

```
┌─────────────────────────────────────┐
│ 🧩 form_filling                     │
│ Type: Skill · Tier: Stable          │
│                                     │
│ Confidence: ████████░░ Reliable     │
│ Model: gpt-4 · Updated: 2h ago     │
│                                     │
│ [↑ Promote]  [↩ Rollback]          │
│  (requires confirmation)            │
└─────────────────────────────────────┘
```

**قوانین:**
- Promote / Rollback **همیشه gated** (نیاز به تأیید backend)
- Confidence با ConfidenceBadge نمایش داده می‌شود
- Quarantined artifacts با مرز قرمز و حالت disabled

#### ActivityLog

```typescript
interface ActivityLogProps {
  events: TimelineEvent[];
  filters?: ("brain" | "eye" | "hand" | "user" | "error")[];
  searchable?: boolean;
  maxHeight?: string;
  autoScroll?: boolean; /* در حالت running */
}
```

**ویژگی‌ها:**
- Virtualized list (برای هزاران event)
- Filter بر اساس source
- جستجوی متن
- Auto-scroll در حالت running
- **فقط read-only** — هیچ event قابل حذف یا ویرایش نیست

#### ChatPanel

```typescript
interface ChatPanelProps {
  messages: ChatMessage[];
  onSend: (message: string) => void;
  isProcessing?: boolean;
  maxLength?: number; /* default: 2000 */
  rateLimit?: { max: number; window: number; };
}
```

**ویژگی‌ها:**
- پیام‌های کاربر: سمت راست (RTL: سمت چپ)
- پیام‌های ARIA: سمت چپ (RTL: سمت راست)
- Typing indicator هنگام پردازش
- Rate limit: 10 پیام در دقیقه
- Voice input (اختیاری)
- پشتیبانی از دوزبانه در یک مکالمه

### ۳.۴ Templates (قالب‌ها)

#### DashboardLayout

```
┌──────────────────────────────────────────────────┐
│ [MetricCard] [MetricCard] [MetricCard] [MetricCard]│
├────────────────────────┬─────────────────────────┤
│ Active Task Summary    │ System Health           │
│ (2/3 width)            │ (1/3 width)             │
├────────────────────────┴─────────────────────────┤
│ Pending HITL Decisions                            │
├──────────────────────────────────────────────────┤
│ Recent Activity                                   │
└──────────────────────────────────────────────────┘
```

#### TaskViewLayout

```
┌──────────────────────┬───────────────────────────┐
│ Plan Steps (40%)     │ Vision Panel (60%)         │
│ [Step 1] ✓           │ [Live Screenshot]          │
│ [Step 2] ✓           │                            │
│ [Step 3] ● running   │ URL: linkedin.com/jobs     │
│ [Step 4] ○ pending   │ Status: OK                 │
│ [Step 5] ○ pending   │                            │
├──────────────────────┴───────────────────────────┤
│ Activity Log (auto-scroll)                        │
├──────────────────────────────────────────────────┤
│ Task Controls                                     │
└──────────────────────────────────────────────────┘
```

#### SettingsLayout

```
┌──────────────────────────────────────────────────┐
│ Settings                                          │
├──────────────┬───────────────────────────────────┤
│ [General]    │ Settings Content                   │
│ [Automation] │ (forms, toggles, selects)          │
│ [Trust]      │                                    │
│ [Data]       │                                    │
│ [Advanced]   │                                    │
└──────────────┴───────────────────────────────────┘
```

---

## بخش ۴: مشخصات صفحه‌به‌صفحه

### ۴.۱ Dashboard

**مسیر:** `/`
**هدف:** نمای کلی سیستم در یک نگاه

**بخش‌ها:**

1. **Metric Cards Row** (4 ستونه)
   - Tasks Today + delta
   - Success Rate + delta
   - HITL Interventions + delta
   - Jobs Applied + delta

2. **Active Task Summary** (2/3 عرض)
   - Task goal + status badge
   - Progress bar + current step
   - Elapsed time
   - Quick controls (Pause/Stop)

3. **System Health** (1/3 عرض)
   - API: green/red dot
   - Redis: green/red dot
   - Kafka: green/red dot
   - Qdrant: green/red dot
   - Ollama: green/red dot + model name

4. **Pending HITL** (full width, conditional)
   - فقط نمایش اگر HITL فعال باشد
   - Mini HITLDecisionCard
   - دکمه "Go to HITL Center"

5. **Recent Activity** (full width)
   - آخرین 10 event
   - دکمه "View All"

**Empty State:**
> "No active tasks. Start a new goal to begin."
> [▶ Start New Task]

**API Endpoints:**
- `GET /api/metrics/` — متریک‌های داشبورد
- `GET /api/metrics/health` — سلامت سیستم
- `GET /api/metrics/recent-tasks` — تسک‌های اخیر
- `GET /health/ready` — آمادگی سرویس‌ها

---

### ۴.۲ Task View

**مسیر:** `/tasks` یا `/tasks/[taskId]`
**هدف:** نظارت و کنترل تسک در حال اجرا (صفحه اصلی هنگام اجرا)

**Layout:** دو پانل بالا + Activity Log + Controls

**پانل چپ (40%): Plan Steps**
- لیست مراحل plan
- هر step: شماره، نام، وضعیت (✓ done / ● running / ○ pending / ✗ failed)
- Step فعال highlight شده
- **Read-only** — UI نمی‌تواند step jump کند

**پانل راست (60%): Vision Panel**
- Screenshot زنده از مرورگر
- URL فعلی + عنوان صفحه
- Perception status badge
- Fallback state: "No browser view available"

**Activity Log (full width)**
- Events زنده با auto-scroll
- Filter بر اساس source
- Searchable

**Task Controls (fixed bottom)**
- TaskControlPanel component
- Goal text (read-only)
- Elapsed time

**API Endpoints:**
- `GET /api/tasks/{taskId}` — وضعیت تسک
- `POST /api/tasks/{taskId}/pause` — توقف
- `POST /api/tasks/{taskId}/resume` — ادامه
- `POST /api/tasks/{taskId}/stop` — متوقف کردن
- WebSocket: `screenshot`, `plan`, `execution`, `status`

---

### ۴.۳ HITL Center

**مسیر:** `/hitl`
**هدف:** مرکز تصمیم‌گیری انسانی — Focus Mode

**Layout:**

```
┌──────────────────┬───────────────────────────────┐
│ Pending List     │ Decision Detail                │
│ (1/3 width)      │ (2/3 width)                    │
│                  │                                │
│ [Decision 1] ◉   │ HITLDecisionCard               │
│ [Decision 2]     │ (expanded, focused)             │
│ [Decision 3]     │                                │
│                  │ Context + Screenshot            │
│                  │ Actions                         │
│                  │ Timer                           │
└──────────────────┴───────────────────────────────┘
```

**قوانین:**
- **فقط یک تصمیم در لحظه** actionable (focus mode)
- سایر تصمیمات در لیست chained
- **نمی‌توان** context را تغییر داد
- **نمی‌توان** بدون action dismiss کرد
- Timeout همیشه نمایان
- Sort بر اساس severity (HIGH اول)

**Empty State:**
> "No pending decisions. The agent is operating autonomously."

**API Endpoints:**
- `POST /api/tasks/{taskId}/hitl` — ارسال پاسخ HITL
- WebSocket: `hitl_request`

---

### ۴.۴ Jobs

**مسیر:** `/jobs`
**هدف:** مدیریت و ردیابی شغل‌ها

**بخش‌ها:**

1. **Search & Filter Bar**
   - جستجوی متنی (عنوان، شرکت)
   - فیلتر وضعیت: New, Matched, Applied, Interview, Rejected
   - Sort: Date, Match Score, Company

2. **Job Cards Grid** (responsive)
   ```
   ┌─────────────────────────────────┐
   │ Senior React Developer          │
   │ Google · Mountain View, CA      │
   │                                 │
   │ Match: ████████░░ 85%           │
   │ Status: Applied ✅               │
   │ Applied: 2 days ago             │
   │                                 │
   │ [View] [Apply]                  │
   └─────────────────────────────────┘
   ```

3. **Add Job** (top action)
   - Input: Paste URL
   - Action: Extract job info از API

4. **Stats Bar**
   - Total Jobs | Applied | Interviews | Offers

**API Endpoints:**
- `GET /api/jobs/` — لیست شغل‌ها
- `POST /api/jobs/extract` — استخراج شغل از URL
- `POST /api/jobs/apply` — درخواست apply

---

### ۴.۵ Outcomes & Analytics

**مسیر:** `/analytics`
**هدف:** نمودارها و متریک‌های تحلیلی

**بخش‌ها:**

1. **Period Selector** (Today / Week / Month / All)

2. **Top Metrics** (4 ستونه)
   - Skills Learned
   - Active Policies
   - Success Rate
   - Total Applications

3. **Charts** (2 ستونه)
   - **Application Funnel** (Recharts): Apply → Interview → Offer
   - **Applications Over Time** (Area chart): روند روزانه/هفتگی
   - **Success Rate Trend** (Line chart): نرخ موفقیت در زمان
   - **Learning Progress** (Bar chart): مهارت‌ها و سیاست‌ها

4. **Learning Breakdown** (expandable)
   - Skills learned + details
   - Policies active + conditions
   - UI refs cached

**قوانین:**
- **هیچ عدد خامی بدون توضیح نباشد**
- Empty state: "No outcomes recorded yet. Start your first task!"

**API Endpoints:**
- `GET /api/analytics/` — داده‌های تحلیلی
- `GET /api/analytics/learning` — پیشرفت یادگیری

---

### ۴.۶ Artifacts & Learning

**مسیر:** `/artifacts`
**هدف:** مشاهده و مدیریت مهارت‌ها، سیاست‌ها و قوانین

**Layout:** Tab-based (Skills | Policies | Rules)

**هر Tab:**
- Grid از ArtifactCard ها
- Filter: Tier (stable/experimental), Confidence range
- Sort: Name, Confidence, Last Updated

**Confidence Visualization:**
- High (0.7-1.0): Gradient سبز، حالت فعال
- Medium (0.4-0.7): Gradient زرد، حالت هشدار
- Low (0.2-0.4): Gradient خاکستری، حالت نامطمئن
- Quarantined (<0.2): مرز قرمز، حالت غیرفعال

**Actions (gated):**
- Promote: ارتقا از experimental به stable (نیاز به تأیید)
- Rollback: بازگشت به نسخه قبلی (نیاز به تأیید)

**API Endpoints:**
- `GET /api/analytics/learning` — لیست مهارت‌ها و سیاست‌ها
- (آینده) `POST /api/artifacts/{id}/promote`
- (آینده) `POST /api/artifacts/{id}/rollback`

---

### ۴.۷ Inspector (Why NOT?)

**مسیر:** `/inspector`
**هدف:** توضیح دلایل عدم اجرای اکشن‌ها — اعتمادسازی

**Layout:**

```
┌──────────────────────────────────────────────────┐
│ Why NOT? Inspector                                │
│ Understanding what ARIA chose NOT to do           │
├──────────────────────────────────────────────────┤
│                                                   │
│ ┌─────────────────────────────────────────────┐  │
│ │ ⬚ click_submit_button                       │  │
│ │   Status: Not Executed                      │  │
│ │   Reason: UI element not found              │  │
│ │   Constraint: PRECONDITION                  │  │
│ │   Suggestion: Try vision-based locator      │  │
│ │   Trace: trace_abc123                       │  │
│ └─────────────────────────────────────────────┘  │
│                                                   │
│ ┌─────────────────────────────────────────────┐  │
│ │ ⬚ navigate_to_profile                       │  │
│ │   Status: Not Executed                      │  │
│ │   Reason: Domain not in allowlist           │  │
│ │   Constraint: SAFETY                        │  │
│ │   Suggestion: Add domain to allowlist       │  │
│ └─────────────────────────────────────────────┘  │
│                                                   │
└──────────────────────────────────────────────────┘
```

**قوانین طراحی:**
- **تن خنثی** — نه قرمز خطا. رنگ پیش‌فرض خاکستری/آبی
- **اعتمادسازی** — نشان می‌دهد سیستم هوشمندانه تصمیم گرفته
- **هیچ override ممکن نیست** از UI

**API Endpoints:**
- `GET /api/why-not/trace/{traceId}` — تمام NOT‌ها برای یک trace
- `GET /api/why-not/{action}` — توضیح یک اکشن خاص

---

### ۴.۸ Settings

**مسیر:** `/settings`
**هدف:** تنظیمات UI و مشاهده پیکربندی سیستم

**Tabs:**

1. **General**
   - زبان (فارسی / انگلیسی)
   - تم (تاریک / روشن / خودکار)
   - اعلان‌ها (صدا / دسکتاپ)
   - Keyboard shortcuts on/off

2. **Automation**
   - Auto-apply toggle
   - Require approval toggle
   - Match threshold slider
   - Job sources checkboxes

3. **Trust & Safety** (read-only display)
   - Trust levels per capability
   - Safety settings (current state)
   - Recent safety decisions

4. **Data Transparency**
   - What ARIA uses (data categories)
   - How long data is kept (retention policies)
   - Your controls: [Delete My Data] [Reset Skills] [Revoke Access] [Export Summary]
   - What cannot be deleted (audit logs — redacted only)

5. **Advanced**
   - Debug mode toggle
   - System info (API version, connection status)
   - Export/Import configuration
   - Reset to defaults (با confirmation)

**API Endpoints:**
- `GET /health/` — اطلاعات سیستم
- (آینده) Data Governance API endpoints

---

## بخش ۵: معماری Real-time

### ۵.۱ WebSocket Connection Architecture

```
┌──────────────┐     WebSocket      ┌──────────────┐     Kafka      ┌─────────┐
│  React App   │ ◄──────────────► │  FastAPI WS  │ ◄──────────► │  Events │
│  (Browser)   │     /ws/session/   │  Server      │              │  Stream │
└──────────────┘     {sessionId}    └──────────────┘              └─────────┘
```

### ۵.۲ Connection Manager (Frontend)

```typescript
// lib/websocket/connection-manager.ts

interface WebSocketConfig {
  url: string;
  sessionId: string;
  heartbeatInterval: number;  // default: 30000ms
  reconnectDelay: number;     // default: 3000ms
  maxReconnectAttempts: number; // default: 10
}

type ConnectionState = 
  | "disconnected" 
  | "connecting" 
  | "connected" 
  | "reconnecting" 
  | "failed";

interface WSMessage {
  type: string;
  data: Record<string, unknown>;
  timestamp: string;
}
```

**ویژگی‌ها:**
- Auto-reconnect با Exponential Backoff (3s → 6s → 12s → ... → max 60s)
- Heartbeat monitoring (هر 30 ثانیه)
- Connection state tracking (در Zustand store)
- Message type routing به handlers
- Contract validation قبل از ارسال

### ۵.۳ Server → Client Message Types

| نوع پیام | داده | هدف |
|-----------|------|-----|
| `screenshot` | `{ image: base64, url: string }` | به‌روزرسانی تصویر مرورگر |
| `execution` | `{ capability, success, error, duration }` | لاگ فعالیت |
| `observation` | `{ url, blockers }` | وضعیت صفحه فعلی |
| `plan` | `{ steps[], currentIndex }` | به‌روزرسانی مراحل |
| `hitl_request` | `{ context, risk, timeout, actions[] }` | درخواست HITL |
| `status` | `{ taskStatus, agentStatus }` | تغییر وضعیت |
| `chat` | `{ role, content }` | پیام چت |
| `error` | `{ code, message, recoverable }` | خطا |
| `why_not` | `{ action, summary, reasons[] }` | توضیح Why NOT |
| `heartbeat` | `{ timestamp }` | سلامت اتصال |

### ۵.۴ Client → Server Message Types

| نوع پیام | داده | Contract Action |
|-----------|------|-----------------|
| `command.start` | `{ goal }` | `START_TASK` |
| `command.pause` | `{}` | `PAUSE_TASK` |
| `command.resume` | `{}` | `RESUME_TASK` |
| `command.stop` | `{}` | `STOP_TASK` |
| `hitl_response` | `{ requestId, action, reason? }` | `HITL_RESPOND` |
| `chat` | `{ content }` | `SEND_CHAT` |
| `subscribe` | `{ topics[] }` | — |
| `ping` | `{}` | — |

### ۵.۵ Zustand Store Structure

```typescript
// stores/agent-store.ts

interface AgentStore {
  // Connection
  connectionState: ConnectionState;
  latency: number;
  sessionId: string;
  
  // Task
  taskId: string | null;
  taskStatus: TaskStatus;
  taskGoal: string;
  
  // Plan
  planSteps: PlanStep[];
  currentStepIndex: number;
  
  // Vision
  screenshot: string | null;
  currentUrl: string;
  
  // HITL
  hitlRequests: HITLRequest[];
  activeHitlId: string | null;
  
  // Activity
  events: TimelineEvent[];
  
  // Chat
  messages: ChatMessage[];
  
  // Actions
  connect: () => void;
  disconnect: () => void;
  startTask: (goal: string) => void;
  pauseTask: () => void;
  resumeTask: () => void;
  stopTask: () => void;
  respondToHitl: (id: string, action: string) => void;
  sendChat: (content: string) => void;
}
```

---

## بخش ۶: لایه یکپارچه‌سازی API

### ۶.۱ API Client Architecture

```typescript
// lib/api/client.ts

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      "Content-Type": "application/json",
      "X-Trace-ID": generateTraceId(),
      "X-Session-ID": getSessionId(),
    },
    ...options,
  });
  
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  
  return response.json();
}
```

### ۶.۲ TanStack Query Hooks

تمام endpoint‌های backend به custom hooks تبدیل می‌شوند:

#### Health & System

```typescript
// hooks/use-health.ts
useHealth()           // GET /health/
useHealthReady()      // GET /health/ready
useHealthLive()       // GET /health/live
```

#### Tasks

```typescript
// hooks/use-tasks.ts
useCreateTask()       // POST /api/tasks/
useTaskStatus(id)     // GET /api/tasks/{id}
usePauseTask()        // POST /api/tasks/{id}/pause
useResumeTask()       // POST /api/tasks/{id}/resume
useStopTask()         // POST /api/tasks/{id}/stop
useHitlRespond()      // POST /api/tasks/{id}/hitl
```

#### Jobs

```typescript
// hooks/use-jobs.ts
useJobs(status?, limit?) // GET /api/jobs/
useExtractJob()          // POST /api/jobs/extract
useApplyToJob()          // POST /api/jobs/apply
```

#### Metrics & Analytics

```typescript
// hooks/use-metrics.ts
useDashboardMetrics()    // GET /api/metrics/
useSystemHealth()        // GET /api/metrics/health
useRecentTasks(limit?)   // GET /api/metrics/recent-tasks

// hooks/use-analytics.ts
useAnalytics(period?)    // GET /api/analytics/
useLearningProgress()    // GET /api/analytics/learning
```

#### Inspector

```typescript
// hooks/use-inspector.ts
useWhyNotTrace(traceId)  // GET /api/why-not/trace/{traceId}
useWhyNotAction(action)  // GET /api/why-not/{action}
```

#### Replay

```typescript
// hooks/use-replay.ts
useReplayTrace()         // POST /api/replay
useReplayResult(traceId) // GET /api/replay/{traceId}
```

#### Failures

```typescript
// hooks/use-failures.ts
useFailureAnalysis(hours?) // GET /api/failures/analysis
useFailureClusters(hours?) // GET /api/failures/clusters
useRecentFailures(hours?)  // GET /api/failures/recent
```

#### Teacher

```typescript
// hooks/use-teacher.ts
useAnalyzeTrace(traceId) // POST /api/teacher/analyze/{traceId}
useTraceFeedback(traceId) // GET /api/teacher/feedback/{traceId}
usePendingReviews()       // GET /api/teacher/pending-reviews
```

#### Latency

```typescript
// hooks/use-latency.ts
useLatencyBudgets()       // GET /api/latency/budgets
useLatencyBudget(traceId) // GET /api/latency/budgets/{traceId}
```

#### Profiles

```typescript
// hooks/use-profiles.ts
useProfiles()             // GET /api/profiles/
useProfile(userId)        // GET /api/profiles/{userId}
useUpdateProfile()        // POST /api/profiles/{userId}
```

### ۶.۳ Error Handling Strategy

```typescript
// lib/api/errors.ts

class ApiError extends Error {
  constructor(
    public status: number,
    public body: string,
    public retryable: boolean = false
  ) {
    super(`API Error ${status}: ${body}`);
  }
}

// Retry configuration
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) => {
        if (error instanceof ApiError && !error.retryable) return false;
        return failureCount < 3;
      },
      retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 30000),
      staleTime: 5000,       // 5 seconds
      gcTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});
```

### ۶.۴ API Proxy (Next.js)

برای جلوگیری از مشکلات CORS در production:

```typescript
// app/api/[...path]/route.ts

export async function GET(request: Request) {
  const url = new URL(request.url);
  const backendUrl = `${BACKEND_URL}${url.pathname}${url.search}`;
  return fetch(backendUrl, { headers: request.headers });
}

export async function POST(request: Request) {
  const body = await request.text();
  const url = new URL(request.url);
  const backendUrl = `${BACKEND_URL}${url.pathname}`;
  return fetch(backendUrl, {
    method: "POST",
    headers: request.headers,
    body,
  });
}
```

---

## بخش ۷: بین‌المللی‌سازی (i18n)

### ۷.۱ Setup (next-intl)

```typescript
// i18n/config.ts

export const locales = ["en", "fa"] as const;
export type Locale = (typeof locales)[number];

export const defaultLocale: Locale = "en";

export const localeConfig: Record<Locale, {
  name: string;
  nativeName: string;
  direction: "ltr" | "rtl";
  font: string;
  calendar: "gregorian" | "jalali";
  numberSystem: "latn" | "arabext";
}> = {
  en: {
    name: "English",
    nativeName: "English",
    direction: "ltr",
    font: "Inter",
    calendar: "gregorian",
    numberSystem: "latn",
  },
  fa: {
    name: "Persian",
    nativeName: "فارسی",
    direction: "rtl",
    font: "Vazirmatn",
    calendar: "jalali",
    numberSystem: "arabext",
  },
};
```

### ۷.۲ Translation Structure

```
messages/
├── en.json
└── fa.json
```

```json
// messages/en.json (نمونه)
{
  "nav": {
    "dashboard": "Dashboard",
    "tasks": "Task View",
    "hitl": "HITL Center",
    "jobs": "Jobs",
    "analytics": "Analytics",
    "artifacts": "Artifacts",
    "inspector": "Inspector",
    "settings": "Settings"
  },
  "dashboard": {
    "title": "Dashboard",
    "subtitle": "System overview at a glance",
    "no_active_task": "No active tasks. Start a new goal to begin.",
    "start_task": "Start New Task"
  },
  "task": {
    "status": {
      "idle": "Idle",
      "running": "Running",
      "paused": "Paused",
      "completed": "Completed",
      "failed": "Failed",
      "blocked": "Waiting for Human"
    }
  },
  "hitl": {
    "title": "HITL Center",
    "no_pending": "No pending decisions. The agent is operating autonomously.",
    "time_remaining": "Time remaining: {time}",
    "actions": {
      "done": "Done",
      "skip": "Skip",
      "abort": "Abort",
      "retry": "Retry"
    }
  }
}
```

```json
// messages/fa.json (نمونه)
{
  "nav": {
    "dashboard": "داشبورد",
    "tasks": "نمای تسک",
    "hitl": "مرکز تصمیم",
    "jobs": "شغل‌ها",
    "analytics": "تحلیل‌ها",
    "artifacts": "آثار یادگیری",
    "inspector": "بازرس",
    "settings": "تنظیمات"
  },
  "dashboard": {
    "title": "داشبورد",
    "subtitle": "نمای کلی سیستم در یک نگاه",
    "no_active_task": "تسک فعالی وجود ندارد. یک هدف جدید شروع کنید.",
    "start_task": "شروع تسک جدید"
  },
  "task": {
    "status": {
      "idle": "بیکار",
      "running": "در حال اجرا",
      "paused": "متوقف",
      "completed": "تکمیل شده",
      "failed": "ناموفق",
      "blocked": "منتظر تصمیم انسان"
    }
  },
  "hitl": {
    "title": "مرکز تصمیم‌گیری",
    "no_pending": "تصمیم معلقی وجود ندارد. عامل به صورت خودمختار کار می‌کند.",
    "time_remaining": "زمان باقی‌مانده: {time}",
    "actions": {
      "done": "انجام شد",
      "skip": "رد شو",
      "abort": "لغو",
      "retry": "تلاش مجدد"
    }
  }
}
```

### ۷.۳ RTL Layout Implementation

```typescript
// app/layout.tsx

export default function RootLayout({
  children,
  params: { locale },
}: {
  children: React.ReactNode;
  params: { locale: string };
}) {
  const config = localeConfig[locale as Locale];
  
  return (
    <html lang={locale} dir={config.direction}>
      <body className={cn(
        config.direction === "rtl" ? "font-persian" : "font-sans",
        "antialiased"
      )}>
        {children}
      </body>
    </html>
  );
}
```

### ۷.۴ تقویم جلالی

برای تاریخ‌های فارسی از `date-fns-jalali` استفاده می‌شود:

```typescript
// lib/date.ts
import { format as formatJalali } from "date-fns-jalali";
import { format as formatGregorian } from "date-fns";

export function formatDate(date: Date, locale: Locale): string {
  if (locale === "fa") {
    return formatJalali(date, "d MMMM yyyy", { locale: faIR });
  }
  return formatGregorian(date, "MMM d, yyyy");
}
```

### ۷.۵ اعداد فارسی

```typescript
// lib/numbers.ts

const persianDigits = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];

export function toPersianNumber(num: number | string): string {
  return String(num).replace(/[0-9]/g, (d) => persianDigits[parseInt(d)]);
}

export function formatNumber(num: number, locale: Locale): string {
  if (locale === "fa") return toPersianNumber(num.toLocaleString());
  return num.toLocaleString("en-US");
}
```

---

## بخش ۸: دسترس‌پذیری و UX

### ۸.۱ WCAG 2.1 AA Compliance

| الزام | پیاده‌سازی |
|-------|-----------|
| Color Contrast | حداقل 4.5:1 برای متن، 3:1 برای المان‌های بزرگ |
| Keyboard Navigation | تمام المان‌های تعاملی با Tab قابل دسترسی |
| Focus Indicators | Ring واضح (`--ring`) برای تمام focusable elements |
| Screen Reader | ARIA labels برای تمام کامپوننت‌ها |
| Reduced Motion | `prefers-reduced-motion: reduce` |
| Text Scaling | تا 200% بدون از دست رفتن محتوا |

### ۸.۲ Keyboard Shortcuts

| Shortcut | عمل | Context |
|----------|-----|---------|
| `Cmd/Ctrl + K` | Command Palette | همه‌جا |
| `Cmd/Ctrl + /` | Toggle Sidebar | همه‌جا |
| `Cmd/Ctrl + .` | Toggle Theme | همه‌جا |
| `Space` | Start/Pause Task | Task View |
| `Escape` | Cancel/Close | Modal/HITL |
| `1-8` | Navigate to page | Sidebar |
| `Enter` | Confirm action | Modal/HITL |
| `Tab` | Next focusable | همه‌جا |
| `Shift+Tab` | Previous focusable | همه‌جا |

### ۸.۳ UX Anti-patterns (ممنوعیت‌ها)

از فاز ۲۵ — این الگوها **ممنوع** هستند:

| Anti-pattern | توضیح | جایگزین صحیح |
|-------------|-------|-------------|
| **Auto-confirm** | تأیید خودکار اکشن‌های مخرب | همیشه confirmation modal |
| **Hidden Controls** | پنهان کردن Pause/Stop | Controls همیشه نمایان |
| **Confidence Theater** | نمایش درصدهای جعلی | فقط سطوح کیفی (Reliable/Caution/...) |
| **Fake Progress** | نوار پیشرفت جعلی | فقط پیشرفت واقعی |
| **Notification Spam** | اعلان‌های بیش از حد | فقط اعلان‌های حیاتی |
| **Anthropomorphization** | "دارم فکر می‌کنم..." | "در حال پردازش..." |
| **Hidden Failures** | مخفی کردن retry‌ها | تمام retry‌ها نمایان |
| **Magic Mode** | حالت کاملاً خودکار | همیشه نظارت انسانی |
| **Optimistic UI (Critical)** | نمایش موفقیت قبل از تأیید | فقط برای اکشن‌های غیر حساس |
| **Dark Patterns** | confirm-shaming | دکمه‌های خنثی و برابر |

### ۸.۴ Loading & Empty States

**Loading States:**
- Skeleton UI مطابق شکل المان واقعی
- بدون spinner بزرگ وسط صفحه
- Progressive loading (محتوای اصلی اول)

**Empty States:**
- پیام واضح و کاربرپسند
- Action button مشخص (CTA)
- آیکون مرتبط (نه emoji)
- مثال: "No active tasks. Start a new goal to begin." + [Start New Task]

**Error States:**
- پیام خطا با زبان ساده
- دکمه Retry (اگر قابل retry)
- جزئیات فنی پشت expandable
- هرگز silent fail نکنید

---

## بخش ۹: ساختار پروژه

### ۹.۱ Folder Structure

```
frontend/
├── app/                          # Next.js App Router
│   ├── [locale]/                 # i18n routing
│   │   ├── layout.tsx            # Root layout (App Shell)
│   │   ├── page.tsx              # Dashboard (/)
│   │   ├── tasks/
│   │   │   ├── page.tsx          # Task list
│   │   │   └── [taskId]/
│   │   │       └── page.tsx      # Task detail
│   │   ├── hitl/
│   │   │   └── page.tsx          # HITL Center
│   │   ├── jobs/
│   │   │   └── page.tsx          # Jobs
│   │   ├── analytics/
│   │   │   └── page.tsx          # Analytics
│   │   ├── artifacts/
│   │   │   └── page.tsx          # Artifacts & Learning
│   │   ├── inspector/
│   │   │   └── page.tsx          # Why NOT?
│   │   └── settings/
│   │       └── page.tsx          # Settings
│   ├── api/                      # API proxy routes
│   │   └── [...path]/
│   │       └── route.ts
│   ├── globals.css               # Global styles + Tailwind
│   └── layout.tsx                # HTML skeleton
│
├── components/                   # React Components
│   ├── ui/                       # shadcn/ui base components
│   │   ├── button.tsx
│   │   ├── badge.tsx
│   │   ├── card.tsx
│   │   ├── input.tsx
│   │   ├── dialog.tsx
│   │   ├── dropdown-menu.tsx
│   │   ├── tooltip.tsx
│   │   ├── skeleton.tsx
│   │   ├── sheet.tsx
│   │   ├── tabs.tsx
│   │   ├── select.tsx
│   │   ├── slider.tsx
│   │   ├── switch.tsx
│   │   ├── progress.tsx
│   │   └── ...
│   ├── atoms/                    # Custom atoms
│   │   ├── status-badge.tsx
│   │   ├── confidence-badge.tsx
│   │   ├── connection-status.tsx
│   │   └── metric-card.tsx
│   ├── molecules/                # Composed components
│   │   ├── timeline-event.tsx
│   │   ├── job-card.tsx
│   │   ├── artifact-card.tsx
│   │   └── hitl-mini-card.tsx
│   ├── organisms/                # Complex components
│   │   ├── task-control-panel.tsx
│   │   ├── hitl-decision-card.tsx
│   │   ├── activity-log.tsx
│   │   ├── chat-panel.tsx
│   │   ├── vision-panel.tsx
│   │   ├── plan-steps.tsx
│   │   └── system-health.tsx
│   ├── layout/                   # Layout components
│   │   ├── app-shell.tsx
│   │   ├── sidebar.tsx
│   │   ├── top-bar.tsx
│   │   ├── connection-bar.tsx
│   │   └── command-palette.tsx
│   └── providers/                # Context providers
│       ├── theme-provider.tsx
│       ├── query-provider.tsx
│       └── websocket-provider.tsx
│
├── hooks/                        # Custom React hooks
│   ├── use-health.ts
│   ├── use-tasks.ts
│   ├── use-jobs.ts
│   ├── use-metrics.ts
│   ├── use-analytics.ts
│   ├── use-inspector.ts
│   ├── use-replay.ts
│   ├── use-failures.ts
│   ├── use-teacher.ts
│   ├── use-latency.ts
│   ├── use-profiles.ts
│   └── use-keyboard-shortcuts.ts
│
├── lib/                          # Utilities & libraries
│   ├── api/
│   │   ├── client.ts             # API client base
│   │   └── errors.ts             # Error handling
│   ├── websocket/
│   │   ├── connection-manager.ts # WebSocket manager
│   │   └── message-handlers.ts   # Message routing
│   ├── contract/
│   │   └── validator.ts          # UI Contract validator
│   ├── i18n/
│   │   ├── config.ts             # Locale configuration
│   │   └── request.ts            # next-intl request config
│   ├── date.ts                   # Date formatting (Jalali/Gregorian)
│   ├── numbers.ts                # Number formatting (Persian/Latin)
│   └── utils.ts                  # General utilities (cn, etc.)
│
├── stores/                       # Zustand stores
│   ├── agent-store.ts            # Agent state (task, plan, etc.)
│   ├── ui-store.ts               # UI preferences (theme, sidebar)
│   └── chat-store.ts             # Chat messages
│
├── messages/                     # i18n translations
│   ├── en.json
│   └── fa.json
│
├── public/                       # Static assets
│   ├── fonts/
│   │   ├── inter/
│   │   ├── vazirmatn/
│   │   └── jetbrains-mono/
│   ├── images/
│   │   └── aria-logo.svg
│   └── favicon.ico
│
├── styles/                       # Additional styles
│   └── design-tokens.css         # CSS custom properties
│
├── types/                        # TypeScript types
│   ├── api.ts                    # API response types
│   ├── websocket.ts              # WebSocket message types
│   └── models.ts                 # Domain models
│
├── .env.local                    # Environment variables
├── .env.example                  # Environment template
├── next.config.ts                # Next.js configuration
├── tailwind.config.ts            # Tailwind configuration
├── tsconfig.json                 # TypeScript configuration
├── components.json               # shadcn/ui configuration
├── package.json
└── README.md
```

### ۹.۲ Naming Conventions

| نوع | Convention | مثال |
|-----|-----------|------|
| Components | PascalCase | `StatusBadge.tsx` |
| Files | kebab-case | `status-badge.tsx` |
| Hooks | camelCase با `use` | `useTaskStatus` |
| Stores | kebab-case با `-store` | `agent-store.ts` |
| Types | PascalCase | `TaskStatus`, `HITLRequest` |
| CSS Variables | kebab-case با `--` | `--background-subtle` |
| Translation Keys | dot.notation | `dashboard.title` |

### ۹.۳ Import Aliases

```json
// tsconfig.json
{
  "compilerOptions": {
    "paths": {
      "@/*": ["./src/*"],
      "@/components/*": ["./components/*"],
      "@/hooks/*": ["./hooks/*"],
      "@/lib/*": ["./lib/*"],
      "@/stores/*": ["./stores/*"],
      "@/types/*": ["./types/*"]
    }
  }
}
```

### ۹.۴ Environment Variables

```bash
# .env.local

# API Connection
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws

# Feature Flags
NEXT_PUBLIC_ENABLE_VOICE=false
NEXT_PUBLIC_ENABLE_COMMAND_PALETTE=true
NEXT_PUBLIC_ENABLE_DEBUG=false

# UI Defaults
NEXT_PUBLIC_DEFAULT_LOCALE=en
NEXT_PUBLIC_DEFAULT_THEME=dark

# WebSocket
NEXT_PUBLIC_WS_HEARTBEAT_INTERVAL=30000
NEXT_PUBLIC_WS_RECONNECT_DELAY=3000
NEXT_PUBLIC_WS_MAX_RECONNECT=10
```

---

## بخش ۱۰: اعمال UI Contract

### ۱۰.۱ Frontend Contract Validator

```typescript
// lib/contract/validator.ts

type UIActionType = 
  | "start_task" | "pause_task" | "resume_task" | "stop_task"
  | "hitl_respond" | "send_chat" | "change_settings"
  | "view_screenshot" | "view_activity_log" | "view_plan_steps" | "view_status";

type ForbiddenAction = 
  | "execute_tools" | "mutate_memory" | "inject_events" 
  | "override_safety" | "force_trust" | "trigger_learning";

interface ValidationResult {
  allowed: boolean;
  action: UIActionType;
  reason?: string;
  warnings?: string[];
}

interface ContractContext {
  taskStatus: string;
  hitlActive: boolean;
  hitlAction?: string;
  goal?: string;
  message?: string;
  confirmed?: boolean;
}
```

### ۱۰.۲ Validation Rules

```typescript
const PRECONDITIONS: Record<UIActionType, (ctx: ContractContext) => boolean> = {
  start_task:    (ctx) => ctx.taskStatus === "idle" && !!ctx.goal && ctx.goal.length >= 10,
  pause_task:    (ctx) => ctx.taskStatus === "running",
  resume_task:   (ctx) => ctx.taskStatus === "paused",
  stop_task:     (ctx) => ["running", "paused"].includes(ctx.taskStatus) && ctx.confirmed === true,
  hitl_respond:  (ctx) => ctx.hitlActive && ["done", "skip", "abort", "retry"].includes(ctx.hitlAction ?? ""),
  send_chat:     (ctx) => (ctx.message?.length ?? 0) <= 2000,
  change_settings: () => true,
  view_screenshot: () => true,
  view_activity_log: () => true,
  view_plan_steps: () => true,
  view_status: () => true,
};

const RATE_LIMITS: Partial<Record<UIActionType, { max: number; windowSec: number }>> = {
  send_chat:  { max: 10, windowSec: 60 },
  start_task: { max: 5, windowSec: 60 },
};
```

### ۱۰.۳ Integration with Components

هر کامپوننت قبل از ارسال action، آن را validate می‌کند:

```typescript
// Example: TaskControlPanel integration
function handleStart() {
  const result = contractValidator.validate("start_task", {
    taskStatus: agentStore.taskStatus,
    goal: goalInput,
  });
  
  if (!result.allowed) {
    toast.error(result.reason);
    return;
  }
  
  agentStore.startTask(goalInput);
}
```

### ۱۰.۴ Forbidden Action Prevention

```typescript
// Compile-time: forbidden actions don't have handlers
// Runtime: validator blocks any unexpected action

const FORBIDDEN_ACTIONS = new Set<ForbiddenAction>([
  "execute_tools",
  "mutate_memory",
  "inject_events",
  "override_safety",
  "force_trust",
  "trigger_learning",
]);

// This should NEVER be callable from UI code
// If someone tries, it's logged as a contract violation
function reportViolation(action: string) {
  console.error(`[CONTRACT VIOLATION] Attempted: ${action}`);
  // Send to backend audit log
}
```

---

## بخش ۱۱: بودجه عملکرد

### ۱۱.۱ Core Web Vitals Targets

| متریک | هدف | اهمیت |
|--------|-----|-------|
| **LCP** (Largest Contentful Paint) | < 1.5s | بارگذاری اولیه |
| **FID** (First Input Delay) | < 50ms | واکنش‌پذیری |
| **CLS** (Cumulative Layout Shift) | < 0.05 | پایداری بصری |
| **INP** (Interaction to Next Paint) | < 100ms | تعاملات |
| **TTFB** (Time to First Byte) | < 200ms | سرور |

### ۱۱.۲ Bundle Size Budget

| بخش | حداکثر سایز (gzipped) |
|-----|----------------------|
| **Initial JS** | < 100KB |
| **Per-page chunk** | < 50KB |
| **Total JS** | < 350KB |
| **Total CSS** | < 30KB |
| **Fonts** | < 100KB (subset) |

### ۱۱.۳ Optimization Strategy

| تکنیک | پیاده‌سازی |
|--------|-----------|
| **Code Splitting** | Next.js automatic + dynamic imports |
| **Image Optimization** | `next/image` با responsive sizes |
| **Font Optimization** | `next/font` با subset و display swap |
| **Tree Shaking** | فقط import آنچه نیاز است |
| **Prefetching** | `<Link>` prefetch for probable navigations |
| **Virtual Scrolling** | برای ActivityLog با هزاران event |
| **Debounce/Throttle** | برای search input و WebSocket events |
| **Memoization** | `React.memo` برای کامپوننت‌های سنگین |

### ۱۱.۴ Performance Monitoring

```typescript
// lib/performance.ts

// Report Core Web Vitals to backend
export function reportWebVitals(metric: {
  name: string;
  value: number;
  label: string;
}) {
  // Send to /api/metrics or analytics service
  if (metric.name === "LCP" && metric.value > 1500) {
    console.warn(`LCP exceeded budget: ${metric.value}ms`);
  }
}
```

---

## بخش ۱۲: برنامه مهاجرت

### ۱۲.۱ مرحله ۱: Setup (هفته ۱)

- ایجاد پروژه Next.js 15 در `frontend/`
- نصب و پیکربندی: TypeScript, Tailwind, shadcn/ui, next-intl, next-themes
- پیاده‌سازی Design Tokens
- پیاده‌سازی App Shell (Sidebar + Top Bar)
- اتصال به backend API (health check)
- Verify: UI بالا می‌آید و به backend متصل می‌شود

### ۱۲.۲ مرحله ۲: Core Pages (هفته ۲-۳)

- Dashboard page (متریک‌ها، system health)
- Task View page (plan steps, vision panel, activity log, controls)
- HITL Center page (decision cards)
- WebSocket integration (real-time updates)
- Verify: تسک قابل شروع/توقف/ادامه، HITL کار می‌کند

### ۱۲.۳ مرحله ۳: Workspace Pages (هفته ۴)

- Jobs page (search, filter, apply)
- Analytics page (charts, metrics)
- Artifacts page (skills, policies, confidence)
- Inspector page (why NOT?)
- Verify: تمام صفحات با داده‌های واقعی کار می‌کنند

### ۱۲.۴ مرحله ۴: Polish (هفته ۵)

- Settings page (کامل)
- i18n (فارسی کامل + RTL)
- Dark/Light theme
- Keyboard shortcuts + Command Palette
- Loading/Empty/Error states
- Verify: تجربه کاربری یکپارچه

### ۱۲.۵ مرحله ۵: Migration (هفته ۶)

- اجرای موازی (Streamlit:8501 + Next.js:3000)
- تست مقایسه‌ای Feature Parity
- حذف Streamlit از production (نگه‌داشتن به عنوان fallback)
- به‌روزرسانی مستندات و README

### ۱۲.۶ Feature Parity Checklist

| ویژگی | Streamlit فعلی | React جدید |
|-------|---------------|-----------|
| Chat با LLM | ✅ | ⬜ |
| Browser View (screenshot) | ✅ | ⬜ |
| Activity Log | ✅ | ⬜ |
| HITL Panel | ✅ | ⬜ |
| Task Controls (Start/Pause/Stop) | ✅ | ⬜ |
| Status Bar | ✅ | ⬜ |
| Step Panel | ✅ | ⬜ |
| Dashboard Metrics | ✅ | ⬜ |
| Jobs Management | ✅ | ⬜ |
| Settings | ✅ | ⬜ |
| Analytics Charts | ✅ | ⬜ |
| Dark Mode | ✅ | ⬜ |
| Persian / RTL | ✅ | ⬜ |
| Voice Input | ✅ (optional) | ⬜ |
| WebSocket Updates | ✅ (basic) | ⬜ |
| --- جدید --- | --- | --- |
| HITL Center (dedicated) | ❌ | ⬜ |
| Artifacts & Learning | ❌ | ⬜ |
| Inspector (Why NOT?) | ❌ | ⬜ |
| Data Transparency | ❌ | ⬜ |
| Command Palette | ❌ | ⬜ |
| Keyboard Shortcuts | ❌ | ⬜ |
| UI Contract Enforcement | ❌ (backend) | ⬜ |
| Confidence Visualization | ❌ | ⬜ |
| Trust Level Display | ❌ | ⬜ |
| Connection Status | ❌ (basic) | ⬜ |
| Responsive Layout | ❌ (limited) | ⬜ |

### ۱۲.۷ سازگاری Backend

**Backend تغییر نمی‌کند.** فرانت‌اند جدید از همان API‌ها و WebSocket endpoint‌ها استفاده می‌کند:

- تمام `GET/POST /api/*` endpoints بدون تغییر
- WebSocket `/ws/session/{sessionId}` بدون تغییر
- CORS settings فقط origin جدید (`localhost:3000`) اضافه می‌شود

```yaml
# .env update
CORS_ORIGINS=http://localhost:8501,http://localhost:3000
```

---

## خلاصه اجرایی

| بخش | توضیح |
|-----|-------|
| **فریم‌ورک** | Next.js 15 + TypeScript + shadcn/ui + Tailwind CSS v4 |
| **سبک** | Modern SaaS — مینیمال، تمیز، حرفه‌ای |
| **صفحات** | ۸ صفحه: Dashboard, Tasks, HITL, Jobs, Analytics, Artifacts, Inspector, Settings |
| **Real-time** | WebSocket با auto-reconnect + TanStack Query |
| **i18n** | فارسی (RTL) + انگلیسی (LTR) با کیفیت یکسان |
| **تم** | تاریک (پیش‌فرض) + روشن |
| **Contract** | UI Contract v1.0 در frontend enforce می‌شود |
| **عملکرد** | LCP < 1.5s, Bundle < 350KB, CLS < 0.05 |
| **مهاجرت** | ۶ هفته — اجرای موازی با Streamlit |
| **Backend** | بدون تغییر — فقط CORS origin اضافه می‌شود |

---

*این سند، مشخصات کامل طراحی و معماری UI جدید ARIA است. پیاده‌سازی بر اساس این سند انجام خواهد شد.*
