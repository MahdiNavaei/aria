# 📋 گزارش جامع فازها و ADRهای پروژه ARIA

> **تاریخ تهیه:** 2026-02-18  
> **منابع:** `Docs/Persian/phases`، `Docs/Persian/adr` و تمام زیرفولدرها  
> **وضعیت:** گزارش کامل و ممیزی‌شده

---

## فهرست مطالب

1. [نمای کلی پروژه ARIA](#۱-نمای-کلی-پروژه-aria)
2. [فازهای اصلی (۰ تا ۳۵)](#۲-فازهای-اصلی-۰-تا-۳۵)
3. [گزارش‌های تکمیل فازها](#۳-گزارش‌های-تکمیل-فازها)
4. [فولدر UI Design](#۴-فولدر-ui-design)
5. [ADRها (Architecture Decision Records)](#۵-adrها-architecture-decision-records)
6. [وابستگی‌ها و مسیر بحرانی](#۶-وابستگی‌ها-و-مسیر-بحرانی)
7. [وضعیت فعلی و جمع‌بندی](#۷-وضعیت-فعلی-و-جمع‌بندی)

---

## ۱. نمای کلی پروژه ARIA

**ARIA** یک **Agentic Automation Engine** است که برای اتوماسیون وظایف در محیط وب، دسکتاپ و IDE طراحی شده است. هدف اصلی: **Job Apply** (جستجو، تطبیق و اپلای خودکار روی آگهی‌های شغلی) با قابلیت‌های یادگیری، HITL و ایمنی.

### ساختار کلی معماری

| لایه | نقش | توضیح |
|------|-----|-------|
| **Brain** | Orchestrator | برنامه‌ریزی، تصمیم‌گیری، LangGraph |
| **Hand** | Executor | اجرای capabilityها (web/desktop/ML) |
| **Eye** | Perception | VLM، screenshot، UIRef، تشخیص blocker |
| **Learning** | Artifact Producer | Skill، Policy، UIRef از traces |
| **Safety** | Guardrails | Domain Policy، Risk Detector، HITL |

### فازبندی کلی (v3)

- **فازهای ۰–۱۰:** هسته MVP ✅ **تکمیل شده**
- **فازهای ۱۱–۱۴:** Vendor، Core Completion، Observability، Artifacts
- **فازهای ۱۵–۲۰:** Trust Envelope، ETAC، Why NOT، Replay، Failure Taxonomy، Teacher Feedback
- **فازهای ۲۱–۲۳:** Governance (Failure Ownership، Knowledge Decay، Data Governance)
- **فازهای ۲۴–۳۵:** UI Design Spec، Integration، Outcome، Matching، MCP، CLI، Contracts، CI، E2E

---

## ۲. فازهای اصلی (۰ تا ۳۵)

### ۲.۱ فازهای هسته MVP (۰–۹) — تکمیل شده

| فاز | فایل | عنوان | گام‌ها |
|-----|------|-------|--------|
| **0** | phase-00-foundation.md | زیرساخت و Setup | 8 گام |
| **1** | phase-01-events-data.md | Event Model و Data Infrastructure | 6 گام |
| **2** | phase-02-memory.md | سیستم حافظه (Mem0) | 5 گام |
| **3** | phase-03-brain.md | مغز (LangGraph Orchestration) | 7 گام |
| **4** | phase-04-eye.md | چشم (Perception با VLM) | 6 گام |
| **5** | phase-05-hand.md | دست (Execution Adapters) | 8 گام |
| **6** | phase-06-job-apply.md | پلاگین Job Apply | 7 گام |
| **7** | phase-07-learning.md | Learning Loop | 6 گام |
| **8** | phase-08-ui.md | رابط کاربری و Dashboard | 6 گام |
| **9** | phase-09-testing.md | تست و یکپارچه‌سازی نهایی | 5 گام |

### ۲.۲ فازهای زیرساخت (۱۰–۱۴)

| فاز | فایل | عنوان |
|-----|------|-------|
| **10** | phase-10-safety.md | Safety و Guardrails |
| **11** | phase-11-vendor-integrations.md | Vendor Integrations |
| **12** | phase-12-completion.md | Core Completion + Event Bus + Graceful Degradation + Self-Healing + Checkpointing + Offline Queue + Watchdog + Memory Leak + GPU OOM |
| **13** | phase-13-observability.md | Observability + Latency Budget + Windows Signals |
| **14** | phase-14-artifacts.md | Artifacts + Replay/Failure Schemas |

### ۲.۳ فازهای Critical Path (۱۵–۲۰)

| فاز | فایل | عنوان |
|-----|------|-------|
| **15** | phase-15-trust-envelope.md | Trust Envelope (Runtime Confidence) |
| **16** | phase-16-etac.md | ETAC (Tool Routing & Activation) |
| **17** | phase-17-why-not-inspector.md | Why NOT? Inspector |
| **18** | phase-18-deterministic-replay.md | Deterministic Replay & Counterfactual |
| **19** | phase-19-failure-taxonomy.md | Failure Taxonomy & Auto-Clustering |
| **20** | phase-20-teacher-feedback.md | Teacher Feedback System |

### ۲.۴ فازهای Governance (۲۱–۲۳)

| فاز | فایل | عنوان |
|-----|------|-------|
| **21** | phase-21-failure-ownership.md | Failure Ownership Model |
| **22** | phase-22-knowledge-decay-forgetting.md | Knowledge Decay & Forgetting |
| **23** | phase-23-data-governance-compliance.md | Data Governance & Compliance |

### ۲.۵ فازهای یکپارچه‌سازی (۲۴–۳۵)

| فاز | فایل | عنوان |
|-----|------|-------|
| **24** | phase-24-ui-design-spec.md | UI Design Spec + Architecture RFC + Figma + UI Contract v1.0 |
| **25** | phase-25-ui-integration.md | UI Integration + Onboarding + Trust Calibration |
| **26** | phase-26-outcome-tracking.md | Outcome Tracking + BI & ROI + Taxonomy + Narratives |
| **27** | phase-27-user-context.md | User Context Management |
| **28** | phase-28-matching.md | Matching (۳ لایه) |
| **29** | phase-29-mcp-plugins-learning-guardrails.md | MCP/Plugins + Learning Guardrails |
| **30** | phase-30-cli-deployment-flags.md | CLI، Deployment + Security + Model Lifecycle |
| **31** | phase-31-brain-hand-contract.md | Brain↔Hand + Windows Reliability |
| **32** | phase-32-observability-completion.md | Observability Completion |
| **33** | phase-33-ci-governance-enforcement.md | CI & Governance Enforcement |
| **34** | phase-34-golden-traces-testing.md | Golden Traces & Regression Testing |
| **35** | phase-35-e2e-prr.md | E2E Testing & PRR (فاز نهایی) |

---

## ۳. گزارش‌های تکمیل فازها

### ۳.۱ وضعیت کلی (طبق reports/README.md)

| فاز | عنوان | وضعیت |
|-----|-------|-------|
| 0 | Foundation | ✅ تکمیل |
| 1 | Events & Data | ✅ تکمیل |
| 2 | Memory | ✅ تکمیل |
| 3 | Brain | ✅ تکمیل |
| 4 | Eye | ✅ تکمیل |
| 5 | Hand | ✅ تکمیل |
| 6 | Job Apply | ✅ تکمیل |
| 7 | Learning | ✅ تکمیل |
| 8 | UI | ✅ تکمیل |
| 9 | Testing & Deploy | ✅ تکمیل |

### ۳.۲ خلاصه گزارش‌های کلیدی

#### فاز ۰ — Foundation
- **تاریخ:** 2026-02-03
- **وضعیت:** کاملاً تکمیل شده
- **کارهای انجام‌شده:** ساختار فولدرها، pyproject.toml، Docker Compose (Redpanda, Redis, Qdrant)، Configuration، Logging/Tracing، Git/Pre-commit، Makefile/Scripts، Documentation
- **اصلاحات بعدی:** Production Readiness (حذف dependencies استفاده‌نشده)، Infrastructure Auto-Start (infra_autostart.py، preflight.py، health checks)
- **نسخه گزارش:** 1.2

#### فاز ۱ — Events & Data
- EventEnvelope، EventBus (Kafka/Redpanda)، StateStore (Redis)، EventEmitter
- Integration tests برای Kafka/Redis/EventEmitter

#### فاز ۲ — Memory
- WorkingMemory (Redis)، EpisodicMemory (Mem0)، SemanticMemory (Artifacts + Mem0)
- MemoryManager یکپارچه

#### فاز ۳ — Brain
- LLM Client (Ollama/OpenAI)، AgentState، Planner، Executor، Observer، HITL، LangGraph
- ReAct Reasoner، Persistent Checkpointing، Web Extraction Template
- اصلاحات: OpenAI Vision، LLM Configuration، Model Warmup، Observation-Before-Action

#### فاز ۴ — Eye
- Screenshot، VLM Analyzer، UIRef Extraction، Observation Model، Eye Service

#### فاز ۵ — Hand
- Vendor: browser-use، skyvern
- Capability Interface، Browser Adapter، Desktop Adapter، Form Filler، ML Adapter، Hand Service

#### فاز ۶ — Job Apply
- AIHawk، ProfileManager، Job Extractor، Matcher، Job Apply Service
- Cover Letter Generator، JobSpy Multi-Platform Search، Application Store

#### فاز ۳۹ — QLoRA Background Orchestrator
- QLoRABackgroundPolicy، ResourceSnapshot، idle-aware worker
- config/qlora.yaml

#### فاز ۴۱ — ممیزی Docs/Front/Back/UI
- ممیزی Docs، تطبیق endpointها، i18n دوزبانه، رفع خطای Redis

#### فاز ۴۲ — اتصال Repoها
- **هدف:** اتصال واقعی vendor/ و .research/ بدون اجرای سناریو E2E
- **خروجی:** `config/repo_integration_matrix.yaml`
- **پوشش:** 21 vendor + 42 research = 63 repo
- **توزیع mode:** runtime_primary (4)، runtime_fallback (12)، ci_eval (4)، pattern_adopted (42)، deferred_with_reason (1)

---

## ۴. فولدر UI Design

### ۴.۱ ساختار

```
UI Design/
├── README.md
├── phase-00-ui-redesign.md
├── phase-01-ui-implementation-spec.md
├── phase-02-ui-technical-spec.md
├── phase-index.md
├── component-api-conventions.md
├── phases/
│   ├── phase-03-design-system.md
│   ├── phase-04-app-shell.md
│   ├── ... (phase-05 تا phase-23)
│   ├── runs-data-contracts.md
│   └── UI-UX-Handbook.md
└── reports/
    └── ui-redesign-implementation-report.md
```

### ۴.۲ فازهای طراحی UI (۰۰–۰۲)

| فاز | فایل | محتوا |
|-----|------|-------|
| **00** | phase-00-ui-redesign.md | سند کامل طراحی — فلسفه، Design System، IA، Component Catalog، واژه‌نامه |
| **01** | phase-01-ui-implementation-spec.md | Use When، State Handling، Wireframes، Flows، Acceptance Criteria |
| **02** | phase-02-ui-technical-spec.md | Route Map، API/WS Mapping، Stores، Component Mapping، Gap Analysis |

### ۴.۳ فازهای پیاده‌سازی UI (۰۳–۲۳)

| # | فاز | عنوان |
|---|-----|-------|
| 03 | Design System | Tokens، Colors، Typography |
| 04 | App Shell | Layout، Sidebar، TopBar، ConnectionBar |
| 05 | Atoms | Button، Badge، Input، Skeleton |
| 06 | Molecules | MetricCard، TimelineEvent، ConnectionStatus |
| 07 | Dashboard | ActionRequiredStrip، Metrics، Active Run |
| 08 | Inbox | InboxPage، InboxQueue، InboxItemRow |
| 09 | Runs List | RunsListPage، RunsTable |
| 10 | Run Detail L1 | L1 Strip، Actions |
| 11 | Run Detail L2 | Plan، Vision، Reasoning، Activity |
| 12 | Run Detail Timeline | Timeline، Jump Anchors |
| 13 | ChatSheet | GlobalChatSheet، ContextPill |
| 14 | HITL Center | HITLDecisionCard v2 |
| 15–19 | Workspace & System | Jobs، Analytics، Artifacts، Inspector، Settings |
| 20–23 | Integration | WebSocket→Inbox، i18n/RTL، Performance، Migration |

### ۴.۴ گزارش پیاده‌سازی UI (ui-redesign-implementation-report.md)

**نسخه:** v1.1 | **تاریخ:** 2026-02-16

#### فازهای پیاده‌سازی‌شده در فرانت‌اند
- **۰۳** Design System
- **۰۴** App Shell
- **۰۵** Atoms
- **۰۶** Molecules
- **۰۷** Dashboard
- **۰۸** Inbox
- **۰۹** Runs List
- **۱۰** Run Detail L1
- **۱۱** Run Detail L2
- **۱۳** ChatSheet

#### فازهای ناقص/باقی‌مانده
- **۱۲** Run Detail Timeline
- **۱۴** HITL Center v2
- **۱۵–۱۹** Jobs، Analytics، Artifacts، Inspector، Settings (v2)
- **۲۰–۲۳** WebSocket→Inbox، i18n/RTL، Performance، Migration

#### Audit v1.1 (اصلاحات)
- openChat=1: OpenChatFromQuery در AppShell
- ConnectionBar i18n: کلیدهای connection.*
- Breadcrumbs runId: looksLikeRunId
- Command Palette: Inbox و Runs اضافه شدند

#### مفاهیم کلیدی
- **Run-centric:** ویترین اصلی = Run Detail با trace، timeline، replay
- **Ops Inbox:** صندوق ورودی تصمیم‌ها
- **Context-aware Chat:** یک چت با Context Pill و Run tag
- **Progressive Disclosure:** L1 → L2 → L3 → L4

---

## ۵. ADRها (Architecture Decision Records)

### ۵.۱ نقشه ADR به لایه‌ها

| ADR | موضوع | Brain | Hand | Eye | Learning | Safety | Data |
|-----|--------|:-----:|:----:|:---:|:--------:|:------:|:----:|
| ADR-001 | Event-Sourcing (Kafka/Redpanda) | ● | ● | ● | ● | — | ● |
| ADR-002 | جداسازی Brain و Hand با Capability Contract | ● | ● | — | — | — | — |
| ADR-003 | UIRef Multi-Locator | ● | ● | — | ● | — | — |
| ADR-004 | Skills و Policies جدا | ● | — | — | ● | — | — |
| ADR-005 | Artifact Store خارج از Event Bus | — | ● | — | ● | — | ● |
| ADR-006 | HITL First-Class | ● | ● | — | ● | ● | — |
| ADR-007 | Vision Fallback | ● | ● | ● | — | — | — |
| ADR-008 | Content-Addressed Refs (SHA-256) | — | ● | — | ● | — | ● |
| ADR-009 | Safety Gates | ● | — | — | — | ● | — |
| ADR-010 | Metrics and Success Criteria | ● | ● | — | ● | — | ● |

### ۵.۲ خلاصه تصمیمات ADR

| ADR | تصمیم کلیدی |
|-----|-------------|
| **ADR-001** | Event-Sourcing با Kafka/Redpanda؛ eventها سبک و ref-only؛ Artifact Store جدا |
| **ADR-002** | Brain فقط CapabilityCall می‌سازد؛ Hand فقط ExecutionResult برمی‌گرداند؛ جداسازی کامل |
| **ADR-003** | UIRef با multi-locator (css/xpath/role/aria/text/vision_bbox)؛ resolve در Hand |
| **ADR-004** | Skill = macro اجرایی؛ Policy = rule تصمیم‌گیری؛ هر دو artifact جدا |
| **ADR-005** | Kafka فقط eventهای سبک؛ Artifact Store برای skills/policies/snapshots |
| **ADR-006** | HITL ابزار رسمی؛ human.action event؛ learning از human correction |
| **ADR-007** | Eye فقط در failure/ambiguity؛ مسیر نرمال DOM-first |
| **ADR-008** | Snapshot refs با sha256(content)؛ dedup و integrity |
| **ADR-009** | Policy-driven Safety Gates؛ high-risk → require_human/confirmation |
| **ADR-010** | متریک‌های Execution، Failure، Learning، Safety؛ Success Criteria |

### ۵.۳ Non-Goals صریح

| غیرهدف | توضیح |
|--------|-------|
| Bypass Captcha ❌ | در مواجهه با captcha: require_human و pause |
| Full Automation Without Human ❌ | اکشن‌های پرریسک نیاز به تأیید انسانی |
| Replace Human Judgment ❌ | تصمیم نهایی اپلای/اسکیپ می‌تواند به انسان واگذار شود |
| Store Raw PII in Events ❌ | فقط refها و metadata |
| Tool as Decision-Maker ❌ | ابزارها فقط اجرا می‌کنند |
| Vision-First for Every Step ❌ | Eye فقط fallback |

---

## ۶. وابستگی‌ها و مسیر بحرانی

### ۶.۱ وابستگی‌های اصلی

```
Phase 0 (Foundation)
    ├──→ Phase 1 (Events/Data) ───→ Phase 7 (Learning) ───→ Phase 14 (Artifacts)
    │         │                              │                      │
    │         │                              └──→ Phase 15–20 (Critical Path)
    │         │
    │         └──→ Phase 8 (UI) ───→ Phase 21–23 (Governance) ───→ Phase 24 (UI Design)
    │
    ├──→ Phase 2 (Memory) ───→ Phase 3 (Brain) ───→ Phase 6 (Job Apply)
    │                                   ├──→ Phase 4 (Eye) ───→ Phase 5 (Hand)
    │                                   └──→ Phase 29, 30
    │
    ├──→ Phase 9 (Testing) ───→ Phase 32–35 (Observability، CI، Golden Traces، E2E)
    │
    ├──→ Phase 10 (Safety) ───→ Phase 13 (Observability)
    │
    └──→ Phase 11 (Vendor) ───→ Phase 12 (Completion)
```

### ۶.۲ مسیر بحرانی (فازهای ۱۵–۲۰)

```
Phase 14 (Artifacts)
    └──→ Phase 15 (Trust Envelope)
              └──→ Phase 16 (ETAC)
                        └──→ Phase 17 (Why NOT?)
                                  └──→ Phase 18 (Replay)
                                            └──→ Phase 19 (Failure Taxonomy)
                                                      └──→ Phase 20 (Teacher Feedback)
```

> فازهای ۱۵–۲۰ به‌ترتیب وابسته‌اند و نمی‌توانند موازی اجرا شوند.

---

## ۷. وضعیت فعلی و جمع‌بندی

### ۷.۱ خلاصه وضعیت

| بخش | وضعیت | توضیح |
|-----|-------|-------|
| **MVP Core (0–9)** | ✅ تکمیل | Foundation تا Testing |
| **Safety (10)** | ✅ | Domain Policy، Risk Detector، PII |
| **Vendor/Completion (11–14)** | 📝 در حال انجام | phase-42 گزارش اتصال repoها |
| **Critical Path (15–20)** | 📝 در انتظار | Trust، ETAC، Why NOT، Replay، Taxonomy، Teacher |
| **Governance (21–23)** | 📝 در انتظار | Failure Ownership، Knowledge Decay، Data Gov |
| **Integration (24–35)** | 📝 در انتظار | UI Design Spec تا E2E |
| **UI Mission Control** | 🔄 نیمه‌کامل | فازهای ۰۳–۱۱ و ۱۳ پیاده شده؛ ۱۲، ۱۴–۲۳ باقی‌مانده |

### ۷.۲ آمار کلی

- **تعداد فازهای تعریف‌شده:** ۳۶ (۰ تا ۳۵ + Extra-01)
- **تعداد گزارش‌های تکمیل:** ۴۷+ فایل در `reports/`
- **تعداد ADRها:** ۱۰ (همه Accepted)
- **تعداد فازهای UI Design:** ۲۴ (۰۰ تا ۲۳)

### ۷.۳ گام‌های پیشنهادی بعدی

1. **تکمیل فاز ۱۲ (Run Detail Timeline)** در UI
2. **پیاده‌سازی HITL Center v2** (فاز ۱۴ UI)
3. **فاز ۲۰ (WebSocket→Inbox)** برای اتصال واقعی Inbox به eventها
4. **پیش‌برد فازهای ۱۵–۲۰** (Critical Path)
5. **فاز ۲۳ (Migration & Cutover)** برای فعال‌سازی feature flag و cutover نهایی

---

**پایان گزارش**

*این گزارش بر اساس خواندن تمام فایل‌های داخل `Docs/Persian/phases` و `Docs/Persian/adr` تهیه شده است.*
