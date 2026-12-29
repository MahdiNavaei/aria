---
title: "ARIA — Adaptive Reasoning & Intelligent Automation"
version: v3
date: "2026-02-02"
---

# Architecture Overview

> **ARIA** یک **دستیار شخصی AI قابل گسترش** است، نه فقط یک Job-Apply Agent.
> این سند معماری **core** را توضیح می‌دهد. برای معماری **multi-domain و extensibility** به [extensibility-architecture.md](extensibility-architecture.md) مراجعه کنید.

---

## Vision: Personal AI Assistant

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       ARIA — Personal AI Assistant                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │                              UI Layer                                  │ │
│  │  • Chat Panel   • Live Browser View   • HITL Panel   • Dashboard      │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                      │                                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │  Job-Apply  │  │   Cursor    │  │   Desktop   │  │   Future    │       │
│  │   Domain    │  │   Domain    │  │   Domain    │  │   Domains   │       │
│  │  (Phase 1)  │  │  (Phase 2)  │  │  (Phase 3)  │  │             │       │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘       │
│         └────────────────┼────────────────┼────────────────┘              │
│                          ▼                                                 │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │                       Orchestration Core                               │ │
│  │  • Task Router    • Brain (LLM)    • Policy Engine    • Learning      │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                          │                                                 │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │                      Data Infrastructure                               │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │ │
│  │  │    Kafka    │  │    Redis    │  │   Storage   │  │  Artifacts  │   │ │
│  │  │ (Event Bus) │  │  (State)    │  │(Snapshots)  │  │(Skills/etc) │   │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**کلیدی‌ترین اصول:**
1. **Domain-agnostic Core** — Brain/Memory/Events برای همهٔ domainها مشترک
2. **Plugin-based Domains** — هر domain یک plugin است (job_apply، cursor، desktop)
3. **Self-improving** — از اشتباهات یاد می‌گیرد و artifact تولید می‌کند
4. **User-centric** — کاربر را می‌شناسد و شخصی‌سازی می‌کند
5. **UI-first HITL** — کاربر همیشه در کنترل است و می‌تواند مداخله کند

**سندهای مرتبط:**
- [UI Design](ui-design.md) — طراحی رابط کاربری و HITL
- [Data Infrastructure](data-infrastructure.md) — Kafka/Redis/Storage architecture
- [Extensibility Architecture](extensibility-architecture.md) — Plugin system و multi-domain
- [Unified Memory](unified-memory.md) — Cross-domain learning
- [User Context](user-context.md) — Persona management
- [Project Structure](project-structure.md) — Code organization

---

## Diagrams (C4-style)

```text
Diagram 1 — Logical Architecture (C4 سطح کانتینر)
                        +----------------------+
                        |        User          |
                        |  goal / feedback     |
                        +----------+-----------+
                                   |
                                   v
+--------------------------------------------------------------------------+
|                              Brain (Orchestrator)                        |
|  - planning (capabilities)                                               |
|  - policy evaluation                                                     |
|  - skill selection/expansion                                             |
|  - supervision (retry / vision / human)                                  |
|  - state tracking                                                        |
+-------------------+----------------------+-------------------------------+
                    |                      |
                    | capability calls      | reads/writes
                    v                      v
          +-------------------+     +-----------------------+
          |    Hand (Executor)|     |    Artifact Store     |
          |  - tool routing   |     |  skills/policies/uiRef|
          |  - ui_ref resolve |     |  selectors/obs/snaps  |
          |  - deterministic  |     +-----------------------+
          +---------+---------+
                    |
                    | uses adapters (tools in hand)
                    v
        +---------------------------+
        |   Tool Adapters / Tools   |
        |  - Browser/RPA (Playwright)|
        |  - Desktop RPA (future)   |
        |  - Molbot tools (optional)|
        |  - Cursor adapter (future)|
        +-------------+-------------+
                      |
                      v
                +-----------+
                |Environment|
                | Web/OS/IDE|
                +-----------+

   (fallback perception)                         (human supervision)
          +--------------------+                +---------------------+
          |   Eye (Perception) |                | Human-in-the-Loop UI |
          | - screenshot ->    |                | - approve/override   |
          |   bbox/labels      |                | - annotate semantics |
          +---------+----------+                +----------+----------+
                    \                                   /
                     \                                 /
                      \                               /
                       v                             v
                    +--------------------------------------+
                    |             Event Bus                |
                    | (Kafka/Redpanda)                      |
                    | - execution/observation/human/artifact|
                    +--------------------------------------+
```

