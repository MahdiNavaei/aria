---
title: "Phase 24: UI Design Spec & Architecture RFC — مشخصات طراحی UI و معماری"
version: v1.0
date: "2026-02-05"
status: final
priority: critical
depends_on: ["phase-08", "phase-17", "phase-23"]
enables: ["phase-25"]
---

# فاز ۲۴: UI Design Spec & Architecture RFC 🎨

> **یادداشت معماری:** UI عملیاتی فعلی پروژه در `frontend/` (Next.js) است. مسیرهای `src/aria/ui/react/components/*` در این سند به‌عنوان reference تاریخی/طراحی نگهداری شده‌اند.

<div align="center">

**📄 Designer Handoff / Architecture UI RFC**

**Type:** Designer Handoff / Architecture UI RFC  
**Audience:** Designer · Frontend · Architect  
**UI Philosophy:** Control Panel, not Consumer App  
**Status:** Final Draft v1.0

</div>

---

## 🎯 هدف فاز

این فاز **مستندسازی کامل معماری UI** و **Design Specification** برای ARIA است که:

- 📐 **Information Architecture** کامل را تعریف می‌کند
- 🎨 **Design Tokens** آماده Figma را ارائه می‌دهد
- 🧩 **Component Catalog** کامل را مستند می‌کند
- 📱 **Screen-by-Screen Layout Spec** را مشخص می‌کند
- 🔒 **UI Contract v1.0** رسمی را تعریف می‌کند
- 🗺️ **Phase Responsibility Map** را برای تمام فازها (0–30) مشخص می‌کند
- ✅ **Alignment Checklist** برای تطبیق UI با معماری را ارائه می‌دهد

> ⚠️ **اولویت بحرانی:** این فاز باید **قبل از phase-25 (UI Integration)** تکمیل شود. بدون این Design Spec، phase-25 نمی‌تواند به درستی پیاده‌سازی شود.

---

## 0️⃣ Design Philosophy (خیلی مهم)

### اصول طراحی UI

**ARIA UI:**

- ✅ **ابزار کنترل و مشاهده است** — نه تصمیم‌گیر
- ✅ **نه مالک state** — فقط mirror می‌کند
- ✅ **نه bypass کننده‌ی سیستم** — همیشه از contract عبور می‌کند
- ✅ **UI = Mirror + Intent Sender** — فقط مشاهده و درخواست

**هیچ interaction بدون backend contract وجود ندارد.**

```
┌─────────────────────────────────────────────────────────────┐
│                    UI Design Philosophy                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  UI = Control Panel (not Consumer App)                      │
│                                                              │
│  ✅ UI می‌تواند:                                              │
│     • مشاهده state سیستم                                    │
│     • ارسال intent (start/pause/stop)                       │
│     • پاسخ به HITL                                           │
│                                                              │
│  ❌ UI نمی‌تواند:                                             │
│     • تصمیم بگیرد                                           │
│     • اجرا کند                                              │
│     • state را mutate کند                                   │
│     • safety را bypass کند                                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 1️⃣ Page Map (Information Architecture)

### ساختار کامل صفحات UI

```
ARIA UI
├── Dashboard
│   ├── System Status
│   ├── Active Task Summary
│   ├── Alerts & HITL
│   └── Quick Actions
│
├── Task View
│   ├── Task Timeline
│   ├── Plan Steps
│   ├── Live Activity Log
│   ├── Screenshot / Vision Panel
│   └── Task Controls
│
├── HITL Center
│   ├── Pending Decisions
│   ├── Context View
│   └── Action Choices
│
├── Outcomes & Analytics
│   ├── Funnel Overview
│   ├── Application Timeline
│   ├── Success Metrics
│   └── Calibration Insights
│
├── Artifacts & Learning
│   ├── Skills
│   ├── Policies
│   ├── Confidence Levels
│   └── Rollback / Promote
│
├── Inspector (Why NOT?)
│   ├── Non-Actions
│   ├── Reasons
│   └── Constraints
│
└── Settings
    ├── Trust Levels
    ├── Feature Flags
    ├── Profiles
    └── System Info
```

---

## 2️⃣ Global Layout System

### Canvas & Regions

```
Max width: 1440px
Responsive down to 1024px
Desktop-first (ARIA is a power tool)

┌─────────────────────────────────────────────┐
│ Top Bar (Status + Alerts + User)             │
├───────────────┬─────────────────────────────┤
│ Sidebar       │ Main Content                 │
│ Navigation    │ (Scrollable)                 │
│ (Fixed)       │                             │
└───────────────┴─────────────────────────────┘
```

**Sidebar:**
- Fixed width: 280px
- Navigation items: Dashboard, Tasks, HITL, Outcomes, Artifacts, Inspector, Settings
- Collapsible at <1200px

**Main Content:**
- Fill remaining space
- Scrollable
- Responsive grid system

---

## 3️⃣ Design Tokens (Figma Variables – Ready)

### Colors

```yaml
# Figma Variables Collection: ARIA/Colors
bg:
  primary: "#0F172A"
  panel: "#111827"
border:
  subtle: "#1F2937"

text:
  primary: "#E5E7EB"
  secondary: "#9CA3AF"

accent:
  blue: "#3B82F6"
success:
  green: "#10B981"
warning:
  amber: "#F59E0B"
danger:
  red: "#EF4444"
```

### Spacing

```yaml
# Figma Variables Collection: ARIA/Spacing
xs: 4
sm: 8
md: 16
lg: 24
xl: 32
```

### Radius

```yaml
# Figma Variables Collection: ARIA/Radius
sm: 6
md: 10
lg: 14
```

### Typography

```yaml
# Figma Text Styles
heading:
  font: Inter
  size: 16-18
  weight: Semibold

body:
  font: Inter
  size: 14
  weight: Regular

mono:
  font: JetBrains Mono
  size: 12
  weight: Regular
```

---

## 4️⃣ Component Catalog (Atomic → Complex)

### 4.1 StatusBadge

**Props:** `status`, `severity`  
**States:** `normal` / `warning` / `error`  
**Usage:** task, system, model

```typescript
<StatusBadge status="running" severity="normal" />
```

### 4.2 TaskControlPanel (Critical)

**Actions (via contract):**
- `start`
- `pause`
- `resume`
- `stop` (confirm required)

**States:**
- `idle`
- `running`
- `paused`
- `blocked` (HITL)

**Forbidden:**
- ❌ direct execution
- ❌ state mutation

```typescript
<TaskControlPanel
  state="running"
  onStart={() => sendIntent("start_task")}
  onPause={() => sendIntent("pause_task")}
  onStop={() => sendIntent("stop_task", { confirm: true })}
/>
```

### 4.3 TimelineEvent

**Properties:**
- Timestamp
- Event type
- Source (Brain / Hand / User)
- Color-coded, **never editable**

```typescript
<TimelineEvent
  timestamp="12:30:45"
  type="brain.plan_created"
  source="brain"
  message="Plan created with 7 steps"
/>
```

### 4.4 HITLDecisionCard

**Shows:**
- Context
- Risk level
- Options (done / retry / skip / abort)

**Rules:**
- ✅ Timeout visible
- ✅ Default action highlighted
- ❌ Cannot dismiss silently

```typescript
<HITLDecisionCard
  context="CAPTCHA detected on login page"
  riskLevel="high"
  timeout={300}
  defaultAction="done"
  onRespond={(action) => sendIntent("hitl_respond", { action })}
