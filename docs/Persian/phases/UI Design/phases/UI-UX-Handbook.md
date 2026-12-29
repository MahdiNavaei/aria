---
title: "UI/UX Handbook — راهنمای حرفه‌ای طراحی و پیاده‌سازی"
version: v1.1
date: "2026-02-15"
status: final
type: handbook
audience: design-team, frontend-team, qa
changelog:
  - v1.1: Event semantics، No dead ends، Taxonomy، Info hierarchy، Integrations، Playground، Motion policy
  - v1.0: راهنمای جامع UI/UX برای تمام فازها
---

# UI/UX Handbook — راهنمای حرفه‌ای ARIA Mission Control

<div align="center">

**چگونه در تمام فازها UI/UX را رعایت کنیم — از Design System تا Migration**

زیبایی بصری · سازگاری · دسترس‌پذیری · کیفیت حرفه‌ای

</div>

---

## فهرست مطالب

1. [فلسفه و اصول](#۱-فلسفه-و-اصول)
2. [چک‌لیست قبل از هر فاز](#۲-چکلیست-قبل-از-هر-فاز)
3. [زیبایی بصری و Polish](#۳-زیبایی-بصری-و-polish)
4. [رعایت UI/UX در هر فاز](#۴-رعایت-uiux-در-هر-فاز)
5. [Event→UI Rules و No Dead Ends](#۵-eventui-rules-و-no-dead-ends)
6. [چارچوب تصمیم‌گیری](#۶-چارچوب-تصمیمگیری)
7. [واژه‌نامه (Taxonomy)](#۷-واژهنامه-taxonomy)
8. [Integrations و Identity](#۸-integrations-و-identity)
9. [Playground و QA Harness](#۹-playground-و-qa-harness)
10. [Motion Policy](#۱۰-motion-policy)
11. [QA و Review](#۱۱-qa-و-review)
12. [مراجع و ارجاعات](#۱۲-مراجع-و-ارجاعات)

---

## ۱. فلسفه و اصول

### ۱.۱ قانون طلایی

```
UI = Mirror + Intent Sender

UI هیچ‌وقت تصمیم نمی‌گیرد.
UI هیچ‌وقت اجرا نمی‌کند.
UI فقط می‌بیند و درخواست می‌کند.
```

هر المان UI باید یا **وضعیت را منعکس کند** یا **قصد کاربر را ارسال کند**. هیچ‌کدام از این دو نباشد → حذف یا بازطراحی.

### ۱.۲ پنج اصل طراحی ARIA

| اصل | معنی عملی | چک ساده |
|-----|-----------|----------|
| **CALMNESS** | آرامش بصری — فضای سفید، رنگ‌های محافظه‌کارانه، انیمیشن هدفمند | آیا صفحه شلوغ است؟ آیا رنگ‌ها جیغ می‌زنند؟ |
| **PREDICTABILITY** | پیش‌بینی‌پذیری — لایه‌بندی ثابت، رفتار یکسان | آیا کاربر می‌داند کجا چه چیزی پیدا می‌کند؟ |
| **SAFETY VISIBILITY** | نمایان بودن ایمنی — Trust، خطا، Block reason همیشه دیده می‌شوند | آیا اطلاعات حیاتی پنهان نیست؟ |
| **PROGRESSIVE DISCLOSURE** | افشای تدریجی — L1 → L2 → L3 → L4 | آیا کاربر می‌تواند بدون غرق شدن عمیق شود؟ |
| **SINGLE SOURCE OF TRUTH** | یک منبع حقیقت — یک چت، یک Inbox | آیا اطلاعات تکراری یا متناقض وجود دارد؟ |

### ۱.۳ سبک بصری: Modern SaaS

| ویژگی | الهام | الزام در ARIA |
|-------|------|---------------|
| **ناوبری** | Linear | Sidebar تمیز، آیکون‌های مینیمال، Command Palette |
| **تایپوگرافی** | Vercel | سلسله‌مراتب واضح، فونت‌های تمیز |
| **رنگ‌بندی** | Raycast | تم تاریک حرفه‌ای، لهجه‌رنگ فقط برای اطلاعات مهم |
| **Data Display** | Linear | جداول تمیز، متریک‌کارت‌های شیک |
| **انیمیشن** | Framer | حرکات نرم و هدفمند — فقط برای state change |

---

## ۲. چک‌لیست قبل از هر فاز

قبل از شروع هر فاز پیاده‌سازی، این موارد را تأیید کن:

### ۲.۱ Design Tokens (فاز ۰۳ به بعد)

- [ ] هیچ رنگ خام (`text-zinc-50`, `bg-blue-500`) در کامپوننت‌ها نیست
- [ ] فقط semantic tokens: `--surface-1`, `--text-1`, `--intent-primary`, ...
- [ ] Motion با `prefers-reduced-motion` override شده
- [ ] Contrast ≥ 4.5:1 برای متن اصلی

### ۲.۲ Layout و ساختار

- [ ] App Shell (Sidebar, TopBar, Connection Bar) ثابت است
- [ ] Breadcrumb یا عنوان صفحه واضح است
- [ ] max-width محتوا (۱۲۸۰px) رعایت شده
- [ ] Responsive: موبایل با drawer، تبلت با sidebar جمع‌شده

### ۲.۳ States (همیشه)

- [ ] Loading: Skeleton matching layout — نه فقط spinner
- [ ] Empty: Message + CTA مشخص
- [ ] Error: Inline + Retry — Toast فقط برای global
- [ ] Disabled: `--surface-disabled` + opacity

### ۲.۴ دسترس‌پذیری

- [ ] Focus visible روی همه interactive elements
- [ ] Keyboard navigation کامل (Tab, Enter, Escape)
- [ ] Labels برای form controls
- [ ] ARIA فقط وقتی لازم — نه بیش از حد

### ۲.۵ RTL و i18n

- [ ] URL, Code, IDs همیشه LTR
- [ ] آیکون‌های جهت‌دار در RTL mirror
- [ ] متن‌ها از messages (en.json, fa.json)
- [ ] اعداد با `toPersianNumber` در locale=fa

---

## ۳. زیبایی بصری و Polish

### ۳.۱ سلسله‌مراتب بصری

```
سطح ۱ (بالاترین): Action Required — HITL، Clarification، CTA اصلی
سطح ۲: وضعیت فعلی — Status، Trust، Active Run
سطح ۳: محتوای اصلی — لیست، جدول، کارت‌ها
سطح ۴: جزئیات — توضیحات، metadata
سطح ۵: کم‌رنگ — muted، secondary
```

**قانون:** هر صفحه حداکثر **یک** نقطه تمرکز اصلی. بقیه سلسله‌مراتب را دنبال کنند.

### ۳.۲ فضای سفید و تنفس

| منطقه | حداقل spacing |
|-------|---------------|
| بین بخش‌های اصلی | 24px (space-y-6) |
| بین المان‌های مرتبط | 12px (space-y-3) |
| بین المان‌های یک گروه | 8px (gap-2) |
| padding کارت/پانل | 16px (p-4) تا 24px (p-6) |

**قانون:** فضای سفید = تنفس. شلوغی = استرس. Mission Control باید آرام باشد.

### ۳.۳ مرزها و سایه‌ها

| المان | Token | توضیح |
|-------|-------|-------|
| کارت معمولی | `--border-1` | مرز ظریف |
| کارت hover/selected | `--border-2` | مرز پررنگ‌تر |
| Dropdown/Modal | `--shadow-2`, `--shadow-3` | سایه برای elevation |
| دکمه اصلی | `--intent-primary` | فقط یک دکمه primary در هر منطقه |

**ضدالگو:** همه کارت‌ها با سایه سنگین — خسته‌کننده و شلوغ.

### ۳.۴ انیمیشن و Motion

Micro: 120ms (hover/focus). Overlay open/close: 180–240ms (fade+scale). **جزئیات کامل:** [بخش ۱۰ Motion Policy](#۱۰-motion-policy).

### ۳.۵ آیکون‌ها

| اندازه | کاربرد |
|--------|--------|
| 16px | درون دکمه، کنار متن کوچک |
| 20px | در Sidebar، در MetricCard |
| 24px | در عنوان‌ها، CTA بزرگ |

**قانون:** Lucide Icons — یکپارچه. از mix کردن کتابخانه‌های آیکون خودداری کن.

### ۳.۶ Typography

| سطح | Token | کاربرد |
|-----|-------|--------|
| H1 | text-3xl, font-semibold | عنوان صفحه |
| H2 | text-2xl, font-semibold | بخش اصلی |
| H3 | text-xl, font-medium | زیربخش |
| Body | text-base | متن اصلی |
| Secondary | text-sm, text-muted | توضیحات |
| Caption | text-xs, text-muted | metadata، badge |

**قانون:** حداکثر ۳ سطح سلسله‌مراتب در یک view. بیشتر = سردرگمی.

### ۳.۷ Information Hierarchy Rules — قوانین سلسله‌مراتب اطلاعات

برای اینکه در عمل همه صفحات شبیه هم و **Linear/Vercel-grade** دربیایند:

| # | قانون | الزام |
|---|-------|-------|
| 1 | **یک CTA primary** | در هر صفحه فقط **۱** CTA primary در viewport اصلی |
| 2 | **کارت read-only** | هر کارت اگر CTA ندارد، باید «read-only value» باشد و **خیلی کم‌تزئین** |
| 3 | **متن ثانویه** | متن‌های ثانویه همیشه `text-sm` و `muted` — **نه** هم‌اندازهٔ محتوا |

---

## ۴. رعایت UI/UX در هر فاز

### Foundation (۰۳–۰۶)

| فاز | تمرکز UI/UX |
|-----|-------------|
| **03 Design System** | Tokens فقط semantic؛ Contrast؛ Motion با reduced-motion |
| **04 App Shell** | Layout ثابت؛ Connection Bar با stateهای واضح؛ Trust در Footer |
| **05 Atoms** | API یکسان (variant, size, label)؛ Focus ring؛ Disabled state |
| **06 Molecules** | MetricCard خوانا؛ TimelineEvent با source color؛ ConnectionStatus با dot |

**چک نهایی:** آیا هر کامپوننت در Dark و Light و RTL درست کار می‌کند؟

### Core Ops (۰۷–۱۴)

| فاز | تمرکز UI/UX |
|-----|-------------|
| **07 Dashboard** | Action Required Strip بالاترین؛ یک نگاه = وضعیت کل |
| **08 Inbox** | Queue قابل تریاژ؛ CTA مستقیم؛ حداکثر ۲ کلیک تا اقدام |
| **09 Runs List** | جدول تمیز؛ فیلتر/جستجو واضح؛ ورود به Run Detail روشن |
| **10 Run Detail L1** | Status/Trust/Block همیشه؛ Next step؛ Action CTA |
| **11 Run Detail L2** | پنل‌ها Collapsed با summary؛ Progressive Disclosure |
| **12 Timeline** | Jump anchors؛ اسکراب؛ جهت در RTL |
| **13 ChatSheet** | Context Pill؛ یک چت؛ Run tag روی پیام‌ها |
| **14 HITL** | Risk + Proposed action + Impact + Audit؛ تصمیم روشن |

**چک نهایی:** آیا از Inbox تا پاسخ/HITL حداکثر ۲ کلیک است؟

### Workspace (۱۵–۱۸)

| فاز | تمرکز UI/UX |
|-----|-------------|
| **15 Jobs** | کارت‌های شغل خوانا؛ Apply CTA؛ جستجو سریع |
| **16 Analytics** | Charts با lazy-load؛ Period selector؛ Learning progress واضح |
| **17 Artifacts** | Grid تمیز؛ ArtifactCard با metadata؛ لینک به Run |
| **18 Inspector** | Why NOT با evidence؛ Compare Runs؛ Replay — No dead ends |

**چک نهایی:** آیا cross-link به Run/Inbox/Chat وجود دارد؟

### System & Integration (۱۹–۲۳)

| فاز | تمرکز UI/UX |
|-----|-------------|
| **19 Settings** | تب‌ها واضح؛ Policy با confirm؛ Advanced readiness-gated |
| **20 WebSocket** | InboxItem برای هر event؛ dedupe؛ Badge به‌روز |
| **21 i18n** | RTL کامل؛ فونت Vazirmatn؛ تقویم جلالی |
| **22 Performance** | LCP < 1.5s؛ Skeleton قبل از data؛ Lazy charts |
| **23 Migration** | Parallel run بدون تداخل UX |

**چک نهایی:** آیا Settings با confirm برای Policy تغییرات امن است؟

---

## ۵. Event→UI Rules و No Dead Ends

### ۵.۱ Event Semantics — الزامات هر Blocker Event

هر رویدادی که اجرا را **متوقف** یا **نیازمند اقدام** می‌کند، باید این چهار الزام را داشته باشد:

| # | الزام | توضیح |
|---|-------|-------|
| 1 | **InboxItem** | یک آیتم در Inbox با type، severity، و dedupe_key |
| 2 | **Run L1** | در Run Detail L1 دیده شود — Status، Block reason، Next step |
| 3 | **Timeline Jump** | در Timeline یک anchor/jump point داشته باشد |
| 4 | **CTA مشخص** | حداقل یکی: [Open Chat] / [Go HITL] / [Open Inspector] |

**مثال:** `clarification.requested` → InboxItem (type: clarification) + Run L1 «Blocked: clarification» + Timeline jump + [Open Chat].

### ۵.۲ No Dead Ends Matrix

برای هر وضعیت Run، کاربر **حتماً** مسیر اقدام دارد. هیچ صفحه‌ای «راه بسته» ندهد.

| وضعیت Run | Inbox | Run L1 | CTA اصلی | مسیر بعدی |
|-----------|-------|--------|----------|-----------|
| **Blocked (clarification)** | InboxItem | «Blocked: clarification» | [Open Chat] | ChatSheet → پاسخ |
| **Blocked (HITL)** | InboxItem | «Blocked: HITL» | [Go HITL] | HITL Center → تصمیم + evidence |
| **Failed** | InboxItem (failure) | «Failed» + reason | [Open Inspector] | Inspector → Why NOT، evidence |
| **Completed** | — | «Completed» | [View Artifacts] / [Summary] | Artifacts یا Run summary |
| **Running** | — | «Running» + Next step | [Pause] / [Stop] | کنترل اجرا |

**قانون:** اگر کاربر در یک صفحه «گیر» کرد و نمی‌داند بعدش چه کند → Dead end. باید CTA یا cross-link وجود داشته باشد.

---

## ۶. چارچوب تصمیم‌گیری

### ۶.۱ «این المان کجا باید باشد؟»

| سوال | پاسخ |
|------|------|
| وضعیت کلی سیستم؟ | TopBar یا Connection Bar |
| وضعیت یک Run؟ | Run Detail L1 یا Inbox item |
| اقدام فوری؟ | Action Required Strip یا Inbox CTA |
| تنظیمات؟ | Settings |
| جزئیات عمیق؟ | L2/L3 یا Inspector |

### ۶.۲ «Loading یا Skeleton؟»

| حالت | انتخاب |
|------|---------|
| کل صفحه بارگذاری می‌شود | Skeleton matching layout |
| یک بخش کوچک | Spinner محلی (درون همان بخش) |
| دکمه/فرم submit | Spinner روی دکمه + disable |
| داده از cache | بدون loading — نمایش فوری |

### ۶.۳ «Toast یا Inbox؟»

| رویداد | Toast | Inbox |
|--------|-------|-------|
| Clarification | ✓ (آگاه‌سازی) | ✓ (اقدام) |
| HITL | ✓ | ✓ |
| خطای موقت | ✓ | — |
| خطای نیازمند اقدام | ✓ | ✓ (failure) |
| موفقیت عملیات | ✓ (کوتاه) | — |

**قانون:** Toast = لحظه‌ای. Inbox = صف دائمی. هر event مهم = هر دو.

### ۶.۴ «چند دکمه primary؟»

| منطقه | تعداد |
|-------|-------|
| یک کارت/پانل | حداکثر ۱ |
| یک صفحه | حداکثر ۲ (مثلاً «Start Task» + «Open Inbox») |
| یک Modal | حداکثر ۱ (عملیات اصلی) |

**قانون:** Primary = مهم‌ترین اقدام. بقیه secondary یا ghost.

---

## ۷. واژه‌نامه (Taxonomy)

| اصطلاح | تعریف |
|--------|-------|
| **Task** | Goal / Intent — مثلاً «Apply to 20 AI roles». یک Task می‌تواند چند Run داشته باشد. |
| **Run** | یک instance اجرا — هر بار Start با trace، timeline، replay. Run = واحد نظارت و کنترل. |
| **InboxItem** | یک آیتم در Inbox با type (clarification/hitl/approval/failure)، severity، و CTA. |
| **HITL** | Human-in-the-Loop — تصمیم انسانی در لحظه حساس (مثلاً تأیید پرداخت، حل CAPTCHA). |
| **Evidence** | مدرک قابل استناد — screenshot، event_id، constraint — برای Why NOT و Audit. |
| **Trace** | دنبالهٔ رویدادهای یک Run — برای Replay و Inspector. |
| **Artifact** | خروجی ذخیره‌شده — skill، policy، rule — قابل مشاهده در Artifacts. |
| **Status** | وضعیت **اجرایی** Run: running، blocked، completed، failed. |
| **Trust** | سطح **خودکارسازی** مجاز: DELEGATE / ACT / OBSERVE / ASSIST — Policy، نه وضعیت لحظه‌ای. |
| **Action required** | هر وضعیتی که **نیازمند اقدام کاربر** است: clarification، HITL، approval، failure. |

**تفاوت Status و Trust:** Status = «الان چه اتفاقی افتاده» (running/blocked). Trust = «چقدر به عامل اجازه می‌دهیم خودکار عمل کند» (Policy).

---

## ۸. Integrations و Identity

### ۸.۱ Resume Upload UX

| ویژگی | الزام |
|-------|-------|
| **Versioning** | نمایش نسخهٔ فعلی رزومه؛ امکان آپلود نسخهٔ جدید با replace |
| **Preview** | پیش‌نمایش مهارت‌ها/سوابق استخراج‌شده قبل از تأیید |
| **Redaction** | هشدار برای داده‌های حساس (تلفن، ایمیل) — امکان redact قبل از ذخیره |

### ۸.۲ OAuth Connect UX

| ویژگی | الزام |
|-------|-------|
| **Connected state** | نمایش واضح: provider، ایمیل/نام، تاریخ اتصال |
| **Revoke** | دکمه Disconnect با confirm — «آیا مطمئن هستید؟» |
| **Scopes visibility** | لیست scopeهای درخواستی (مثلاً email، profile) قبل از Connect |

### ۸.۳ Security UX

| ویژگی | الزام |
|-------|-------|
| **Credentials warning** | هشدار برای فیلدهای حساس (password، token) — «این داده ذخیره می‌شود» |
| **LTR islands** | Token، ID، URL همیشه در `dir="ltr"` یا `unicode-bidi: isolate` |
| **Copy** | دکمه Copy برای token/ID — بدون نمایش کامل در متن |

---

## ۹. Playground و QA Harness

صفحهٔ داخلی `/playground/ui` به عنوان **Deliverable دائمی** الزامی است:

| قابلیت | توضیح |
|--------|-------|
| **Dark/Light/RTL toggle** | سوئیچ سریع برای تست تم و جهت |
| **State showcase** | نمایش تمام stateهای atoms/molecules: default، hover، focus، disabled، error |
| **نمونه‌های Inbox/Run/Timeline** | نمونهٔ InboxItemRow، RunDetail L1، TimelineEvent برای QA بصری |

**هدف:** کیفیت بصری و ثبات UI بالا؛ مناسب برای ارائه و دمو.

---

## ۱۰. Motion Policy

### ۱۰.۱ نگه دار (کم‌خطر، ROI بالا)

| نوع | مدت | کجاها | چی | چرا |
|-----|-----|-------|-----|-----|
| **Micro interactions** | 120ms | همه‌جا (Buttons، Inputs، Tabs، Row hover) | hover/focus با تغییر رنگ، border، opacity — **بدون حرکت مکانی** | NN/g: motion کوتاه و unobtrusive |
| **Open/Close overlay** | 180–240ms | Dropdown، Popover، Dialog، Sheet | fade + scale کم (0.98→1) — **نه** slide طولانی | meaningful motion — «چی باز شد» |

### ۱۰.۲ حذف یا محدود کن

| نوع | کجاها | چی بردار | جایگزین | چرا |
|-----|-------|----------|---------|-----|
| **Page transitions** | Dashboard، Inbox، Runs، Run Detail، Inspector، Analytics | هر page transition روی تغییر route | — | Apple: پرهیز از motion پرتکرار؛ NN/g: roadblock |
| **Looping motion** | Inbox، Timeline، HITL، Inspector | shimmer، ربات فکرکننده، background motion | — | تمرکز روی تصمیم و evidence |
| **Row insertion** | Inbox list، Timeline، Runs list | slide-in برای آیتم جدید | highlight کوتاه یا badge «New» | burst events → disorientation |
| **Skeleton shimmer** | Runs، Timeline، Inspector | shimmer/pulse | skeleton ثابت | reduce-motion؛ آزاردهنده |

### ۱۰.۳ Motion صفحه‌به‌صفحه

| صفحه | Keep | Remove |
|------|------|--------|
| **Dashboard** | hover/focus + modal open/close | page transition، chart entrance |
| **Inbox** | hover/focus + DetailPanel open/close | list-item slide-in، loop، highlight طولانی |
| **Runs List** | hover/focus + filters/dropdown | reorder animations |
| **Run Detail + Timeline** | panel expand/collapse کوتاه | auto-scroll، parallax |
| **ChatSheet** | sheet open/close (fade/scale) | typing indicator متحرک/loop |
| **HITL Center** | focus/hover + باز/بسته شدن توضیحات | هر motion نمایشی |
| **Inspector** | drawer open/close | transition طولانی نمودار/لیست |

### ۱۰.۴ Reduced Motion — الزام رسمی

> **قانون (WCAG 2.2، W3C C39):** اگر `prefers-reduced-motion: reduce`:
>
> - هر animation غیرضروری **خاموش**
> - هر حرکت مکانی (x/y/slide) → **opacity** یا حذف
> - loopها **کلاً off**
>
> در React/Framer: `useReducedMotion` از [motion.dev](https://motion.dev/docs/react-use-reduced-motion).

### ۱۰.۵ مراجع Motion

- [Apple HIG — Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
- [NN/g — Animation for Attention](https://www.nngroup.com/articles/animation-usability/)
- [NN/g — Role of Animation in UX](https://www.nngroup.com/articles/animation-purpose-ux/)
- [WCAG 2.2 — Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- [W3C C39 — prefers-reduced-motion](https://www.w3.org/WAI/WCAG22/Techniques/css/C39)
- [web.dev — prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion)
- [MDN — prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)
- [Material M2 — Motion](https://m2.material.io/design/motion/understanding-motion.html)
- [Material M3 — Easing & Duration](https://m3.material.io/styles/motion/easing-and-duration)
- [Radix — Animation guide](https://www.radix-ui.com/primitives/docs/guides/animation)
- [Motion.dev — useReducedMotion](https://motion.dev/docs/react-use-reduced-motion)
- [Motion.dev — Accessibility](https://motion.dev/docs/react-accessibility)

---

## ۱۱. QA و Review

### ۱۱.۱ چک‌لیست Review هر PR

**Visual:**
- [ ] سلسله‌مراتب واضح است
- [ ] فضای سفید کافی
- [ ] رنگ‌ها فقط semantic
- [ ] آیکون‌ها یکپارچه (Lucide)

**States:**
- [ ] Loading: Skeleton نه spinner تنها
- [ ] Empty: Message + CTA
- [ ] Error: Inline + Retry
- [ ] Disabled واضح است

**Interaction:**
- [ ] Hover/Focus روی interactive elements
- [ ] Keyboard navigation
- [ ] حداکثر ۲ کلیک تا اقدام اصلی

**A11y:**
- [ ] Contrast ≥ 4.5:1
- [ ] Focus visible
- [ ] Labels برای forms
- [ ] Screen reader friendly

**RTL:**
- [ ] Layout در RTL درست
- [ ] آیکون‌های جهت‌دار mirror
- [ ] اعداد/کد LTR

### ۱۱.۲ معیارهای حرفه‌ای بودن (Acceptance)

| معیار | الزام |
|-------|-------|
| **Inbox** | هیچ clarification/HITL/approval/failure بدون InboxItem |
| **کلیک‌ها** | از Inbox تا اقدام حداکثر ۲ کلیک |
| **Run Detail L1** | Status، Trust، Block reason، Next step، CTA |
| **Inspector** | Why NOT با evidence؛ cross-link؛ No dead ends |
| **Progressive Disclosure** | L1 → L2 → L3 → L4 — یک مسیر طبیعی |
| **Performance** | LCP < 1.5s؛ CLS < 0.05 |

### ۱۱.۳ ابزارهای پیشنهادی

| هدف | ابزار |
|-----|-------|
| Contrast | Chrome DevTools، axe DevTools |
| Keyboard nav | Tab through صفحه |
| RTL | Switch locale به fa |
| Performance | Lighthouse، Web Vitals |
| Reduced motion | System preferences |

---

## ۱۲. مراجع و ارجاعات

| سند | مسیر | کاربرد |
|-----|------|---------|
| **Design Spec** | [phase-00-ui-redesign.md](./phase-00-ui-redesign.md) | فلسفه، Design System، IA، صفحات |
| **Implementation Spec** | [phase-01-ui-implementation-spec.md](./phase-01-ui-implementation-spec.md) | Use When، States، Wireframes |
| **Technical Spec** | [phase-02-ui-technical-spec.md](./phase-02-ui-technical-spec.md) | API/WS، Stores |
| **Design System** | [phases/phase-03-design-system.md](./phases/phase-03-design-system.md) | Tokens، Motion، A11y |
| **Component Conventions** | [component-api-conventions.md](./component-api-conventions.md) | Naming، RTL، States |
| **Phase Index** | [phases/phase-index.md](./phases/phase-index.md) | فهرست فازها، وابستگی‌ها |

---

## خلاصه: قوانین طلایی UI/UX در ARIA

1. **UI = Mirror + Intent** — یا وضعیت یا قصد؛ نه چیز دیگر.
2. **Semantic tokens فقط** — هیچ رنگ خام در کامپوننت.
3. **Skeleton برای Loading** — نه فقط spinner.
4. **حداکثر ۲ کلیک** — از Inbox تا اقدام.
5. **یک CTA primary** — هر صفحه فقط ۱ در viewport اصلی.
6. **Progressive Disclosure** — L1 → L2 → L3 → L4.
7. **فضای سفید** — تنفس، نه شلوغی.
8. **Motion هدفمند** — Micro 120ms؛ Overlay 180–240ms؛ بدون page transition و loop.
9. **No dead ends** — هر وضعیت Run مسیر CTA مشخص دارد.
10. **Contrast + Focus + RTL + Reduced motion** — دسترس‌پذیری همیشه.

---

*این راهنما برای تمام فازهای پیاده‌سازی UI ARIA Mission Control معتبر است. قبل از شروع هر فاز و در هر Review از آن استفاده کنید.*