نکته کلیدی: Brain هیچ‌وقت ابزارها را مستقیم صدا نمی‌زند. Brain فقط capability می‌فرستد به Hand.

```text
Diagram 2 — Control Flow (Happy Path)
User goal
  |
  v
Brain: plan next capability ------------------------+
  |                                                 |
  v                                                 |
Hand: route capability -> tool adapter              |
  |                                                 |
  v                                                 |
Tool executes in environment                         |
  |                                                 |
  v                                                 |
Hand emits: hand.execution + hand.observation       |
  |                                                 |
  v                                                 |
Brain updates state + (optional) triggers learning--+
```

```text
Diagram 3 — Failure Path (Vision + Human Correction + Learning)
Brain plans capability
  |
  v
Hand executes (DOM locator fails) -> hand.execution(success=false)
  |
  v
Hand emits observation (maybe blocker/captcha) -> hand.observation
  |
  v
Brain decides recovery:
  |
  +--> (A) Vision fallback:
  |       Eye consumes screenshot -> eye.perception (bbox + semantic_label)
  |       Hand retries using vision locator -> success
  |
  +--> (B) Human handoff:
          Human clicks/types -> human.action (semantic_label + coords)
          Learning generates:
             - ui_ref update / selector update
             - policy (e.g., captcha_requires_human)
          -> learning.artifact (+ artifact_ref)
```

```text
Diagram 4 — Data Flow (Events vs Artifacts)
              +---------------------+
              |     Event Bus       |
              |  (append-only log)  |
              +----+-----------+----+
                   |           |
     timeline/replay|           | references
                   v           v
       +----------------+   +-------------------+
       | Replay Engine  |   | Artifact Store     |
       | (deterministic)|   | (versioned files)  |
       +----------------+   +-------------------+

Event Bus holds:
- small messages (IDs, refs, metadata)

Artifact Store holds:
- skills/policies/ui_refs/selectors (YAML/JSON)
- snapshots (screenshot/dom/obs) via content refs
```

```text
Diagram 5 — Capability Boundary (مهم برای «تمیزی» معماری)
Brain knows:                 Hand/Tools know:
- capability name            - how to execute it
- parameters                 - locators/selectors
- context refs               - UI tech (DOM, coords)
- policies/skills            - backend (Playwright, OS, ...)
```

---

## 0) Scope

این پروژه یک موتور Agentic برای اجرای کارهای واقعی در محیط‌های دیجیتال (وب/دسکتاپ/IDE) است که بر پایه‌ی حلقه‌ی **Plan → Act → Observe → Learn** طراحی شده. نسخه‌ی MVP روی **Job-Apply Automation** (وب) تمرکز دارد، اما معماری از ابتدا برای توسعه به Desktop automation و Cursor/IDE integration آماده است.

## 1) Design Principles

- **Brain ابزار را نمی‌شناسد** — Brain فقط با مفاهیم سطح بالا مثل capability، parameters و context کار می‌کند. هیچ وابستگی مستقیم به Playwright/Molbot/Cursor ندارد.
- **Hand فقط اجرا می‌کند** — Hand یک لایه‌ی اجرایی یکنواخت (executor/actuator) است که وظیفه‌اش: route کردن capability به ابزار مناسب، resolve کردن ui_ref و تولید رویدادهای اجرایی است.
- **Tools = ابزار در دست** — ابزارها backendهای قابل تعویض‌اند. ابزار می‌تواند Playwright، RPA دسکتاپ، ابزارهای Molbot یا adapter مخصوص Cursor باشد. ابزارها تصمیم‌گیری یا یادگیری انجام نمی‌دهند.
- **Eye فقط در fallback وارد می‌شود** — Vision زمانی فعال می‌شود که DOM locator شکست بخورد یا state محیط مبهم باشد.
- **Everything is an Event** — سیستم با eventهای نسخه‌دار و correlation IDs ردیابی می‌شود تا replay، observability، و یادگیری قابل اتکا باشد.
- **Learning از trace و اصلاح انسانی** — یادگیری به شکل تولید artifactهای قابل استفاده مجدد (Skill/Policy/UIRef/Selector) انجام می‌شود، نه صرفاً prompt tweaking.