/>
```

### 4.5 ArtifactCard

**Displays:**
- Artifact type
- Confidence
- Model source
- Tier (stable / experimental)

**Actions:**
- `promote` (gated)
- `rollback` (gated)

**Always gated** — requires backend confirmation

```typescript
<ArtifactCard
  type="skill"
  name="form_filling"
  confidence={0.85}
  model="gpt-4"
  tier="stable"
  onPromote={() => sendIntent("promote_artifact", { id: "..." })}
  onRollback={() => sendIntent("rollback_artifact", { id: "..." })}
/>
```

---

## 5️⃣ Screen-by-Screen Layout Spec

### 5.1 Dashboard

**Sections:**
- System Health
- Active Task
- Pending HITL
- Alerts

**Empty state:**
> "No active tasks. Start a new goal."

### 5.2 Task View (Core Screen)

**Layout:**

```
┌──────────────┬─────────────────────────┐
│ Plan Steps   │ Screenshot / Vision     │
│ (Left)       │ (Right)                 │
├──────────────┴─────────────────────────┤
│ Activity Log (Live, scroll)             │
├─────────────────────────────────────────┤
│ Task Controls                            │
└─────────────────────────────────────────┘
```

**Rules:**
- Plan steps: read-only
- Activity log: live, scrollable
- Controls: always visible
- UI cannot step jump

### 5.3 HITL Center

**Layout:**
- List of pending decisions
- Severity sort
- **One decision at a time** (focus mode)

**Rules:**
- User cannot change context
- Focus mode enforced
- Timeout visible

### 5.4 Outcomes & Analytics

**Charts:**
- Apply → Interview → Offer funnel
- Time to response
- Success by skill

**Rules:**
- No raw numbers without explanation
- Empty state: "No outcomes recorded yet."

### 5.5 Artifacts & Learning

**Tabs:**
- Skills
- Policies
- Rules

**Each artifact:**
- Confidence decay visible
- Last validation timestamp
- Promote/Rollback gated

### 5.6 Inspector (Why NOT?)

**Shows:**
- Action that did not happen
- Blocker
- Constraint
- Alternative suggestion

**Design:**
- Neutral tone (not error-red)
- Builds trust

### 5.7 Settings

**Sections:**
- Trust Levels (read-only display)
- Feature Flags (toggle UI)
- System Info

**Rules:**
- Dangerous config behind confirmation

---

## 6️⃣ Interaction Contract (UI Safety)

### UI May:

- ✅ send intent
- ✅ respond to HITL
- ✅ request pause/stop

### UI May NOT:

- ❌ execute tools
- ❌ alter memory
- ❌ change trust level
- ❌ override safety

**(۱۰۰٪ مطابق Phase 22)**

---

## 7️⃣ Trust & HITL UX Rules

- **High-risk actions** → red framing
- **Trust level** visible but not editable inline
- **HITL blocks** main flow (modal, not toast)

---

## 8️⃣ Error & Degraded States

| Scenario | UI Behavior |
|----------|------------|
| Model down | Show fallback notice |
| Network loss | Offline badge + queue |
| Partial failure | Preserve progress |
| Crash recovery | Resume banner |

**Never hide failure.**

---

## 9️⃣ Responsive Rules

- Sidebar collapses at <1200px
- Panels stack, never overlap
- HITL always full-width modal

---

## 🎨 Figma Frame-by-Frame Instructions

### 0️⃣ تنظیمات اولیه Figma

**File Setup:**
- File name: `ARIA_UI_System.fig`
- Page 1: 🧱 Foundations
- Page 2: 🧩 Components
- Page 3: 📐 Layouts
- Page 4: 🖥 Screens
- Page 5: 🔄 States & Edge Cases

### 1️⃣ Foundations Page (Variables & Styles)

#### 1.1 Figma Variables (⚙️ Variables Panel)

**Colors:**
- Create Color Collection: `ARIA/Colors`
- Add all color tokens from section 3

**Spacing:**
- Create Number Variables Collection: `ARIA/Spacing`
- Add: xs=4, sm=8, md=16, lg=24, xl=32

**Radius:**
- Create Number Variables Collection: `ARIA/Radius`
- Add: sm=6, md=10, lg=14

#### 1.2 Text Styles

Create Text Styles:
- **Heading / H1**: Inter, 18px, Semibold
- **Heading / H2**: Inter, 16px, Semibold
- **Body / Default**: Inter, 14px, Regular
- **Meta / Mono**: JetBrains Mono, 12px, Regular

### 2️⃣ Components Page (Atomic → Complex)

#### 2.1 StatusBadge

- Frame: `Component/StatusBadge`
- Auto Layout: Horizontal
- Padding: xs sm
- Radius: sm
- Text: Meta / Mono
- **Variants:** success, warning, danger, neutral
- **👉 Create as Component Set**

#### 2.2 Button (System Button)

- Frame: `Component/Button`
- Auto Layout: Horizontal
- Padding: sm md
- Gap: sm
- **Variants:** Primary (blue), Secondary (border), Danger (red)
- **States:** default, hover, disabled

#### 2.3 TaskControlPanel (Critical)

- Frame: `Component/TaskControlPanel`
- Structure: Auto Layout (Horizontal)
  - Button: Start / Pause / Resume
  - Button: Stop (Danger)
- **Variants:** idle, running, paused, blocked (HITL)
- **Rules:** Stop always requires confirm (note in description)

#### 2.4 HITLDecisionCard

- Frame: `Component/HITLDecisionCard`
- Auto Layout: Vertical
- Padding: md
- Gap: md
- **Children:**
  - Header (Decision title + risk badge)
  - Context text (Body)
  - Action buttons row
  - Countdown timer (Mono)
- **Variants:** low risk, high risk (red border)

#### 2.5 ArtifactCard

- Frame: `Component/ArtifactCard`
- Auto Layout: Vertical
- **Children:**
  - Title
  - Metadata (model, version)
  - Confidence bar
  - Actions (Promote / Rollback)

### 3️⃣ Layouts Page (Global Structure)

#### 3.1 App Shell Layout

- Frame: `Layout/AppShell`
- Size: 1440 × 900
- Auto Layout: Horizontal
- **Sidebar:** Fixed width: 280px
- **Main Content:** Fill
- **Top Bar:** Height: 56px

### 4️⃣ Screens Page (Frame-by-Frame)

#### 4.1 Dashboard Screen

- Frame: `Screen/Dashboard`
- Based on: `Layout/AppShell`
- **Main Content (Vertical):**
  - System Health Panel
  - Active Task Summary
  - Pending HITL
  - Alerts
- **Empty State:** "No active tasks. Start a new goal."

#### 4.2 Task View (Core Screen)

- Frame: `Screen/TaskView`
- **Main Content Layout:**
  - Vertical
    - Horizontal
      - PlanSteps (40%)
      - VisionPanel (60%)
    - ActivityLog (Fill)
    - TaskControlPanel

#### 4.3 HITL Center

- Frame: `Screen/HITLCenter`
- **Layout:**
  - Left: Decision list
  - Right: Focused Decision Detail
- **Rule:** Only one active decision actionable at a time

#### 4.4 Outcomes & Analytics

- Frame: `Screen/Outcomes`
- **Sections:**
  - Funnel Chart (Apply → Interview → Offer)
  - Timeline
  - Calibration Insights
- **Empty State:** "No outcomes recorded yet."

#### 4.5 Artifacts & Learning

- Frame: `Screen/Artifacts`
- **Tabs:** Skills, Policies, Rules
- Grid of ArtifactCard
- **Confidence Visualization:** 🆕 هر artifact confidence level را با gradient color نشان می‌دهد
  - High confidence: Green gradient
  - Medium confidence: Amber gradient
  - Low confidence: Gray gradient
  - Quarantined: Red border + disabled state

#### 4.6 Inspector (Why NOT?)

- Frame: `Screen/Inspector`
- **Each item:**
  - Action name
  - Status: not executed
  - Reason
  - Constraint
  - Suggested alternative
- **Design:** Neutral tone (not error-red)

#### 4.7 Settings

- Frame: `Screen/Settings`
- **Sections:**
  - Trust Levels (read-only display)
  - Feature Flags (toggle UI)
  - System Info
  - 🆕 **Data Transparency** (link to Transparency Page)

#### 4.8 Data Transparency Page 🆕

- Frame: `Screen/DataTransparency`
- **Sections:**
  - What ARIA Uses (uploaded data, temporary artifacts)
  - How Long Data Is Kept (clear lifetimes per category)
  - Your Controls (Delete, Reset, Export, Revoke)
  - What Cannot Be Deleted (Audit integrity - redacted only)
- **Language:** Simple, non-technical, non-legal
- **Actions:**
  - Delete my data
  - Reset skills
  - Revoke access
  - Export summary

### 5️⃣ States & Edge Cases Page

Create duplicates of key screens for:
- Offline mode
- Model unavailable
- Partial failure
- Resume after crash
- HITL timeout

**Use banners, not modals (except HITL).**

### 6️⃣ Naming & Handoff Rules (مهم برای Dev)

- Every Frame: `Screen/Name`
- Every Component: `Component/Name`
- Every Variant labeled clearly
- **No absolute positioning inside components**
- **Everything Auto Layout**

---

## ✅ ARIA UI Alignment Checklist

### 🧱 A. Foundations & Global Rules

#### A1. Ownership & Authority

- ✅ UI هیچ state سیستمی را locally mutate نمی‌کند
- ✅ UI فقط intent ارسال می‌کند (start / pause / stop / respond)
- ✅ هیچ action بدون backend confirmation اجرا نمی‌شود
- ✅ Trust level فقط نمایش داده می‌شود، نه set

❌ **اگر UI مستقیم چیزی تغییر می‌دهد → Fail**

#### A2. Contract Enforcement (Phase 22)

- ✅ تمام UI actions از UIContractValidator عبور می‌کنند
- ✅ Forbidden interactions در UI وجود ندارند
- ✅ Rate limit برای chat / start task رعایت شده
- ✅ HITL timeout در UI enforce می‌شود

❌ **اگر حتی یک action bypass کند → Fail**

#### A3. Global Layout Consistency

- ✅ Sidebar ثابت است و state نمی‌گیرد
- ✅ Main Content تنها ناحیه scrollable است
- ✅ HITL همیشه modal / focus-blocking است
- ✅ Alerts هیچ‌وقت critical flow را silently hide نمی‌کنند

### 🧩 B. Component-Level Alignment

#### B1. TaskControlPanel

- ✅ فقط ۴ action دارد: start / pause / resume / stop
- ✅ stop همیشه confirmation می‌خواهد
- ✅ stateهای idle / running / paused / blocked واضح‌اند
- ✅ blocked فقط در HITL فعال است

❌ **اگر دکمه‌ی extra یا free-text input دارد → Fail**

#### B2. Activity Log

- ✅ فقط read-only است
- ✅ timestamp + source (Brain/Hand/User) دارد
- ✅ قابل scroll است، ولی قابل edit نیست
- ✅ eventها حذف نمی‌شوند

#### B3. Vision / Screenshot Panel

- ✅ فقط برای مشاهده است
- ✅ هیچ interaction اجرایی ندارد
- ✅ fallback state (no vision available) دارد

#### B4. HITLDecisionCard

- ✅ Context کامل نمایش داده می‌شود
- ✅ Risk level واضح است
- ✅ Actionها محدود به done / retry / skip / abort هستند
- ✅ countdown / timeout دیده می‌شود
- ✅ dismiss بدون action ممکن نیست

❌ **اگر HITL قابل ignore باشد → Fail**

#### B5. ArtifactCard

- ✅ Confidence عددی یا بصری دارد
- ✅ Source model نمایش داده می‌شود
- ✅ Promote / Rollback gated هستند
- ✅ Artifact قابل delete مستقیم نیست

### 🖥 C. Screen-by-Screen Validation

#### C1. Dashboard

- ✅ System health در یک نگاه دیده می‌شود
- ✅ Active task خلاصه دارد (نه جزئیات)
- ✅ Pending HITL همیشه visible است
- ✅ Empty state شفاف دارد

#### C2. Task View (Core)

- ✅ Plan steps read-only هستند
- ✅ Activity log live است
- ✅ Controls همیشه visible هستند
- ✅ UI نمی‌تواند step jump کند

#### C3. HITL Center

- ✅ فقط یک تصمیم active است
- ✅ focus mode دارد
- ✅ user نمی‌تواند context را تغییر دهد

#### C4. Outcomes & Analytics

- ✅ Funnel apply → interview → offer دارد
- ✅ Timeline اپلای‌ها قابل مرور است
- ✅ Metrics توضیح دارند (نه عدد خام)
- ✅ Empty / no-data state دارد

#### C5. Artifacts & Learning

- ✅ Skills / Policies تفکیک شده‌اند
- ✅ Confidence decay نمایش داده می‌شود
- ✅ Last validation timestamp دیده می‌شود
- ✅ Human override واضح است

#### C6. Inspector (Why NOT?)

- ✅ Non-actionها قابل مشاهده‌اند
- ✅ Reason + constraint نمایش داده می‌شود
- ✅ Tone خنثی است (نه error-red)
- ✅ Alternative suggestion دارد

#### C7. Settings

- ✅ Trust levels فقط read-only هستند
- ✅ Feature flags قابل toggle هستند
- ✅ System info شفاف است
- ✅ Dangerous config پشت confirmation است

### ⚠️ D. Error, Degraded & Recovery States

#### D1. Network / Offline

- ✅ Offline badge دیده می‌شود
- ✅ Task از بین نمی‌رود
- ✅ Queue شدن واضح است

#### D2. Model / Dependency Failure

- ✅ Banner اطلاع‌رسانی دارد
- ✅ Fallback visible است
- ✅ UI crash نمی‌کند

#### D3. Partial Success

- ✅ UI نشان می‌دهد چه چیزی انجام شد
- ✅ چه چیزی fail شد
- ✅ Resume ممکن است

#### D4. Recovery

- ✅ Resume after crash banner دارد
- ✅ User می‌فهمد چه اتفاقی افتاده
- ✅ Silent recovery نداریم

### 🧠 E. Trust & Human Factors (خیلی مهم)

- ✅ UI هیچ‌وقت بیش از سیستم وعده نمی‌دهد
- ✅ Failures پنهان نمی‌شوند
- ✅ Success بزرگ‌نمایی نمی‌شود
- ✅ User همیشه آخرین authority است

### 🏁 Final Pass / Verdict

اگر این‌ها true هستند:

- ✅ هیچ FAIL بحرانی در A یا B
- ✅ C حداقل ۹۰٪ پاس
- ✅ D بدون silent failure
- ✅ E کامل

👉 **UI تو معماری‌محوره، امنه و آماده‌ی رشد**

---

## 🧭 ARIA UI ↔ Phase Responsibility Map (0–30)

### هدف: Zero Ambiguity

**اصل:** UI = Observer + Intent Sender  
**مخاطب:** Architect · Frontend · Backend · QA

### 🧱 فازهای ۰–۲: Foundation / Events / Memory

#### Phase 0 – Foundation

**UI Role:** ❌ هیچ

- UI وجود ندارد
- هیچ config یا state از UI نمی‌آید
- UI هیچ چیزی نمی‌بیند

✅ **درست است که UI هیچ کاری نمی‌کند**

#### Phase 1 – Events & Data Infrastructure

**UI Role:** ❌ مستقیم ندارد

- UI فقط می‌داند که:
  - همه چیز event-driven است
  - هیچ API synchronous-critical وجود ندارد

🚫 **UI حق ندارد:**
- event inject کند
- event replay کند

#### Phase 2 – Memory (Mem0)

**UI می‌بیند:**
- Memory summary (read-only)
- Memory usage metrics (اختیاری)

**UI نمی‌بیند:**
- raw memory content
- embeddings
- internal decay scores

**UI می‌فرستد:**
- ❌ هیچ

📌 **Memory کاملاً opaque است**

### 🧠 فاز ۳: Brain (LangGraph)

#### Phase 3 – Brain

**UI می‌بیند:**
- task status (idle / running / paused / blocked)
- current step name
- plan outline (read-only)

**UI می‌فرستد (intent فقط):**
- `start_task(goal)`
- `pause_task`
- `resume_task`
- `stop_task`

**UI حق ندارد:**
- step jump
- plan edit
- graph mutation

📌 **UI فقط intent → Brain می‌فرستد**

### 👁️✋ فازهای ۴–۵: Eye / Hand

#### Phase 4 – Eye (Vision)

**UI می‌بیند:**
- latest screenshot
- perception status (ok / fallback)

**UI نمی‌فرستد:**
- ❌ هیچ perception command

**UI حق ندارد:**
- trigger perception
- select bounding boxes
- annotate vision

#### Phase 5 – Hand (Execution)

**UI می‌بیند:**
- execution log (read-only)
- last action summary

**UI نمی‌فرستد:**
- ❌ tool execution
- ❌ direct retry

**UI حق ندارد:**
- execute adapter
- change parameters

### 🔌 فاز ۶: Job Apply Plugin

#### Phase 6 – Job Apply

**UI می‌بیند:**
- job URL
- execution status
- success / failure summary

**UI می‌فرستد:**
- apply intent (via Brain)

**UI حق ندارد:**
- fill form directly
- submit outside Hand

### 🧪 فاز ۷: Learning Loop

#### Phase 7 – Learning

**UI می‌بیند:**
- learning happened (yes/no)
- skill confidence (aggregated)

**UI نمی‌بیند:**
- prompts
- gradients
- raw traces

**UI می‌فرستد:**
- ❌ learning command

📌 **Learning همیشه backend-governed است**

### 🖥️ فازهای ۸–۱۰: UI / Testing / Safety

#### Phase 8 – UI (Base)

**UI Role:** نمایش + کنترل پایه

#### Phase 9 – Testing

**UI Role:** ❌ هیچ

#### Phase 10 – Safety

**UI می‌بیند:**
- safety decision (allowed / blocked)
- safety reason (human-readable)

**UI حق ندارد:**
- bypass
- override
- silence warning

### 🧩 فازهای ۱۱–۱۴: Infra Completion

#### Phase 11 – Vendor Integrations

**UI می‌بیند:**
- vendor status (connected / error)

#### Phase 12 – Core Completion + Self-Healing

**UI می‌بیند:**
- recovery banner
- retry happened
- partial success

**UI نمی‌فرستد:**
- repair commands

#### Phase 13 – Observability

**UI می‌بیند:**
- latency
- error counts
- high-level metrics

**UI نمی‌بیند:**
- raw logs
- stack traces

#### Phase 14 – Artifacts

**UI می‌بیند:**
- artifacts list
- confidence
- tier

**UI می‌فرستد (gated):**
- promote
- rollback

📌 **Human override only**

### 🔥 فازهای ۱۵–۲۰: Critical Path

#### Phase 15 – Trust Envelope

**UI می‌بیند:**
- trust level (read-only)
- confidence indicators

**UI حق ندارد:**
- set trust
- force autonomy

#### Phase 16 – ETAC

**UI Role:** ❌ هیچ مستقیم

📌 **Tool choice invisible to UI**

#### Phase 17 – Why NOT Inspector

**UI می‌بیند:**
- non-action
- reason
- constraint
- alternative

**UI نمی‌فرستد:**
- ❌ override

#### Phase 18 – Deterministic Replay

**UI می‌بیند:**
- replay summary
- what-if comparison

**UI می‌فرستد:**
- replay request (read-only mode)

#### Phase 19 – Failure Taxonomy

**UI می‌بیند:**
- categorized failures
- frequency

#### Phase 20 – Teacher Feedback

**UI می‌بیند:**
- feedback happened
- impact summary

**UI نمی‌بیند:**
- teacher prompts

### 🧭 فازهای ۲۴–۳۵: Integration & Completion

#### Phase 24 – UI Design Spec (این فاز)

**UI Role:** 📐 Design Specification & Architecture RFC + 🆕 Confidence Visualization

#### Phase 25 – UI Integration

**UI Role:** 🔒 UI Contract enforced here + 🆕 Data Transparency UI

#### Phase 26 – Outcome Tracking

**UI می‌بیند:**
- application status
- funnel
- timelines

**UI می‌فرستد:**
- manual correction (limited)

#### Phase 27 – User Context

**UI می‌بیند:**
- active profile
- context summary

#### Phase 28 – Matching

**UI می‌بیند:**
- match score
- label
- explanation

#### Phase 29 – MCP / Plugins

**UI می‌بیند:**
- plugin enabled / disabled

**UI می‌فرستد:**
- enable / disable (admin only)

#### Phase 30 – CLI / Feature Flags

**UI می‌بیند:**
- feature flags
- experiment status

**UI می‌فرستد:**
- toggle feature (safe only)

#### Phase 31 – Brain–Windows Relation

**UI می‌بیند:**
- window focus
- execution context

#### Phase 32 – Observability Completion

**UI می‌بیند:**
- system health summary

#### Phase 33 – CI Governance

**UI Role:** ❌ هیچ (CI-only)

#### Phase 34 – Completion Tests

**UI Role:** ❌ هیچ

#### Phase 35 – E2E Final

**UI Role:** Validation only

---

## 🏁 نهایی‌ترین قانون (اگر فقط اینو یادت بمونه)

```
UI هیچ‌وقت تصمیم نمی‌گیرد،
UI هیچ‌وقت اجرا نمی‌کند،
UI فقط می‌بیند و درخواست می‌کند.
```

---

## 📄 ARIA UI Contract v1.0

### Title: ARIA User Interface Contract
**Version:** 1.0  
**Status:** Final  
**Applies to:** All UI implementations (Web / Desktop / CLI UI)  
**Last Updated:** 2026-02-05

### 1. Purpose

This document defines the authoritative contract between the ARIA User Interface (UI) and the ARIA Core System.

Its goal is to guarantee that:

- UI behavior is predictable
- System integrity is never compromised
- No UI implementation can bypass safety, trust, or execution governance

**This contract is binding for all UI implementations.**

### 2. Core Principles

#### 2.1 UI Is Not a Decision Maker

The UI never:

- chooses tools
- executes actions
- mutates system state
- adjusts trust or learning behavior

#### 2.2 UI Is an Intent Sender

The UI may only:

- express user intent
- respond to explicit system requests (HITL)
- display system state

#### 2.3 UI Is a Read-Only Observer by Default

All system state exposed to the UI is:

- observational
- derived
- non-authoritative

### 3. Ownership Model

#### 3.1 UI Owns

- Display preferences (theme, layout)
- Local UI state (collapsed panels, scroll)
- Input buffers before submission
- Navigation state

#### 3.2 UI Does NOT Own

- Task state
- Plan state
- Execution state
- Memory
- Trust level
- Learning decisions
- Tool routing
- Artifacts content

**Rule:**  
UI reflects state.  
UI never dictates state.

### 4. Allowed UI Actions (Intent Layer)

The UI is permitted to emit only the following intents:

| Intent | Description | Preconditions |
|--------|-------------|---------------|
| `start_task(goal)` | Request new task | valid goal |
| `pause_task` | Pause active task | task == running |
| `resume_task` | Resume paused task | task == paused |
| `stop_task` | Stop task | confirmation required |
| `hitl_respond(action)` | Respond to HITL | HITL active |
| `send_chat(message)` | Non-command chat | rate-limited |
| `toggle_feature(flag)` | Feature toggle | flag allowed |

**All intents:**

- must pass validation
- may be denied
- are asynchronous

### 5. Forbidden UI Actions (Hard Constraints)

The UI must never:

- ❌ Execute tools directly
- ❌ Call Hand / Adapter APIs
- ❌ Mutate memory
- ❌ Inject events
- ❌ Replay events
- ❌ Override safety decisions
- ❌ Force trust levels
- ❌ Trigger learning
- ❌ Modify artifacts without explicit gating
- ❌ Silence HITL timeouts

**Violation of any item above is a contract breach.**

### 6. Phase-by-Phase UI Responsibility Matrix

(مشابه بخش Phase Responsibility Map بالا)

### 7. HITL Rules (Human-in-the-Loop)

- HITL blocks the main execution flow
- HITL always has a timeout
- HITL cannot be dismissed silently
- Default action must be visible
- UI may not invent HITL options

### 8. Error & Degraded State Policy

The UI must:

- display failures explicitly
- preserve progress
- show recovery actions taken

The UI must not:

- hide errors
- auto-retry silently
- fake success

### 9. Validation & Enforcement

All UI implementations must:

- validate actions against the UI Contract
- reject invalid interactions
- log violations for audit

**Non-compliant UI behavior is considered a system bug, not a UX issue.**

### 10. Backward Compatibility

- UI Contract versions are immutable
- Breaking changes require a new major version
- UI must declare supported contract version

### 11. Final Authority Statement

**The ARIA Core System is the single source of truth.**

The UI exists to:
- observe
- request
- explain

**never to decide, execute, or override.**

### 12. Acceptance

This contract is considered accepted when:

- UI passes contract validation
- No forbidden interaction exists
- HITL, Trust, Safety, and Recovery rules are enforced

---

## 🔧 پیاده‌سازی (Implementation)

### گام ۱: Design Tokens (CSS Variables)

#### پرامپت Codex برای Design Tokens

```
Create Design Tokens CSS file in src/aria/ui/styles/design-tokens.css:

