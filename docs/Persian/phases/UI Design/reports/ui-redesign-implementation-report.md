---
title: "گزارش پیاده‌سازی UI Mission Control — وضعیت فعلی"
version: v1.1
date: "2026-02-16"
status: in-progress
changelog:
  - v1.1: Audit کامل — اصلاح openChat=1، i18n ConnectionBar، Breadcrumbs runId، Command Palette
---

# گزارش جامع پیاده‌سازی UI جدید ARIA Mission Control

این گزارش وضعیت فعلی پیاده‌سازی UI جدید (Run‑centric + Inbox + ChatSheet) را بر اساس فازهای تعریف‌شده در `phase-index.md` و اسناد تفکیکی فازها جمع‌بندی می‌کند.

## ۱. خلاصهٔ وضعیت

- **فازهای کاملاً پیاده‌سازی‌شده در فرانت‌اند:**
  - **۰۳ Design System**
  - **۰۴ App Shell**
  - **۰۵ Atoms**
  - **۰۶ Molecules**
  - **۰۷ Dashboard**
  - **۰۸ Inbox**
  - **۰۹ Runs List**
  - **۱۰ Run Detail L1**
  - **۱۱ Run Detail L2 (Panelها)**
  - **۱۳ ChatSheet**
- **فازهای هنوز پیاده‌سازی‌نشده / ناقص:**
  - **۱۲ Run Detail Timeline**
  - **۱۴ HITL Center v2**
  - **۱۵–۱۹ Jobs, Analytics, Artifacts, Inspector, Settings (نسخهٔ v2 مطابق specها)**
  - **۲۰–۲۳ WebSocket→Inbox, i18n/RTL, Performance, Migration & Cutover**
- **وضعیت بیلد و لینت فرانت‌اند:**  
  - `npm run build` روی پوشهٔ `frontend` با موفقیت اجرا شده و شامل **Compile + ESLint + TypeCheck + Static Generation** است.  
  - در خروجی نهایی هیچ خطای lint یا type باقی نمانده است؛ تنها هشدارهای غیر بحرانی (مثلاً استفاده از `<img>` در برخی پنل‌های vision/preview) یا استفاده‌نشدهٔ مقطعی برطرف شده‌اند.
- **بک‌اند:** در این دور تغییر عمده‌ای در بک‌اند انجام نشده و تمرکز روی UI/فرانت‌اند بوده است؛ بنابراین تست‌های بک‌اند در این گزارش تریاژ نشده‌اند و فرض بر سلامت حالت قبلی است.

## ۲. پوشش فازها و نگاشت به کد

### ۲.۱ فاز ۰۳ — Design System

- **Design Tokens:**  
  - تعریف توکن‌های خام و معنایی (surface/text/border/intent/focus-ring، motion، shadows، typography، density) در لایهٔ استایل.  
  - استفادهٔ کامپوننت‌ها از **توکن‌های معنایی** (نه رنگ خام) مطابق قرارداد سند فاز ۰۳.
- **Playground:**  
  - صفحهٔ `/playground/tokens` برای مشاهدهٔ tokens، contrast، stateها و تست density/theme.

### ۲.۲ فاز ۰۴ — App Shell

- **AppShell Layout:**  
  - ساختار کلی شامل `Sidebar`، `TopBar`، محتوای اصلی (`main`)، `ConnectionBar` و `StatusLine`.  
  - پردازش `PROCESS_PANEL_PAGES` برای نمایش پنل وضعیت (Dashboard / Inbox / Runs / HITL).
- **Sidebar v2.1:**  
  - ناوبری اصلی: Dashboard، **Inbox**، **Runs**، HITL، سپس Workspace/System.  
  - **حالت collapse با persist** در `localStorage` با prefix `aria-ui:sidebarCollapsed`.
- **TopBar:**  
  - Breadcrumb مبتنی بر `buildBreadcrumbs`.  
  - **Indicator اجرا‌ی فعال** (Run mini-indicator) با لینک به `/runs/[runId]`.  
  - دکمهٔ Chat با Badge (بر اساس `pendingClarification`, HITL, Inbox).  
  - سوییچر تم، زبان، Connection Status و شورتکات‌ها.
