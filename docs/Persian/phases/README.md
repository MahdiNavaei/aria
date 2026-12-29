---
title: "ARIA Project Phases — فازبندی پروژه"
version: v3
date: "2026-02-05"
---

# 🚀 فازبندی پروژه ARIA

این فولدر شامل گزارش‌های فازبندی کامل پروژه ARIA است. هر فاز در یک فایل جداگانه با گام‌های دقیق و پرامپت‌های Codex نوشته شده.

**فازها ۰–۱۰:** هستهٔ MVP (Foundation تا Safety) ✅ **تکمیل شده**  
**فازها ۱۱–۱۴:** Vendor، Core Completion، Observability، Artifacts  
**فازها ۱۵–۲۰:** 🆕 **Trust Envelope, ETAC, Why NOT, Replay, Failure Taxonomy, Teacher Feedback**  
**فازها ۲۱–۲۳:** 🆕 **Governance** (Failure Ownership، Knowledge Decay، Data Governance)  
**فازها ۲۴–۳۵:** 🆕 **UI Design Spec**، UI Integration، Outcome، Context، Matching، MCP، CLI، Contracts، CI Governance، Tests

---

## 📋 نمای کلی فازها (v3 - بازسازی شده)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     ARIA Project Phases Overview (0–35)                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  MVP Core (0–10): ✅ تکمیل شده                                               │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐    │
│  │  0   │→│  1   │→│  2   │→│  3   │→│  4   │→│  5   │→│  6   │→│  7   │→   │
│  │Found.│ │Event │ │Mem0  │ │Brain │ │Eye   │ │Hand  │ │Job   │ │Learn │    │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘    │
│  → │  8   │→│  9   │→│ 10   │                                                │
│    │ UI   │ │Test  │ │Safety│                                                │
│    └──────┘ └──────┘ └──────┘                                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  Foundation & Infrastructure (11–14):                                        │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                                         │
│  │ 11   │→│ 12   │→│ 13   │→│ 14   │                                         │
│  │Vendor│ │Core+ │ │Obs+  │ │Artif+│                                         │
│  │      │ │EvBus │ │Ltncy │ │Schema│                                         │
│  └──────┘ └──────┘ └──────┘ └──────┘                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  🆕 Critical Path - معماری جدید (15–20):                                     │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                       │
│  │ 15   │→│ 16   │→│ 17   │→│ 18   │→│ 19   │→│ 20   │                       │
│  │Trust │ │ETAC  │ │WhyNOT│ │Replay│ │Fail  │ │Teachr│                       │
│  │Envlp │ │Route │ │Inspct│ │Cntrf │ │Taxon │ │Feedbk│                       │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                       │
├─────────────────────────────────────────────────────────────────────────────┤
│  Governance (21–23):                                                          │
│  ┌──────┐ ┌──────┐ ┌──────┐                                                  │
│  │ 21   │→│ 22   │→│ 23   │                                                  │
│  │Fail  │ │Know  │ │Data  │                                                  │
│  │Ownr  │ │Decay │ │Gov   │                                                  │
│  └──────┘ └──────┘ └──────┘                                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  Integration & Completion (24–35):                                            │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐                              │
│  │ 24   │→│ 25   │→│ 26   │→│ 27   │→│ 28   │→                             │
│  │UI    │ │UI+   │ │Outcm │ │User  │ │Match │                              │
│  │Design│ │Cntrc │ │Track │ │Contx │ │3Layr │                              │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘                              │
│  → │ 29   │→│ 30   │→│ 31   │→│ 32   │→│ 33   │→│ 34   │→│ 35   │          │
│    │MCP+ │ │CLI  │ │Brain+│ │Obs   │ │CI    │ │Comp  │ │E2E   │          │
│    │Guard│ │Dploy│ │WinRel│ │Compl │ │Gov   │ │Tests │ │Final │          │
│    └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 🔑 فازهای کلیدی جدید (Critical Path)