## 2) System Components

### 2.1 Brain (Orchestrator)

- **مسئولیت‌ها:** تبدیل goal به برنامه‌ی اجرایی (capability sequence)، ارزیابی policyها (guard/override/route)، انتخاب skill و expand کردن آن به steps، نظارت (retry/vision fallback/human handoff)، نگهداری ExecutionState و پیشرفت تسک.
- **ورودی‌ها:** رویدادهای hand.execution, hand.observation, eye.perception, human.action, learning.artifact.
- **خروجی‌ها:** agent.plan (برنامه و steps)، agent.error (خطاهای کنترلی/سیاستی/بلاک شدن task)، فراخوانی capability از طریق interface Hand.

### 2.2 Hand (Executor)

- **مسئولیت‌ها:** نگاشت capability به adapter مناسب (tool routing)، اجرای deterministic با timeout/retry، resolve کردن ui_ref با multi-locator strategy، تولید trace قابل replay.
- **خروجی‌ها:** hand.execution (نتیجه اجرای capability)، hand.observation (مشاهده وضعیت محیط با refs).

### 2.3 Tool Adapters (Tools in Hand)

نمونه‌ها: Browser/RPA adapter (Playwright) برای وب، Desktop adapter برای ویندوز (فاز بعد)، Molbot tools adapter (اختیاری)، Cursor adapter برای اجرای taskهای coding و دریافت diff/tests (فاز ۳). **قانون:** ابزارها نباید planning/learning انجام دهند؛ فقط اجرای primitive actions.

### 2.4 Eye (Perception)

- **مسئولیت‌ها:** دریافت screenshot_ref، تولید proposalها: semantic_label + bbox + confidence، کمک به resolve عنصر وقتی DOM locator شکست می‌خورد.
- **خروجی:** eye.perception.

### 2.5 Human-in-the-Loop (HITL) & UI

- **مسئولیت‌ها:** approve/override در اکشن‌های پرریسک، اصلاح مسیر در شکست‌ها (click/type)، تولید signal آموزشی (semantic label + action trace).
- **خروجی:** human.action.
- **UI Components:** Chat Panel (command)، Live Browser View (transparency)، HITL Panel (intervention)، Activity Log (observability).
- **جزئیات:** [UI Design](ui-design.md)

### 2.6 Learning Engine

- **مسئولیت‌ها:** تبدیل execution trace و human correction به artifact: UIRef update، Selector/Locator updates، Skill induction، Policy induction.
- **خروجی:** learning.artifact (همراه artifact_ref).

## 3) UIRef Abstraction

ui_ref یک **anchor معنایی** است، نه یک selector. هر UIRef می‌تواند چندین locator داشته باشد (css/xpath/role/text/vision_bbox) با confidence و source.

- UI/DOM تغییر می‌کند، اما معنا ثابت‌تر است (مثلاً apply_button).
- Human correction و Vision fallback می‌توانند locatorهای جدید را به همان UIRef اضافه کنند.
- Skillها به جای تکیه بر selector شکننده، به UIRef تکیه می‌کنند.
- محل resolve: داخل Hand (نه Brain).

## 4) Skill vs Policy

- **Skill:** یک macro اجرایی: sequence از capabilityها؛ دارای precondition/postcondition؛ هدف: افزایش reuse و کاهش time-to-completion.
- **Policy:** قانون تصمیم‌سازی برای Brain؛ guard/override/route (مثلاً require_human برای captcha یا submit)； هدف: افزایش ایمنی و سازگاری با failure patterns.

## 5) Control Flow

### 5.1 Happy Path

کاربر goal می‌دهد (agent.command:start) → Brain برنامه می‌دهد (agent.plan) → Brain یک capability call می‌سازد و به Hand می‌دهد → Hand اجرا می‌کند و hand.execution تولید می‌کند → Hand یک hand.observation با refs تولید می‌کند → Brain state را update می‌کند و step بعدی را انتخاب می‌کند → Learning در پس‌زمینه از trace می‌تواند artifact بسازد (اختیاری).

### 5.2 Failure & Recovery Path