Goal:
Implement all design tokens as CSS custom properties (variables) for use across UI components.

Requirements:
1. Color Tokens:
   - All colors from section 3 (bg.primary, bg.panel, text.primary, etc.)
   - Semantic colors (success, warning, danger, info)
   - Dark mode variants

2. Spacing Tokens:
   - xs, sm, md, lg, xl (4, 8, 16, 24, 32px)

3. Radius Tokens:
   - sm, md, lg (6, 10, 14px)

4. Typography Tokens:
   - Font families (Inter, JetBrains Mono)
   - Font sizes (xs, sm, base, lg, xl, 2xl, 3xl)
   - Font weights (normal, medium, semibold, bold)
   - Line heights

5. Shadow Tokens:
   - sm, md, lg, xl

6. Z-Index Tokens:
   - dropdown, sticky, modal, toast

Context:
- CSS custom properties (:root)
- Dark mode support ([data-theme="dark"])
- RTL support ([dir="rtl"])
- Used by all UI components

Code style:
- CSS custom properties
- Organized by category
- Comments for each token
- Dark mode overrides
```

```css
/* src/aria/ui/styles/design-tokens.css */
/**
 * ARIA Design Tokens
 * 
 * CSS Custom Properties for all design tokens.
 * These are the source of truth for UI styling.
 */