| فاز | نام | هدف |
|-----|-----|-----|
| **15** | Trust Envelope | سیستم خودتنظیم اعتماد - محافظت از overconfidence |
| **16** | ETAC | تنها نقطه انتخاب ابزار - deterministic و LLM-free |
| **17** | Why NOT? Inspector | توضیح ساخت‌یافته چرا کاری انجام نشد |
| **18** | Deterministic Replay | اجرای مجدد دقیق و what-if scenarios |
| **19** | Failure Taxonomy | طبقه‌بندی و گروه‌بندی خودکار خطاها |
| **20** | Teacher Feedback | یادگیری پیشرفته با LLM معلم |

---

## 📁 لیست فایل‌های فاز

### فازهای هسته (۰–۹)

| فاز | فایل | عنوان | تعداد گام |
|-----|------|-------|----------|
| 0 | [phase-00-foundation.md](phase-00-foundation.md) | زیرساخت و Setup | 8 گام |
| 1 | [phase-01-events-data.md](phase-01-events-data.md) | Event Model و Data Infrastructure | 6 گام |
| 2 | [phase-02-memory.md](phase-02-memory.md) | سیستم حافظه (Mem0) | 5 گام |
| 3 | [phase-03-brain.md](phase-03-brain.md) | مغز (LangGraph Orchestration) | 7 گام |
| 4 | [phase-04-eye.md](phase-04-eye.md) | چشم (Perception با VLM) | 6 گام |
| 5 | [phase-05-hand.md](phase-05-hand.md) | دست (Execution Adapters) | 8 گام |
| 6 | [phase-06-job-apply.md](phase-06-job-apply.md) | پلاگین Job Apply | 7 گام |
| 7 | [phase-07-learning.md](phase-07-learning.md) | Learning Loop | 6 گام |
| 8 | [phase-08-ui.md](phase-08-ui.md) | رابط کاربری و Dashboard | 6 گام |
| 9 | [phase-09-testing.md](phase-09-testing.md) | تست و یکپارچه‌سازی نهایی | 5 گام |

### فازهای زیرساخت (۱۰–۱۴)

| فاز | فایل | عنوان | وضعیت |
|-----|------|-------|-------|
| 10 | [phase-10-safety.md](phase-10-safety.md) | Safety و Guardrails | ✅ |
| 11 | [phase-11-vendor-integrations.md](phase-11-vendor-integrations.md) | Vendor Integrations | 📝 |
| 12 | [phase-12-completion.md](phase-12-completion.md) | Core Completion + **Event Bus** + 🆕 **Graceful Degradation** + 🆕 **Self-Healing** + 🆕 **Checkpointing** + 🆕 **Offline Queue** + 🆕 **Watchdog** + 🆕 **Memory Leak** + 🆕 **GPU OOM** | 📝 |
| 13 | [phase-13-observability.md](phase-13-observability.md) | Observability + **Latency Budget** + **Windows Signals** | 📝 |
| 14 | [phase-14-artifacts.md](phase-14-artifacts.md) | Artifacts + **Replay/Failure Schemas** | 📝 |

### 🆕 فازهای معماری جدید (۱۵–۲۰) — Critical Path

| فاز | فایل | عنوان | وضعیت |
|-----|------|-------|-------|
| 15 | [phase-15-trust-envelope.md](phase-15-trust-envelope.md) | 🆕 **Trust Envelope** (Runtime Confidence) | 🆕 |
| 16 | [phase-16-etac.md](phase-16-etac.md) | 🆕 **ETAC** (Tool Routing & Activation) | 🆕 |
| 17 | [phase-17-why-not-inspector.md](phase-17-why-not-inspector.md) | 🆕 **Why NOT? Inspector** | 🆕 |
| 18 | [phase-18-deterministic-replay.md](phase-18-deterministic-replay.md) | 🆕 **Deterministic Replay & Counterfactual** | 🆕 |
| 19 | [phase-19-failure-taxonomy.md](phase-19-failure-taxonomy.md) | 🆕 **Failure Taxonomy & Auto-Clustering** | 🆕 |
| 20 | [phase-20-teacher-feedback.md](phase-20-teacher-feedback.md) | 🆕 **Teacher Feedback System** | 🆕 |