- **حالت A (locator شکست خورد، recoverable):** Hand: hand.execution(success=false, error=recoverable) → Brain: تصمیم به vision fallback → Eye: eye.perception (bbox/label) → Hand: retry با locator vision/human → success.
- **حالت B (blocker مثل captcha):** hand.observation blocker را گزارش می‌کند → Policy: require_human → Human: human.action → Learning: تولید learning.artifact (policy + ui_ref_update).

### 5.3 High-Risk Actions

برای اکشن‌های پرریسک (submit نهایی، upload رزومه، login، ارسال اطلاعات شخصی)، Policy/flag می‌تواند confirmation انسانی را اجباری کند یا اجرای capability را بلاک کند.

## 6) Data Model Overview

### 6.1 Event Bus (Kafka/Redpanda)

رویدادهای کلیدی (نسخه‌دار و correlation-friendly): agent.command, agent.plan, hand.execution, hand.observation, eye.perception, human.action, learning.artifact, agent.error.  
Correlation IDs: session_id, trace_id, step_id, execution_id.

**چرا Kafka:**
- **Durable** — هیچ event گم نمی‌شود
- **Replayable** — برای learning و regression
- **Multi-consumer** — Brain, Learning, UI همه می‌خوانند

**جزئیات:** [Data Infrastructure](data-infrastructure.md)

### 6.2 State Store (Redis)

Real-time state برای تصمیم‌گیری سریع:
- **Session State** — وضعیت جاری session
- **Working Memory** — context برای LLM
- **Cache** — selector cache، LLM response cache
- **Flags** — awaiting_human، pause_requested

**چرا Redis:**
- **Fast** — sub-millisecond latency
- **TTL** — automatic expiry for session data
- **Pub/Sub** — real-time notifications

**جزئیات:** [Data Infrastructure](data-infrastructure.md)

### 6.3 Artifact Store

Artifactها خارج از Kafka ذخیره می‌شوند و Kafka فقط artifact_ref می‌دهد. Types: skills, policies, ui_refs, selectors, observations/snapshots refs. مزیت: versioning، reviewable artifacts، replay deterministic.

## 7) Observability & Replay

هر run با trace_id و session_id قابل دنبال‌کردن است. Replay با join کردن hand.execution و hand.observation روی execution_id. Golden traces برای regression: کاهش human interventions، افزایش success rate، کاهش retries.

## 8) Security & Privacy (High-Level)

PII در logs باید mask شود (خصوصاً فرم‌ها و رزومه). ذخیره‌ی screenshot/dom باید با retention policy کنترل شود. ابزارهای third-party باید در sandbox اجرا شوند. high-risk gates برای جلوگیری از رفتار ناخواسته.

## 9) Extensibility

- اضافه کردن ابزار جدید: فقط adapter جدید در adapters/، بدون تغییر Brain.
- اضافه کردن capability جدید: افزودن schema و mapping در Hand.
- اضافه کردن Cursor integration: adapter جدید + capabilityهای coding، بدون تغییر event model اصلی.

## 10) Example Scenarios (Summary)

- **Scenario A — Simple Apply:** open_page → find_job_cards → open_job_post → detect_apply_entry → start_flow → extract_form → fill_form → submit.
- **Scenario B — Captcha + Human Correction + Learning:** detect_apply_entry fails → blocker captcha → human action → ui_ref update + policy created → next runs require_human on captcha.

## 11) Model Stack (Runtime)

Brain، Eye و (در صورت نیاز) Coder/ML از مدل‌های LLM/VLM محلی (مثلاً Ollama) استفاده می‌کنند. نگاشت نقش‌ها به مدل‌های مشخص، پیکربندی پیشنهادی و قواعد استفاده در سند جداگانه **[Runtime Model Stack](runtime-models.md)** آمده است تا معماری بدون وابستگی به مدل خاص بماند و در عین حال پیاده‌سازی با مدل‌های موجود (مثل Dorna/Qwen/Gemma/VLM) مشخص باشد.

---

**سندهای مرتبط:**
- [UI Design](ui-design.md) — طراحی رابط کاربری
- [Data Infrastructure](data-infrastructure.md) — Kafka/Redis/Storage
- [Event Model](event-model.md) — Event schemas
- [Capability Catalog](capability-catalog.md) — لیست capabilities
- [Runtime Models](runtime-models.md) — LLM/VLM models
- [ADR Index](adr/) — تصمیم‌های معماری