:root {
  /* Colors - Backgrounds */
  --color-bg-primary: #0F172A;
  --color-bg-panel: #111827;
  --color-bg-subtle: #1F2937;
  
  /* Colors - Text */
  --color-text-primary: #E5E7EB;
  --color-text-secondary: #9CA3AF;
  
  /* Colors - Accent */
  --color-accent-blue: #3B82F6;
  --color-success-green: #10B981;
  --color-warning-amber: #F59E0B;
  --color-danger-red: #EF4444;
  
  /* Spacing */
  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
  
  /* Radius */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  
  /* Typography */
  --font-family-heading: "Inter", system-ui, sans-serif;
  --font-family-body: "Inter", system-ui, sans-serif;
  --font-family-mono: "JetBrains Mono", "Fira Code", monospace;
  
  --font-size-xs: 12px;
  --font-size-sm: 14px;
  --font-size-base: 16px;
  --font-size-lg: 18px;
  --font-size-xl: 20px;
  --font-size-2xl: 24px;
  --font-size-3xl: 30px;
  
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;
  
  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
  --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
  
  /* Z-Index */
  --z-dropdown: 100;
  --z-sticky: 200;
  --z-modal: 300;
  --z-toast: 400;
}

/* Dark mode overrides */
[data-theme="dark"] {
  --color-bg-primary: #0A0A0A;
  --color-bg-panel: #141414;
  /* ... other dark mode tokens */
}
```

---

### گام ۲: Base Components (React)

#### پرامپت Codex برای StatusBadge Component

```
Create StatusBadge component in src/aria/ui/react/components/StatusBadge.tsx:

Goal:
Implement StatusBadge component according to design spec.

Requirements:
1. Props:
   - status: "idle" | "running" | "paused" | "completed" | "failed"
   - severity: "normal" | "warning" | "error" | "success"
   - size?: "sm" | "md" | "lg"

2. Variants:
   - success (green)
   - warning (amber)
   - danger (red)
   - neutral (border only)

3. States:
   - Normal display
   - With icon (optional)
   - With pulse animation (for "running")

4. Styling:
   - Use design tokens (CSS variables)
   - RTL support
   - Accessible (ARIA labels)

Context:
- React/TypeScript
- Uses design tokens from design-tokens.css
- Part of component library

Code style:
- Functional component
- TypeScript interfaces
- CSS modules or styled-components
- Accessibility attributes
```

```tsx
// src/aria/ui/react/components/StatusBadge.tsx
import React from 'react';
import './StatusBadge.css';

interface StatusBadgeProps {
  status: 'idle' | 'running' | 'paused' | 'completed' | 'failed';
  severity?: 'normal' | 'warning' | 'error' | 'success';
  size?: 'sm' | 'md' | 'lg';
  showIcon?: boolean;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  severity = 'normal',
  size = 'md',
  showIcon = false,
  className = '',
}) => {
  const variantClass = `status-badge--${severity}`;
  const sizeClass = `status-badge--${size}`;
  const statusClass = `status-badge--${status}`;
  
  return (
    <span
      className={`status-badge ${variantClass} ${sizeClass} ${statusClass} ${className}`}
      role="status"
      aria-label={`Status: ${status}`}
    >
      {showIcon && <span className="status-icon">{getIcon(status)}</span>}
      <span className="status-text">{status}</span>
    </span>
  );
};