### 🆕 فازهای Governance (۲۱–۲۳)

| فاز | فایل | عنوان | وضعیت |
|-----|------|-------|-------|
| 21 | [phase-21-failure-ownership.md](phase-21-failure-ownership.md) | 🆕 **Failure Ownership Model** | 📝 |
| 22 | [phase-22-knowledge-decay-forgetting.md](phase-22-knowledge-decay-forgetting.md) | 🆕 **Knowledge Decay & Forgetting** | 📝 |
| 23 | [phase-23-data-governance-compliance.md](phase-23-data-governance-compliance.md) | 🆕 **Data Governance & Compliance** | 📝 |

### فاز اضافی: بازطراحی UI

| فاز | فایل | عنوان | وضعیت |
|-----|------|-------|-------|
| Extra-01 | [phase-extra-01-react-ui-redesign.md](phase-extra-01-react-ui-redesign.md) | **React/Next.js UI Redesign** — Design Specification کامل | 📝 |

### فازهای یکپارچه‌سازی (۲۴–۳۵)

| فاز | فایل | عنوان | وضعیت |
|-----|------|-------|-------|
| 24 | [phase-24-ui-design-spec.md](phase-24-ui-design-spec.md) | 🆕 **UI Design Spec** + **Architecture RFC** + **Figma Instructions** + **UI Contract v1.0** | 📝 |
| 25 | [phase-25-ui-integration.md](phase-25-ui-integration.md) | UI + **Interaction Contract** + **State Ownership** + 🆕 **Onboarding** + 🆕 **Trust Calibration** | 📝 |
| 26 | [phase-26-outcome-tracking.md](phase-26-outcome-tracking.md) | Outcome Tracking + 🆕 **BI & ROI** + 🆕 **Taxonomy** + 🆕 **Narratives** + 🆕 **Success Prediction** + 🆕 **Salary Insights** | 📝 |
| 27 | [phase-27-user-context.md](phase-27-user-context.md) | User Context Management | 📝 |
| 28 | [phase-28-matching.md](phase-28-matching.md) | Matching (۳ لایه) | 📝 |
| 29 | [phase-29-mcp-plugins-learning-guardrails.md](phase-29-mcp-plugins-learning-guardrails.md) | MCP/Plugins + **Learning Guardrails** | 📝 |
| 30 | [phase-30-cli-deployment-flags.md](phase-30-cli-deployment-flags.md) | CLI، Deployment + 🆕 **Security** + 🆕 **Encryption** + 🆕 **JWT Auth** + 🆕 **Model Lifecycle** + 🆕 **Hot-Swap** | 📝 |
| 31 | [phase-31-brain-hand-contract.md](phase-31-brain-hand-contract.md) | Brain↔Hand + **Windows Reliability** | 📝 |
| 32 | [phase-32-observability-completion.md](phase-32-observability-completion.md) | Observability Completion | 📝 |
| 33 | [phase-33-ci-governance-enforcement.md](phase-33-ci-governance-enforcement.md) | 🆕 **CI & Governance Enforcement** | 📝 |
| 34 | [phase-34-golden-traces-testing.md](phase-34-golden-traces-testing.md) | 🆕 **Golden Traces** & Regression Testing | 📝 |
| 35 | [phase-35-e2e-prr.md](phase-35-e2e-prr.md) | 🆕 **E2E Testing & PRR** (فاز نهایی) | 📝 |

> **راهنما:** ✅ = تکمیل شده، 📝 = در انتظار، 🆕 = فاز جدید

---

## 🔗 وابستگی‌های بین فازها (v3)