- **ConnectionBar:**  
  - نمایش Latency، Last event age، تشخیص وضعیت‌های `delayed` / `possibly stuck` / `critical` با آستانه‌های ثابت.  
  - دکمهٔ Reload برای وب‌سوکت و مدیریت state به شکلی که با قوانین purity React (عدم استفادهٔ مستقیم از `Date.now` در render) سازگار است.
- **Persisted UI State:**  
  - گسترش `ui-store` با `chatSheetOpen` و `chatContextRunId` و persist شدن آن‌ها در `localStorage` با prefix `aria-ui:*`.

### ۲.۳ فاز ۰۵ — Atoms

- **کامپوننت‌های اتمیک:**
  - `Button` با prop `loading` و حفظ عرض ثابت در حالت لودینگ.
  - `StatusBadge` برای lifecycle و **`TrustBadge`** برای سطح اعتماد (DELEGATE/ACT/OBSERVE/ASSIST) طبق قرارداد.  
  - `IconButton`, `Kbd`, `Chip` (filter/removable), `CopyButton` و غیره.

### ۲.۴ فاز ۰۶ — Molecules

- **MetricCard:**  
  - پشتیبانی از tooltip (تعریف، بازه، منبع) و امکان نمایش sparkline.
- **TimelineEvent:**  
  - سازگار با `TimelineEvent v2` (kind, severity, eventId, evidenceRef, CTA)، قابل استفاده برای فاز ۱۲.
- **مجموعهٔ مولکول‌ها:**  
  - `InlineNotice`, `KeyValueRow/List`, `FilterBar` و غیره.  
  - Playground `/playground/ui` برای تست حالت‌های مختلف + RTL/theme/density toggle.

### ۲.۵ فاز ۰۷ — Dashboard

- **ActionRequiredStrip/Panel:**  
  - نمایش شمارنده‌های Clarification / Approval / Failures متکی به `inbox-store`.  
  - نمایش چند مورد اول هر نوع با CTAهای استاندارد (Open Chat, Go HITL, Open Inspector, …) و لینک به `/inbox?tab=...`.
- **Now / Next / Blocked:**  
  - استخراج اطلاعات از `agent-store` (وضعیت گام جاری، گام بعدی، block reason).  
  - نمایش Now/Next/Blocked همراه با لینک‌های مناسب (Chat/HITL).
- **Quick Start:**  
  - سه ورودی متداول (Apply from saved jobs, Search & apply, Run eval).
- **متریک‌ها و Recent Runs / Activity:**  
  - استفاده از `MetricCard` و `SystemHealth` با Tooltips و System degradation.

### ۲.۶ فاز ۰۸ — Inbox

- **inbox-store:**  
  - اسکیمای کامل `InboxItem` مطابق spec (type، severity، status، snoozedUntil، dedupeKey، count، relatedIds، evidenceRef، eventIds، blockReason، recommendedAction).  
  - **Dedupe window ۵ دقیقه‌ای** بر اساس `dedupeKey` و افزایش `count` در صورت رخدادهای تکراری.  
  - محاسبهٔ `getOpenCount` و `getCountsByType` با در نظر گرفتن snooze و expiry.
- **Inbox UI:**
  - صفحهٔ `/inbox` با `InboxQueue` و `InboxDetailPanel`.
  - **Threading** با `InboxThread` (چند آیتم مرتبط با یک Run در یک Thread).  
  - فیلترها: Severity, Age, Run (searchable) با استفاده از `FilterBar`.  
  - **Resolve + Undo**:  
    - `resolveItem` در store و `restoreItem` برای Undo.  
    - Toast با `Undo` (sonner) برای بازگرداندن آیتم resolved.
  - **Snooze:**  
    - پیش‌تنظیم‌های 5m / 30m / 1h روی DetailPanel با به‌روزرسانی `snoozedUntil`.  
  - **Evidence-first DetailPanel:**  
    - نمایش لینک‌های evidence (snapshot URL، eventIdها)، Block reason، Recommended action و Audit note (برای hitl/approval).
- **کیفیت پیاده‌سازی نسبت به spec:**  
  - Dedupe/Threading مطابق جداول فاز ۰۸.  
  - Undo toast و Audit note موجود است (اتصال واقعی API در فازهای بعدی قابل تکمیل است).

### ۲.۷ فاز ۱۳ — ChatSheet