function getIcon(status: string): string {
  const icons = {
    idle: '○',
    running: '●',
    paused: '⏸',
    completed: '✓',
    failed: '✗',
  };
  return icons[status as keyof typeof icons] || '○';
}
```

```css
/* src/aria/ui/react/components/StatusBadge.css */
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--spacing-xs);
  padding: var(--spacing-xs) var(--spacing-sm);
  border-radius: var(--radius-sm);
  font-family: var(--font-family-mono);
  font-size: var(--font-size-xs);
  font-weight: var(--font-weight-medium);
}

.status-badge--success {
  background: rgba(16, 185, 129, 0.1);
  color: var(--color-success-green);
  border: 1px solid var(--color-success-green);
}

.status-badge--warning {
  background: rgba(245, 158, 11, 0.1);
  color: var(--color-warning-amber);
  border: 1px solid var(--color-warning-amber);
}

.status-badge--danger {
  background: rgba(239, 68, 68, 0.1);
  color: var(--color-danger-red);
  border: 1px solid var(--color-danger-red);
}

.status-badge--normal {
  background: transparent;
  color: var(--color-text-secondary);
  border: 1px solid var(--color-bg-subtle);
}

.status-badge--running {
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
```

---

#### پرامپت Codex برای TaskControlPanel Component

```
Create TaskControlPanel component in src/aria/ui/react/components/TaskControlPanel.tsx:

Goal:
Implement TaskControlPanel component according to design spec.

Requirements:
1. Props:
   - state: "idle" | "running" | "paused" | "blocked"
   - onStart: () => void
   - onPause: () => void
   - onResume: () => void
   - onStop: () => void (requires confirmation)

2. States:
   - idle: Show "Start" button
   - running: Show "Pause" and "Stop" buttons
   - paused: Show "Resume" and "Stop" buttons
   - blocked (HITL): Show "Waiting for Human" message

3. Rules:
   - Stop always requires confirmation (modal)
   - Cannot execute directly (only sends intent)
   - Disabled when blocked

4. Styling:
   - Use design tokens
   - Danger button for Stop (red)
   - Primary button for Start/Resume (blue)

Context:
- React/TypeScript
- Integrates with UI Contract Validator
- Part of Task View screen

Code style:
- Functional component
- TypeScript interfaces
- Confirmation modal for stop
- Accessibility (keyboard navigation)
```

```tsx
// src/aria/ui/react/components/TaskControlPanel.tsx
import React, { useState } from 'react';
import { StatusBadge } from './StatusBadge';
import { ConfirmationModal } from './ConfirmationModal';
import './TaskControlPanel.css';

interface TaskControlPanelProps {
  state: 'idle' | 'running' | 'paused' | 'blocked';
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onStop: () => void;
  className?: string;
}

export const TaskControlPanel: React.FC<TaskControlPanelProps> = ({
  state,
  onStart,
  onPause,
  onResume,
  onStop,
  className = '',
}) => {
  const [showStopConfirm, setShowStopConfirm] = useState(false);
  
  const handleStop = () => {
    setShowStopConfirm(true);
  };
  
  const confirmStop = () => {
    onStop();
    setShowStopConfirm(false);
  };
  
  if (state === 'blocked') {
    return (
      <div className={`task-control-panel task-control-panel--blocked ${className}`}>
        <StatusBadge status="paused" severity="warning" />
        <span className="blocked-message">Waiting for Human Input</span>
      </div>
    );
  }
  
  return (
    <>
      <div className={`task-control-panel ${className}`}>
        {state === 'idle' && (
          <button
            className="btn btn-primary"
            onClick={onStart}
            aria-label="Start task"
          >
            Start
          </button>
        )}
        
        {state === 'running' && (
          <>
            <button
              className="btn btn-secondary"
              onClick={onPause}
              aria-label="Pause task"
            >
              Pause
            </button>
            <button
              className="btn btn-danger"
              onClick={handleStop}
              aria-label="Stop task"
            >
              Stop
            </button>
          </>
        )}
        
        {state === 'paused' && (
          <>
            <button
              className="btn btn-primary"
              onClick={onResume}
              aria-label="Resume task"
            >
              Resume
            </button>
            <button
              className="btn btn-danger"
              onClick={handleStop}
              aria-label="Stop task"
            >
              Stop
            </button>
          </>
        )}
      </div>
      
      {showStopConfirm && (
        <ConfirmationModal
          title="Stop Task?"
          message="Are you sure you want to stop this task? Progress will be saved."
          onConfirm={confirmStop}
          onCancel={() => setShowStopConfirm(false)}
          confirmLabel="Stop"
          cancelLabel="Cancel"
          variant="danger"
        />
      )}
    </>
  );
};
```

---

### گام ۲.۵: Confidence Visualization Component 🆕

#### توضیحات

پیاده‌سازی کامپوننت ConfidenceBadge برای نمایش confidence level به صورت بصری و قابل فهم برای کاربر.

#### پرامپت Codex

```
Create Confidence Visualization Component in src/aria/ui/react/components/ConfidenceBadge.tsx:

Goal:
Implement ConfidenceBadge component to visualize confidence levels without exposing technical details.

Requirements:
1. Props:
   - confidence: number (0.0 to 1.0)
   - level: "high" | "medium" | "low" | "quarantined" (derived from confidence)
   - showLabel?: boolean
   - size?: "sm" | "md" | "lg"

2. Visual Rules:
   - Color gradient (green → amber → gray)
   - Progress bar style
   - Icon badge (optional)
   - Tooltip with explanation

3. Forbidden:
   - Percentages (no "85%")
   - Raw numbers (no "0.85")
   - Model-specific terms
   - Trend arrows without explanation

4. Confidence Levels:
   - High (0.7-1.0): Green, "Reliable"
   - Medium (0.4-0.7): Amber, "Caution"
   - Low (0.2-0.4): Gray, "Uncertain"
   - Quarantined (<0.2): Red border, "Disabled"

5. Dynamic Behavior:
   - Updates after execution
   - Confidence drop must be visible
   - Recovery must be explicit

Context:
- React/TypeScript
- Uses design tokens
- Part of ArtifactCard and SkillCard
- Non-technical language

Code style:
- Functional component
- TypeScript interfaces
- CSS modules
- Accessibility (ARIA labels)
```

```tsx
// src/aria/ui/react/components/ConfidenceBadge.tsx
import React from 'react';
import './ConfidenceBadge.css';

interface ConfidenceBadgeProps {
  confidence: number; // 0.0 to 1.0
  showLabel?: boolean;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

type ConfidenceLevel = 'high' | 'medium' | 'low' | 'quarantined';

function getConfidenceLevel(confidence: number): ConfidenceLevel {
  if (confidence >= 0.7) return 'high';
  if (confidence >= 0.4) return 'medium';
  if (confidence >= 0.2) return 'low';
  return 'quarantined';
}

function getConfidenceLabel(level: ConfidenceLevel): string {
  const labels = {
    high: 'Reliable',
    medium: 'Caution',
    low: 'Uncertain',
    quarantined: 'Disabled',
  };
  return labels[level];
}

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({
  confidence,
  showLabel = true,
  size = 'md',
  className = '',
}) => {
  const level = getConfidenceLevel(confidence);
  const label = getConfidenceLabel(level);
  
  return (
    <div
      className={`confidence-badge confidence-badge--${level} confidence-badge--${size} ${className}`}
      role="status"
      aria-label={`Confidence: ${label}`}
      title={`This item is ${label.toLowerCase()} for automatic use`}
    >
      <div className="confidence-bar">
        <div
          className="confidence-fill"
          style={{ width: `${confidence * 100}%` }}
        />
      </div>
      {showLabel && (
        <span className="confidence-label">{label}</span>
      )}
    </div>
  );
};
```

```css
/* src/aria/ui/react/components/ConfidenceBadge.css */
.confidence-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--spacing-xs);
  padding: var(--spacing-xs);
}