```
Phase 0 (Foundation)
    │
    ├──→ Phase 1 (Events/Data) ───→ Phase 7 (Learning)
    │         │                              │
    │         │                              └──→ Phase 14 (Artifacts + Replay Schemas)
    │         │                                         │
    │         │                                         └──→ Phase 15 (Trust Envelope) 🆕
    │         │                                                      │
    │         │                                                      └──→ Phase 16 (ETAC) 🆕
    │         │                                                               │
    │         │                                                               └──→ Phase 17 (Why NOT?) 🆕
    │         │                                                                        │
    │         │                                                                        └──→ Phase 18 (Replay) 🆕
    │         │                                                                                 │
    │         │                                                                                 └──→ Phase 19 (Failure Taxonomy) 🆕
    │         │                                                                                          │
    │         │                                                                                          └──→ Phase 20 (Teacher Feedback) 🆕
    │         │
    │         └──→ Phase 8 (UI) ───→ Phase 21 (Failure Ownership) ───→ Phase 22 (Knowledge Decay) ───→ Phase 23 (Data Governance) ───→ Phase 24 (UI Design Spec) ───→ Phase 25 (UI Integration)
    │
    ├──→ Phase 2 (Memory)
    │         │
    │         └──→ Phase 3 (Brain) ───→ Phase 6 (Job Apply)
    │                   │                   │
    │                   │                   └──→ Phase 26 (Outcome), Phase 28 (Matching)
    │                   │
    │                   ├──→ Phase 4 (Eye)
    │                   │         │
    │                   │         └──→ Phase 5 (Hand) ───→ Phase 31 (Brain↔Hand + Windows Reliability)
    │                   │
    │                   └──→ Phase 29 (MCP/Plugins + Guardrails), Phase 30 (CLI/Flags)
    │
    ├──→ Phase 9 (Testing) ───→ Phase 32 (Observability) ───→ Phase 33 (CI Governance) ───→ Phase 34 (Golden Traces) ───→ Phase 35 (E2E) [Final]
    │
    ├──→ Phase 10 (Safety) ───→ Phase 13 (Observability + Latency Budget)
    │                                      │
    │                                      └──→ Phase 32 (Observability Completion)
    │
    ├──→ Phase 11 (Vendor) ───→ Phase 12 (Completion + Event Bus)
    │
    └──→ Phase 27 (User Context) ───→ Phase 28 (Matching)
```

### 📌 مسیر بحرانی (Critical Path) — فازهای ۱۵–۲۰

```
Phase 14 (Artifacts + Schemas)
    └──→ Phase 15 (Trust Envelope)
              └──→ Phase 16 (ETAC - Tool Routing)
                        └──→ Phase 17 (Why NOT? Inspector)
                                  └──→ Phase 18 (Deterministic Replay)
                                            └──→ Phase 19 (Failure Taxonomy)
                                                      └──→ Phase 20 (Teacher Feedback)
```

> **توجه:** فازهای ۱۵–۲۰ به‌ترتیب وابسته هستند و نمی‌توانند موازی اجرا شوند.

---

## 🔧 پیش‌نیازهای کلی (قبل از شروع)

### نرم‌افزارهای مورد نیاز

```bash
# بررسی نصب بودن
python --version    # Python 3.11+
docker --version    # Docker Desktop
git --version       # Git
ollama --version    # Ollama (برای LLM)
```

### Ollama و مدل‌ها (موجود هستند - دانلود نکنید!)

> 📖 **مرجع کامل:** `Docs/llm-models.md`  
> **مسیر مدل‌ها:** `E:\Programs\.ollama\models`