- **GlobalChatSheet:**  
  - Sheet سراسری در `AppShell` که با `chatSheetOpen` در `ui-store` کنترل می‌شود.  
  - استفاده از داده‌های `chat-store` (پیام‌ها) با نگاشت role→type (`clarification_response`, `system_notice`, `text` و …).
- **ContextPill:**  
  - نمایش Run context (Run #id + Status + Trust) و لینک به `/runs/[runId]`.  
  - دکمهٔ Switch context وقتی صفحهٔ جاری Run دیگری است.
- **ContextGuardrail:**  
  - هشدار زمانی که context run با run صفحهٔ فعلی متفاوت است، با CTA برای سوئیچ context.
- **ChatMessage:**  
  - پشتیبانی از typeهای `clarification_request`, `clarification_response`, `hitl_request`, `system_notice`, `agent_summary`, `text` + CTAهای استاندارد (Open Chat / Go HITL / Open Inbox/Run).
- **ChatComposer با PII Guard:**  
  - شناسایی سادهٔ PII (email/phone/credential keywords) و نمایش دیالوگ تأیید قبل از ارسال (`Send anyway`).  
  - Quick replies به صورت chips.

### ۲.۸ فاز ۰۹ — Runs List (Runs Explorer)

- **useRunsList:**  
  - تلاش برای GET `/api/runs?...` با قرارداد `RunSummary v1.1`.  
  - در صورت عدم وجود API، fallback به `agent-store` (نمایش Run جاری به عنوان یک RunSummary حداقلی).
- **RunsTable:**  
  - ستون‌ها: Run ID، Status، Goal، Action required، Blocked reason، Plugin، Started، Last event age، Trust، Actions.  
  - فیلتر status + جستجو بر اساس goal، با `FilterBar`.  
  - CTAها مطابق ماتریس فاز ۰۹ (Open Run / Open Inspector / Go HITL / Open Chat).
- **RunRow:**  
  - نمایش Run ID کوتاه، Copy (runId/trace_id_short)، StatusBadge و TrustBadge.  
  - Row actions هوشمند برای حالت‌های blocked/failed/normal.
- **QuickPeekDrawer:**  
  - نمایش خلاصهٔ goal، thumbnail آخرین screenshot (در صورت وجود)، آخرین ۵ event و CTAهای متناسب.  
  - قرارگیری `absolute` در لبهٔ راست جدول مطابق spec «Quick Peek drawer».
- **SavedViews:**  
  - ذخیرهٔ فیلترها در `localStorage`، نمایش و حذف نماها (local-first).

### ۲.۹ فاز ۱۰ — Run Detail L1

- **RunDetailPage `/runs/[runId]`:**  
  - استفاده از `useRunDetail(runId)` که تلاش می‌کند از `/api/runs/:id` دادهٔ `RunContext v1.1` را دریافت کرده و در صورت نبود API، اگر `runId === taskId` باشد، از `agent-store` یک RunContext حداقلی می‌سازد.  
  - مدیریت حالت‌های Loading، Not Found (۴۰۴) و نمایش Strip.
- **RunL1SummaryStrip:**  
  - نمایش: Run #id، Goal، Status، Trust، Started، Latency، Next step، Last event age (+ Possibly stuck اگر >30s).  
  - **لینک به Inbox item** وقتی blocked و `blocked_inbox_item_id` موجود است (`/inbox?item=...`).  
  - رعایت purity React برای محاسبهٔ زمان last event با استفاده از state `now` و `setInterval`.
- **RunActions:**  
  - عملیات Pause/Resume/Stop زمانی فعال که run با task جاری یکی باشد (از `usePauseTask/useResumeTask/useStopTask`).  
  - CTA ثابت `Open Inspector` با لینک به `/inspector?trace=runId`.
- **CorrelationIdsBlock:**  
  - نمایش trace_id، session_id، browser_session_id با دکمه‌های Copy.  
  - ردیف متنی برای Agent build / Model / Plugin version.

### ۲.۱۰ فاز ۱۱ — Run Detail L2

- **RunL2Panels (در همان صفحهٔ `/runs/[runId]`):**
  - **Plan Steps:**  
    - استفاده مجدد از `PlanSteps` (وابسته به `agent-store.planSteps` وقتی run جاری با taskId برابر است).  
    - نمایش شمارش انجام‌شده/کل steps و progress bar.
  - **Vision:**  
    - نمایش آخرین screenshot از `agent-store.screenshot` با guard برای Lint (`eslint-disable @next/next/no-img-element`).  
    - متن `Last screenshot` / `No screenshot` بر اساس وضعیت.
  - **Reasoning:**  
    - نمایش خلاصهٔ reasoning از `agent-store.reasoningTrace` در حالت Safe؛ در صورت نبود داده، پیام خالی.  
    - پایه برای Dev-mode کامل ReAct trace (فازهای بعدی).
  - **Activity:**  
    - نمایش آخرین رویدادها (`agent-store.events`) به صورت لیست کوتاه (type + message).  
    - لینک `Open full timeline` به لنگر `#timeline` روی همان صفحه برای هم‌راستایی با فاز ۱۲.

> نکته: خود Timeline کامل (RunTimeline v2 با JumpAnchors و EventDetailDrawer) در فاز ۱۲ پیاده‌سازی می‌شود؛ این فاز صرفاً L2 panels را تا سطح «exploration gateway» کامل کرده است.

## ۳. بررسی صحت فنی (Build / Lint / Purity)

- **ESLint + TypeCheck (Next 15):**
  - `npm run build` در `frontend` شامل مرحلهٔ Lint و TypeCheck است و در آخرین اجرای گزارش‌شده **بدون خطا** تمام شده است.  
  - هشدارهای purity React (استفاده از `Date.now` در render یا `setState` در effects) با استفاده از:
    - stateهای `now` + `setInterval`، یا  
    - ذخیرهٔ timestampها در state موقع event handler (مانند age filter در InboxQueue)  
    برطرف شده‌اند.
- **پرسستنس state و localStorage:**
  - برای استفاده از `localStorage` در hooks (`usePersistedState`, SavedViews, ui-store) guarding روی `typeof window==="undefined"` رعایت شده است تا SSR دچار خطا نشود.
- **Sheet و Suspense:**
  - صفحهٔ `/inbox` که از `useSearchParams` استفاده می‌کند در یک کامپوننت client (`InboxPageContent`) قرار گرفته و با `Suspense` پیچیده شده تا مطابق پیام‌های Next 15 دربارهٔ CSR bailout باشد.
- **Warnings باقی‌مانده:**
  - استفادهٔ آگاهانه از `<img>` برای نمایش screenshotهای پویا (WS) که توسط `eslint-disable-next-line @next/next/no-img-element` مستند شده است (چون `next/image` برای URLهای کاملاً پویا و بدون metadata در این مرحله ضروری نبود).

## ۴. شکاف‌ها و موارد باقی‌مانده نسبت به پلن

مطابق جدول فازها در `phase-index.md`، موارد زیر هنوز **به‌طور کامل پیاده‌سازی نشده‌اند**:

- **فاز ۱۲ — Run Detail Timeline:**  
  - نیاز به `RunTimeline` کامل با JumpAnchors، EventDetailDrawer، Grouping و View modes (Compact / Timeline / Full).  
  - در حال حاضر فقط `TimelineEvent` و Activity/anchors پایه مهیا هستند.
- **فاز ۱۴ — HITL Center v2:**  
  - `HITLDecisionCard v2` (Risk summary, Evidence-first, Decision record)، Pending list و Safer alternatives برای عملیات حساس هنوز باید مطابق spec پیاده‌سازی شوند.
- **فازهای ۱۵–۱۹ (Workspace & System Pages v2):**
  - Jobs، Analytics، Artifacts، Inspector، Settings هنوز نیازمند هم‌ترازی نهایی با اسناد فازهای ۱۵–۱۹ هستند (المان‌ها و تب‌های جدید).
- **فاز ۲۰ — WebSocket → Inbox:**  
  - منطق WS برای ساخت `InboxItem` از eventهای `clarification.requested`, `hitl.requested`, `plan.approval_required`, `task.failed` و resync بعد از reconnect هنوز کامل نشده است؛ فعلاً Inbox بر اساس store client-side و نمونه‌های موجود کار می‌کند.
- **فاز ۲۱ — i18n & RTL (next-intl, Vazirmatn, RTL rules):**
  - i18n فعلی با JSON ساده + `useI18n` است؛ مهاجرت کامل به next-intl و پوشش RTL/تقویم جلالی در فاز بعدی انجام می‌شود.
- **فاز ۲۲ — Performance:**  
  - بخش‌هایی از Performance (مثلاً lazy-load Analytics) تا حدی رعایت شده اما budget دقیق LCP/CLS و code splitting حرفه‌ای هنوز نیازمند کار تکمیلی است.
- **فاز ۲۳ — Migration & Cutover:**  
  - Feature flag `NEXT_PUBLIC_UI_V2`، rig کامل Canary rollout، metrics cutover و freeze قرارداد داده‌ها طبق فاز ۲۳ باید در انتهای مسیر اضافه شوند. در حال حاضر UI جدید در حالت dev/preview است.

## ۵. Audit کامل و اصلاحات (v1.1)

در یک بررسی جامع فرانت‌اند، موارد زیر شناسایی و اصلاح شدند:

| موضوع | وضعیت قبلی | اصلاح |
|-------|------------|-------|
| **openChat=1** | لینک `/?openChat=1` از Inbox/RunRow/QuickPeek به داشبورد می‌رفت ولی ChatSheet باز نمی‌شد | کامپوننت `OpenChatFromQuery` در AppShell (با Suspense) اضافه شد؛ هنگام ورود به `/?openChat=1` ChatSheet باز شده و URL پاک می‌شود |
| **ConnectionBar i18n** | متن‌های «جلسه»، «تأخیر»، «آخرین رویداد»، «رویدادها با تأخیر»، «احتمال گیر کردن»، «بحرانی» به‌صورت hardcode فارسی/انگلیسی | همهٔ متن‌ها به کلیدهای `connection.*` در en/fa منتقل شدند |
| **Breadcrumbs runId** | در مسیر `/runs/[runId]` شناسهٔ UUID به‌صورت زشت humanize می‌شد | تابع `looksLikeRunId` اضافه شد؛ برای segment بعد از `runs` نمایش `Run #abc123` |
| **Command Palette** | فقط Dashboard، Task View، HITL، Jobs، … | آیتم‌های **Inbox** و **Runs** به Navigation اضافه شدند |
| **topbar.open_chat** | کلید در messages نبود | به en/fa اضافه شد |

**نتیجهٔ بیلد:** `npm run build` بدون خطا و با موفقیت اجرا می‌شود.

---

## ۶. جمع‌بندی و پیشنهاد ادامهٔ کار

1. **از دید UI/UX (پس از audit v1.1):**  
   - هستهٔ Run-centric UI (Dashboard, Inbox, Runs, Run Detail L1/L2, ChatSheet) در فرانت‌اند پیاده‌سازی شده و مطابق «قوانین طلایی» (`No Dead Ends`, `2-click Inbox→Action`, `یک چت Context-aware`, `Progressive Disclosure`) رفتار می‌کند، هرچند برای تکمیل بعضی cross-linkها (مانند Timeline کامل و HITL v2) هنوز به فازهای بعدی نیاز است.
2. **از دید فنی:**  
   - ساختار state (stores)، layout، و اتصالات اصلی WebSocket/HTTP به‌گونه‌ای پیاده‌سازی شده که اضافه‌کردن فازهای ۱۲، ۱۴، ۲۰–۲۳ به‌صورت افزایشی و بدون refactor بزرگ ممکن باشد.
3. **گام‌های پیشنهادی بعدی:**  
   - تکمیل **فاز ۱۲ (Timeline)** با استفاده از `TimelineEvent v2` موجود و اتصال آن به RunL2 panels.  
   - پیاده‌سازی **HITL Center v2** با تکیه روی `hitl` در `agent-store` و Inbox.  
   - پیش‌برد تدریجی Workspace/System و سپس فازهای Integration (۲۰–۲۳) و در انتها فعال‌سازی feature flag و migration طبق فاز ۲۳.

این گزارش در مسیر `Docs/Persian/phases/UI Design/reports/ui-redesign-implementation-report.md` قرار دارد و می‌تواند در هر مرحله با نسخهٔ جدید (v1.2, v1.3, …) به‌روزرسانی شود تا وضعیت پیاده‌سازی Mission Control به‌صورت مکتوب و قابل ردیابی باقی بماند.