.confidence-bar {
  width: 60px;
  height: 4px;
  background: var(--color-bg-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  transition: width 0.3s ease;
}

.confidence-badge--high .confidence-fill {
  background: var(--color-success-green);
}

.confidence-badge--medium .confidence-fill {
  background: var(--color-warning-amber);
}

.confidence-badge--low .confidence-fill {
  background: var(--color-text-secondary);
}

.confidence-badge--quarantined {
  border: 1px solid var(--color-danger-red);
  border-radius: var(--radius-sm);
}

.confidence-badge--quarantined .confidence-fill {
  background: var(--color-danger-red);
}

.confidence-label {
  font-size: var(--font-size-xs);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-secondary);
}

.confidence-badge--high .confidence-label {
  color: var(--color-success-green);
}

.confidence-badge--medium .confidence-label {
  color: var(--color-warning-amber);
}

.confidence-badge--quarantined .confidence-label {
  color: var(--color-danger-red);
}
```

---

### گام ۳: UI Contract Validator (Backend)

#### پرامپت Codex برای UI Contract Validator

```
Create UI Contract Validator in src/aria/ui/contract/validator.py:

Goal:
Implement UI Contract v1.0 validator according to design spec section 6.

Requirements:
1. UIContractValidator class:
   - validate_action(action_type, payload) → ValidationResult
   - is_allowed(action_type) → bool
   - get_allowed_actions() → list[str]
   - get_forbidden_actions() → list[str]

2. Allowed Actions (from section 6):
   - start_task(goal)
   - pause_task
   - resume_task
   - stop_task (requires confirmation)
   - hitl_respond(action)
   - send_chat(message) (rate-limited)
   - toggle_feature(flag) (safe flags only)

3. Forbidden Actions (hard constraints):
   - execute_tools
   - mutate_memory
   - inject_events
   - override_safety
   - force_trust_level
   - silence_hitl_timeout

4. Validation Rules:
   - Preconditions check (e.g., task must be running to pause)
   - Rate limiting (chat messages)
   - Confirmation required (stop_task)
   - Scope validation (feature flags)

5. Error Handling:
   - Clear error messages
   - Action denied reasons
   - Audit logging

Context:
- Python 3.11+
- FastAPI integration
- Used by all UI endpoints
- Part of security layer

Code style:
- Type hints
- Pydantic models
- Async/await
- Comprehensive error handling
- Logging
```

```python
# src/aria/ui/contract/validator.py
"""
UI Contract Validator v1.0

Validates all UI actions against the UI Contract.
"""

from enum import Enum
from typing import Any
from datetime import datetime, timedelta
from collections import defaultdict
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class UIActionType(str, Enum):
    """Allowed UI action types."""
    START_TASK = "start_task"
    PAUSE_TASK = "pause_task"
    RESUME_TASK = "resume_task"
    STOP_TASK = "stop_task"
    HITL_RESPOND = "hitl_respond"
    SEND_CHAT = "send_chat"
    TOGGLE_FEATURE = "toggle_feature"
    # Observation actions (always allowed)
    VIEW_SCREENSHOT = "view_screenshot"
    VIEW_ACTIVITY_LOG = "view_activity_log"
    VIEW_PLAN_STEPS = "view_plan_steps"
    VIEW_STATUS = "view_status"


class ValidationResult(BaseModel):
    """Result of action validation."""
    allowed: bool
    reason: str | None = None
    requires_confirmation: bool = False
    rate_limit_info: dict[str, Any] | None = None