```bash
# ✅ مدل‌های موجود (نیاز به دانلود ندارند):

# Brain:
# - qwen3-7b-instruct-q4_k_m.gguf        → Brain (reasoning)
# - aya-expanse-8b-model.safetensors     → فارسی Chat 🆕
# - DeepSeek-R1-Distill-Llama-8B-Persian → فارسی Reasoning

# Coder:
# - qwen2.5-coder-7b-instruct-q4_k_m.gguf → Coder

# Eye (Vision):
# - Qwen3-VL-4B-Thinking-Q4_K_M.gguf     → Eye
# - mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr → OCR فارسی

# Embedding:
# - Tooka-SBERT-V2-Large.safetensors     → Embedding 🆕

# Voice/STT:
# - whisper-persian-v4-*.safetensors     → STT فارسی (WER 8.73%) 🆕
# - Qwen2-Audio-7B-Instruct-Q4_K_M.gguf  → Audio 🆕

# Persian Chat:
# - gemma-3-4b-persian-v0-abliterated    → فارسی Chat

# ⚙️ ثبت مدل‌ها در Ollama (قبل از فاز ۳):
cat > Modelfile.aria-brain << 'EOF'
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf
EOF
ollama create aria-brain -f Modelfile.aria-brain

# مشابه برای سایر مدل‌ها...
```

### Docker Services

```bash
# شروع سرویس‌های پایه
docker compose up -d redpanda redis qdrant

# بررسی
docker compose ps
```

### Virtual Environment

```bash
# ایجاد و فعال‌سازی
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# نصب اولیه
pip install -e ".[dev]"
```

---

## 🎯 نحوهٔ استفاده از این فازبندی

### ۱. خواندن هر فاز
هر فایل فاز شامل:
- **هدف فاز**: چه چیزی می‌سازیم و چرا
- **پیش‌نیازها**: چه فازهایی باید تمام شده باشند
- **گام‌ها**: لیست دقیق کارها با توضیحات
- **پرامپت Codex**: دستور دقیق برای Codex

### ۲. اجرای هر گام
برای هر گام:
1. پرامپت Codex را کپی کنید
2. به Codex بدهید
3. نتیجه را review کنید
4. به گام بعدی بروید

### ۳. پروژه‌های Clone vs Idea
در هر گام مشخص شده:
- 📦 **Clone**: پروژه‌هایی که باید fork/vendor شوند
- 💡 **Idea**: پروژه‌هایی که فقط الگو هستند
- 📥 **pip install**: پکیج‌هایی که فقط install می‌شوند

---

## 📊 خلاصهٔ پروژه‌های مورد استفاده

### Clone/Vendor (در `vendor/`)

| پروژه | فاز | Stars | کاربرد |
|-------|-----|-------|--------|
| **AIHawk** | 6 | 29k | LinkedIn job apply |
| **Skyvern** | 5 | 20k | Form filling با vision |
| **browser-use** | 5 | 77k | Browser automation |
| **OpenAdapt** | 7 | 1.5k | Desktop learn-by-demo |

### pip install

| پروژه | فاز | Stars | کاربرد |
|-------|-----|-------|--------|
| **LangGraph** | 3 | 24k | Brain orchestration |
| **Mem0** | 2 | 46k | Unified memory |
| **Crawl4AI** | 6 | 59k | Web crawling |
| **RPA Framework** | 5 | 1.5k | Desktop RPA libs |
| **MCP SDK** | 3 | 7k | Plugin protocol |

### Idea (الگوبرداری)

| پروژه | فاز | Stars | ایده برای |
|-------|-----|-------|----------|
| **OpenClaw** | 3 | 142k | Skill architecture |
| **AutoGen** | 3 | 54k | HITL patterns |
| **Stagehand** | 5 | 20k | Self-healing UIRef |
| **LaVague** | 4 | 6k | World Model pattern |
| **n8n** | 3 | 140k | Workflow guardrails |
| **Magentic-UI** | 8 | — | HITL UI design |

---

## ⏱️ تخمین حجم کار (بدون timeline)

### فازهای هسته (۰–۹)

| فاز | پیچیدگی | تعداد فایل | وابستگی‌ها |
|-----|---------|-----------|-----------|
| 0 | کم | ~15 | — |
| 1 | متوسط | ~10 | 0 |
| 2 | متوسط | ~8 | 0, 1 |
| 3 | زیاد | ~12 | 0, 1, 2 |
| 4 | متوسط | ~8 | 0, 3 |
| 5 | زیاد | ~15 | 0, 1, 4 |
| 6 | زیاد | ~12 | 0-5 |
| 7 | متوسط | ~10 | 0, 1, 5 |
| 8 | متوسط | ~12 | 0, 1, 7 |
| 9 | کم | ~20 | همه |

### فازهای تکمیلی (۱۰–۲۴)

| فاز | پیچیدگی | محور اصلی |
|-----|---------|-----------|
| 10 | زیاد | Safety، PII، Rate Limit |
| 11 | زیاد | Vendor (AIHawk، Skyvern، …) |
| 12 | متوسط | یکپارچه‌سازی نهایی |
| 13 | متوسط | Prometheus، Tracing، Logs |
| 14 | متوسط | Artifact Store، Learning |
| 15 | متوسط | WebSocket، API Client، Shortcuts |
| 16 | متوسط | Outcome Tracker، Email، Reports |
| 17 | زیاد | User Context، Profile، Preferences |
| 18 | زیاد | Matching ۳ لایه، Cover Letter |
| 19 | زیاد | MCP، Cursor/Desktop Plugin، Safeguards |
| 20 | متوسط | CLI، Feature Flags، A/B، Deployment |
| 21 | بحرانی | CapabilityCall، ExecutionResult، Idempotency |
| 22 | متوسط | Alert Rules، Grafana، Event Validation |
| 23 | زیاد | Unit/Integration Tests (۳۵۰+) |
| 24 | بحرانی | E2E، Golden Traces، Performance |

---

## 📚 مستندات مرتبط

- [references-and-tools.md](../references-and-tools.md) — پروژه‌های مرجع
- [architecture.md](../architecture.md) — معماری کلی
- [project-structure.md](../project-structure.md) — ساختار فولدرها
- [data-infrastructure.md](../data-infrastructure.md) — Kafka/Redis
- [ui-design.md](../ui-design.md) — طراحی UI
- [reports/README.md](reports/README.md) — گزارش‌های پیشرفت و تکمیل فازها

---

## 📌 نکات فازهای ۱۵–۳۵

### 🆕 فازهای معماری جدید (۱۵–۲۰)
- **۱۵ (Trust Envelope):** TrustLevel، ExecutionConstraints، LearningConstraints، TrustSignal.
- **۱۶ (ETAC):** Intent، RoutingDecision، ToolActivationRecord، LLM-free routing.
- **۱۷ (Why NOT?):** WhyNotResponse، NotReason، Suggestion، auditable explanations.
- **۱۸ (Deterministic Replay):** ReplayEngine، ReplayMocker، Counterfactual scenarios.
- **۱۹ (Failure Taxonomy):** FailureClassifier، FailureClusterer، PatternDetector.
- **۲۰ (Teacher Feedback):** TeacherFeedback Contract، PromotionRules، LearningDecision.

### 🆕 فازهای Governance (۲۱–۲۳)
- **۲۱ (Failure Ownership):** OwnershipLayer، OwnershipRecord، RecoveryStrategy، FailureMessenger.
- **۲۲ (Knowledge Decay):** DecayEngine، QuarantineManager، ForgettingEngine، RelearningGate.
- **۲۳ (Data Governance):** RetentionManager، DeletionEngine، ComplianceMapper، UserDataControls.