class UIContractValidator:
    """
    Validates UI actions against UI Contract v1.0.
    
    Enforces:
    - Allowed/forbidden actions
    - Preconditions
    - Rate limiting
    - Confirmation requirements
    """
    
    def __init__(self):
        self._rate_limits: dict[str, list[datetime]] = defaultdict(list)
        self._rate_limit_config = {
            UIActionType.SEND_CHAT: {"max": 10, "window_seconds": 60},
        }
    
    def validate_action(
        self,
        action_type: str,
        payload: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None
    ) -> ValidationResult:
        """
        Validate an UI action.
        
        Returns ValidationResult with allowed status and reason.
        """
        payload = payload or {}
        context = context or {}
        
        # Check if action type is valid
        try:
            action_enum = UIActionType(action_type)
        except ValueError:
            return ValidationResult(
                allowed=False,
                reason=f"Unknown action type: {action_type}"
            )
        
        # Check forbidden actions (hard constraints)
        if self._is_forbidden(action_enum):
            return ValidationResult(
                allowed=False,
                reason=f"Action '{action_type}' is forbidden by UI Contract"
            )
        
        # Check preconditions
        precondition_result = self._check_preconditions(action_enum, context)
        if not precondition_result.allowed:
            return precondition_result
        
        # Check rate limits
        rate_limit_result = self._check_rate_limit(action_enum)
        if not rate_limit_result.allowed:
            return rate_limit_result
        
        # Check confirmation requirements
        requires_confirmation = self._requires_confirmation(action_enum)
        
        logger.info(
            "UI action validated",
            action_type=action_type,
            allowed=True,
            requires_confirmation=requires_confirmation
        )
        
        return ValidationResult(
            allowed=True,
            requires_confirmation=requires_confirmation
        )
    
    def _is_forbidden(self, action: UIActionType) -> bool:
        """Check if action is in forbidden list."""
        # All actions in UIActionType enum are allowed
        # Forbidden actions are never in the enum
        return False
    
    def _check_preconditions(
        self,
        action: UIActionType,
        context: dict[str, Any]
    ) -> ValidationResult:
        """Check action preconditions."""
        task_status = context.get("task_status", "idle")
        
        if action == UIActionType.PAUSE_TASK:
            if task_status != "running":
                return ValidationResult(
                    allowed=False,
                    reason="Task must be running to pause"
                )
        
        if action == UIActionType.RESUME_TASK:
            if task_status != "paused":
                return ValidationResult(
                    allowed=False,
                    reason="Task must be paused to resume"
                )
        
        if action == UIActionType.STOP_TASK:
            if task_status not in ["running", "paused"]:
                return ValidationResult(
                    allowed=False,
                    reason="Task must be running or paused to stop"
                )
        
        if action == UIActionType.HITL_RESPOND:
            if not context.get("hitl_active"):
                return ValidationResult(
                    allowed=False,
                    reason="No active HITL request"
                )
        
        return ValidationResult(allowed=True)
    
    def _check_rate_limit(self, action: UIActionType) -> ValidationResult:
        """Check rate limits."""
        if action not in self._rate_limit_config:
            return ValidationResult(allowed=True)
        
        config = self._rate_limit_config[action]
        now = datetime.now()
        
        # Clean old entries
        window_start = now - timedelta(seconds=config["window_seconds"])
        self._rate_limits[action.value] = [
            ts for ts in self._rate_limits[action.value]
            if ts > window_start
        ]
        
        # Check limit
        if len(self._rate_limits[action.value]) >= config["max"]:
            return ValidationResult(
                allowed=False,
                reason=f"Rate limit exceeded: {config['max']} per {config['window_seconds']}s",
                rate_limit_info={
                    "max": config["max"],
                    "window_seconds": config["window_seconds"],
                    "current": len(self._rate_limits[action.value])
                }
            )
        
        # Record action
        self._rate_limits[action.value].append(now)
        
        return ValidationResult(allowed=True)
    
    def _requires_confirmation(self, action: UIActionType) -> bool:
        """Check if action requires confirmation."""
        return action == UIActionType.STOP_TASK
    
    def get_allowed_actions(self) -> list[str]:
        """Get list of all allowed action types."""
        return [action.value for action in UIActionType]
    
    def get_forbidden_actions(self) -> list[str]:
        """Get list of explicitly forbidden actions."""
        return [
            "execute_tools",
            "mutate_memory",
            "inject_events",
            "override_safety",
            "force_trust_level",
            "silence_hitl_timeout",
        ]


# Singleton instance
_validator: UIContractValidator | None = None


def get_contract_validator() -> UIContractValidator:
    """Get the global UI contract validator."""
    global _validator
    if _validator is None:
        _validator = UIContractValidator()
    return _validator
```

---

## ✅ چک‌لیست تکمیل فاز

### Design Spec
- [ ] Page Map کامل مستندسازی شده
- [ ] Design Tokens آماده Figma ایجاد شده
- [ ] Component Catalog کامل نوشته شده
- [ ] Screen-by-Screen Layout Spec مشخص شده
- [ ] Figma Instructions کامل نوشته شده

### Implementation (پیاده‌سازی) 🆕
- [ ] `src/aria/ui/styles/design-tokens.css` — Design Tokens CSS Variables
- [ ] `src/aria/ui/react/components/StatusBadge.tsx` — StatusBadge Component
- [ ] `src/aria/ui/react/components/StatusBadge.css` — StatusBadge Styles
- [ ] `src/aria/ui/react/components/TaskControlPanel.tsx` — TaskControlPanel Component
- [ ] `src/aria/ui/react/components/TaskControlPanel.css` — TaskControlPanel Styles
- [ ] `src/aria/ui/react/components/ConfidenceBadge.tsx` — 🆕 Confidence Visualization Component
- [ ] `src/aria/ui/react/components/ConfidenceBadge.css` — 🆕 Confidence Badge Styles
- [ ] `src/aria/ui/contract/validator.py` — UI Contract Validator v1.0
- [ ] `config/ui_contract.yaml` — UI Contract Configuration

### UI Contract
- [ ] UI Contract v1.0 رسمی نوشته شده
- [ ] Phase Responsibility Map (0–31) کامل است
- [ ] Alignment Checklist کامل است

### Documentation
- [ ] README.md به‌روزرسانی شده
- [ ] تمام references به phase-24 به‌روزرسانی شده
- [ ] Dependencies در فایل‌های بعدی به‌روزرسانی شده

---

## 📎 خروجی‌های فاز

```
Docs/Persian/phases/
└── phase-24-ui-design-spec.md  # ✅ این فایل

Design Artifacts (Figma):
└── ARIA_UI_System.fig  # باید توسط Designer ایجاد شود
    ├── 🧱 Foundations (Variables & Styles)
    ├── 🧩 Components (Atomic → Complex)
    ├── 📐 Layouts (Global Structure)
    ├── 🖥 Screens (Frame-by-Frame)
    └── 🔄 States & Edge Cases

Implementation Artifacts (Codex):
src/aria/ui/
├── styles/
│   └── design-tokens.css          # ✅ Design Tokens CSS Variables
├── react/
│   └── components/
│       ├── StatusBadge.tsx        # ✅ StatusBadge Component
│       ├── StatusBadge.css        # ✅ StatusBadge Styles
│       ├── TaskControlPanel.tsx   # ✅ TaskControlPanel Component
│       ├── TaskControlPanel.css   # ✅ TaskControlPanel Styles
│       ├── ConfidenceBadge.tsx    # 🆕 Confidence Visualization Component
│       └── ConfidenceBadge.css    # 🆕 Confidence Badge Styles
└── contract/
    ├── __init__.py
    └── validator.py                # ✅ UI Contract Validator v1.0

config/
└── ui_contract.yaml               # ✅ UI Contract Configuration
```

---

## ➡️ فاز بعدی | Next Phase

[Phase 25: UI Integration + Interaction Contract](phase-25-ui-integration.md)

---

## 📚 References

1. [Magentic-UI](https://github.com/microsoft/magentic-ui) - Microsoft's human-centered web agent
2. [AG-UI Protocol](https://github.com/ag-ui-protocol/ag-ui) - Agent-User interaction protocol
3. [Figma Variables](https://help.figma.com/hc/en-us/articles/15339657135383-Create-and-manage-variables) - Design tokens
4. [RTL Best Practices](https://uxdesign.cc/designing-a-robust-right-to-left-ui-in-arabic-hebrew-and-farsi-d1e662a09cfa)