### فازهای یکپارچه‌سازی (۲۴–۳۵)
- **۲۴ (UI Design Spec):** 🆕 **UI Design Spec** + **Architecture RFC** + **Figma Instructions** + **UI Contract v1.0** + 🆕 **Confidence Visualization**.
- **۲۵ (UI Integration):** UIContractValidator، UIStateKeys، WebSocket + 🆕 **OnboardingManager، First-Run Flow** + 🆕 **TrustCalibrationManager، Trust Erosion/Repair** + 🆕 **Data Transparency UI**.
- **۲۶ (Outcome):** ApplicationOutcome، OutcomeTracker، EmailParser، Reports + 🆕 **BIAnalytics، FunnelMetrics، ROIMetrics، Insights** + 🆕 **OutcomeTaxonomy، ValueNarratives**.
- **۲۷ (User Context):** UserProfile، ProfileBuilder، PreferenceLearner، FeedbackCollector.
- **۲۸ (Matching):** HardFilters، OverlapScorer، LLMJustifier، JobMatcher، CoverLetter.
- **۲۹ (MCP/Guardrails):** LearningGuardrails (Trust-integrated)، ConfidenceDecay، MultiTraceValidation.
- **۳۰ (CLI/Flags):** CLI، Deployment + 🆕 **SecretManager، PromptInjectionDetector، SecurityAuditLog** + 🆕 **Secrets Management Specification** + 🆕 **ModelRegistry، ModelDeployer، DriftDetector** + 🆕 **Hot-Swap، Skill-Model Compatibility**.
- **۳۱ (Brain↔Hand):** CapabilityCall، WindowsReliabilityGuard، UIRefResolver.
- **۳۲ (Obs. Completion):** Prometheus Alerts، Grafana Dashboards، Event Validator.
- **۳۳ (CI Governance):** 🆕 **CI Integration Plan**، Governance Tests، Static Analysis، Release Gate.
- **۳۴ (Golden Traces):** GoldenTrace، GoldenTraceRunner، RegressionReport، CI integration.
- **۳۵ (E2E & PRR):** E2ETestRunner، PRRChecklist، PRRRunner — **فاز نهایی تحویل.**

### 🆕 بخش‌های جدید اضافه‌شده

| فاز | بخش جدید | کامپوننت‌های اصلی |
|-----|----------|------------------|
| 12 | Graceful Degradation | CircuitBreaker، FallbackRegistry، CircuitState |
| 12 | Self-Healing | HealthMonitor، RecoveryPlan، Health Checks |
| 12 | State Checkpointing | StateCheckpoint، CheckpointManager، Multi-tier Storage |
| 12 | Offline Queue | OfflineQueue، ConnectivityMonitor، Auto-Resume |
| 12 | **Watchdog Process** 🆕 | WatchdogDaemon، HeartbeatSender، ProcessSupervisor |
| 12 | **Memory Leak Detection** 🆕 | MemoryMonitor، LeakDetector، MemorySnapshot |
| 12 | **GPU OOM Recovery** 🆕 | GPUMonitor، VRAMManager، OOMHandler |
| 21 | User Onboarding | OnboardingManager، OnboardingStep، First-Run Flow |
| 21 | Trust Calibration | TrustCalibrationManager، TrustLevel، Trust Erosion/Repair |
| 22 | BI & ROI | BIAnalytics، FunnelMetrics، ROIMetrics، Insights |
| 22 | Outcome Taxonomy | OutcomeLevel، AttributionChain، Impact Tracking |
| 22 | Value Narratives | NarrativeGenerator، Actionable Insights |
| 22 | **Success Prediction** 🆕 | SuccessPredictionModel، PredictionFeatures، ML/Rules |
| 22 | **Market Salary Data** 🆕 | SalaryService، LocalSalaryProvider، SalaryInsight |
| 26 | Security Hardening | SecretManager، PromptInjectionDetector، SecurityAuditLog |
| 26 | **Encryption at Rest** 🆕 | EncryptionService، KeyManager، EncryptedBlob |
| 26 | **JWT Authentication** 🆕 | TokenService، JWTClaims، AuthMiddleware |
| 26 | Model Lifecycle | ModelRegistry، ModelDeployer، DriftDetector |
| 26 | Hot-Swap Model Loading | ModelHotSwapManager، ModelSlot، Atomic Swap |
| 26 | Skill-Model Compatibility | CompatibilityMatrix، SkillValidator، Cross-Model Validation |
