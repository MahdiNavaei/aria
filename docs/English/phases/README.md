---
title: "ARIA Project Phases — Project Phasing"
version: v2
date: "2026-02-04"
---

# 🚀 ARIA Project Phasing

This folder contains complete phase reports for the ARIA project. Each phase is written in a separate file with detailed steps and Codex prompts.

**Phases 0–9:** MVP Core (Foundation to Testing)  
**Phases 10–14:** Safety, Vendor, Observability, Artifacts, Initial Tests  
**Phases 15–24:** UI Integration, Outcome, User Context, Matching, MCP/Plugins, CLI/Flags, Brain↔Hand Contract, Observability Completion, Component Tests, Final E2E

---

## 📋 Phase Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ARIA Project Phases Overview (0–24)                    │
├─────────────────────────────────────────────────────────────────────────────┤
│  MVP Core (0–9):                                                             │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
│  │  0   │→│  1   │→│  2   │→│  3   │→│  4   │→│  5   │→│  6   │→│  7   │→│  8   │→│  9   │
│  │Found.│  │Event │  │Mem0  │  │Brain │  │Eye  │  │Hand  │  │Job   │  │Learn │  │ UI  │  │Test │
│  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘
│                                                                              │
│  Extension & Completion (10–24):                                             │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐      │
│  │ 10   │→│ 11   │→│ 12   │→│ 13   │→│ 14   │→│ 15   │→│ 16   │→│ 17   │→...  │
│  │Safety │  │Vendor│  │Compl.│  │Obs.  │  │Artif.│  │UI Int│  │Outcome│  │User  │      │
│  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘      │
│  ... → │ 18   │→│ 19   │→│ 20   │→│ 21   │→│ 22   │→│ 23   │→│ 24   │              │
│        │Match │  │MCP   │  │CLI   │  │Brain↔│  │Obs.  │  │Comp. │  │E2E   │              │
│        │      │  │Plugin│  │Flags │  │Hand  │  │Compl.│  │Tests │  │Final │              │
│        └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Phase File List

### Core Phases (0–9)

| Phase | File | Title | Steps |
|-------|------|-------|-------|
| 0 | [phase-00-foundation.md](phase-00-foundation.md) | Foundation and Setup | 8 steps |
| 1 | [phase-01-events-data.md](phase-01-events-data.md) | Event Model and Data Infrastructure | 6 steps |
| 2 | [phase-02-memory.md](phase-02-memory.md) | Memory System (Mem0) | 5 steps |
| 3 | [phase-03-brain.md](phase-03-brain.md) | Brain (LangGraph Orchestration) | 7 steps |
| 4 | [phase-04-eye.md](phase-04-eye.md) | Eye (Perception with VLM) | 6 steps |
| 5 | [phase-05-hand.md](phase-05-hand.md) | Hand (Execution Adapters) | 8 steps |
| 6 | [phase-06-job-apply.md](phase-06-job-apply.md) | Job Apply Plugin | 7 steps |
| 7 | [phase-07-learning.md](phase-07-learning.md) | Learning Loop | 6 steps |
| 8 | [phase-08-ui.md](phase-08-ui.md) | User Interface and Dashboard | 6 steps |
| 9 | [phase-09-testing.md](phase-09-testing.md) | Testing and Final Integration | 5 steps |

### Completion Phases (10–24)

| Phase | File | Title |
|-------|------|-------|
| 10 | [phase-10-safety.md](phase-10-safety.md) | Safety and Guardrails |
| 11 | [phase-11-vendor-integrations.md](phase-11-vendor-integrations.md) | Vendor Integrations |
| 12 | [phase-12-completion.md](phase-12-completion.md) | Completion and Integration |
| 13 | [phase-13-observability.md](phase-13-observability.md) | Observability |
| 14 | [phase-14-artifacts.md](phase-14-artifacts.md) | Artifact Store and Learning |
| 15 | [phase-15-ui-integration.md](phase-15-ui-integration.md) | UI Integration and WebSocket |
| 16 | [phase-16-outcome-tracking.md](phase-16-outcome-tracking.md) | Outcome Tracking |
| 17 | [phase-17-user-context.md](phase-17-user-context.md) | User Context Management |
| 18 | [phase-18-matching.md](phase-18-matching.md) | Matching (3 Layers) |
| 19 | [phase-19-mcp-plugins-safeguards.md](phase-19-mcp-plugins-safeguards.md) | MCP, Plugins, Learning Safeguards |
| 20 | [phase-20-cli-deployment-flags.md](phase-20-cli-deployment-flags.md) | CLI, Deployment, Feature Flags |
| 21 | [phase-21-brain-hand-contract.md](phase-21-brain-hand-contract.md) | Brain↔Hand Contract and Core Schemas |
| 22 | [phase-22-observability-completion.md](phase-22-observability-completion.md) | Observability Completion |
| 23 | [phase-23-component-tests.md](phase-23-component-tests.md) | Component Tests |
| 24 | [phase-24-e2e-testing.md](phase-24-e2e-testing.md) | E2E Testing (Final Phase) |

---

## 🔗 Phase Dependencies

```
Phase 0 (Foundation)
    │
    ├──→ Phase 1 (Events/Data) ───→ Phase 7 (Learning)
    │         │
    │         └──→ Phase 8 (UI) ───→ Phase 15 (UI Integration)
    │
    ├──→ Phase 2 (Memory)
    │         │
    │         └──→ Phase 3 (Brain) ───→ Phase 6 (Job Apply)
    │                   │                   │
    │                   │                   └──→ Phase 16 (Outcome), 18 (Matching)
    │                   │
    │                   ├──→ Phase 4 (Eye)
    │                   │         │
    │                   │         └──→ Phase 5 (Hand) ───→ Phase 21 (Brain↔Hand Contract)
    │                   │
    │                   └──→ Phase 19 (MCP/Plugins), 20 (CLI/Flags)
    │
    ├──→ Phase 9 (Testing)
    ├──→ Phase 10 (Safety) ───→ Phase 13 (Observability) ───→ Phase 22 (Obs. Completion)
    ├──→ Phase 11 (Vendor) ───→ Phase 12 (Completion)
    ├──→ Phase 14 (Artifacts) ───→ Phase 19 (Learning Safeguards)
    ├──→ Phase 17 (User Context) ───→ Phase 18 (Matching)
    ├──→ Phase 23 (Component Tests) ───→ Phase 24 (E2E Final) [depends on all]
    └──→ Phase 21 (Brain↔Hand Contract)
```

---

## 🔧 General Prerequisites (Before Starting)

### Required Software

```bash
# Check installation
python --version    # Python 3.11+
docker --version    # Docker Desktop
git --version       # Git
ollama --version    # Ollama (for LLM)
```

### Ollama and Models (Already Available - Do Not Download!)

> 📖 **Complete Reference:** `Docs/llm-models.md`  
> **Model Path:** `E:\Programs\.ollama\models`

```bash
# ✅ Available models (no download needed):

# Brain:
# - qwen3-7b-instruct-q4_k_m.gguf        → Brain (reasoning)
# - aya-expanse-8b-model.safetensors     → Persian Chat 🆕
# - DeepSeek-R1-Distill-Llama-8B-Persian → Persian Reasoning

# Coder:
# - qwen2.5-coder-7b-instruct-q4_k_m.gguf → Coder

# Eye (Vision):
# - Qwen3-VL-4B-Thinking-Q4_K_M.gguf     → Eye
# - mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr → Persian OCR

# Embedding:
# - Tooka-SBERT-V2-Large.safetensors     → Embedding 🆕

# Voice/STT:
# - whisper-persian-v4-*.safetensors     → Persian STT (WER 8.73%) 🆕
# - Qwen2-Audio-7B-Instruct-Q4_K_M.gguf  → Audio 🆕

# Persian Chat:
# - gemma-3-4b-persian-v0-abliterated    → Persian Chat

# ⚙️ Register models in Ollama (before Phase 3):
cat > Modelfile.aria-brain << 'EOF'
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf
EOF
ollama create aria-brain -f Modelfile.aria-brain

# Similar for other models...
```

### Docker Services

```bash
# Start base services
docker compose up -d redpanda redis qdrant

# Check
docker compose ps
```

### Virtual Environment

```bash
# Create and activate
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# Initial installation
pip install -e ".[dev]"
```

---

## 🎯 How to Use This Phasing

### 1. Reading Each Phase
Each phase file includes:
- **Phase Goal**: What we build and why
- **Prerequisites**: Which phases must be completed
- **Steps**: Detailed list of tasks with descriptions
- **Codex Prompt**: Exact instruction for Codex

### 2. Executing Each Step
For each step:
1. Copy the Codex prompt
2. Give it to Codex
3. Review the result
4. Move to the next step

### 3. Clone vs Idea Projects
In each step, it's specified:
- 📦 **Clone**: Projects that should be forked/vendored
- 💡 **Idea**: Projects that are only patterns
- 📥 **pip install**: Packages that are only installed

---

## 📊 Summary of Projects Used

### Clone/Vendor (in `vendor/`)

| Project | Phase | Stars | Usage |
|---------|-------|-------|-------|
| **AIHawk** | 6 | 29k | LinkedIn job apply |
| **Skyvern** | 5 | 20k | Form filling with vision |
| **browser-use** | 5 | 77k | Browser automation |
| **OpenAdapt** | 7 | 1.5k | Desktop learn-by-demo |

### pip install

| Project | Phase | Stars | Usage |
|---------|-------|-------|-------|
| **LangGraph** | 3 | 24k | Brain orchestration |
| **Mem0** | 2 | 46k | Unified memory |
| **Crawl4AI** | 6 | 59k | Web crawling |
| **RPA Framework** | 5 | 1.5k | Desktop RPA libs |
| **MCP SDK** | 3 | 7k | Plugin protocol |

### Idea (Pattern Reference)

| Project | Phase | Stars | Idea For |
|---------|-------|-------|----------|
| **OpenClaw** | 3 | 142k | Skill architecture |
| **AutoGen** | 3 | 54k | HITL patterns |
| **Stagehand** | 5 | 20k | Self-healing UIRef |
| **LaVague** | 4 | 6k | World Model pattern |
| **n8n** | 3 | 140k | Workflow guardrails |
| **Magentic-UI** | 8 | — | HITL UI design |

---

## ⏱️ Workload Estimation (No Timeline)

### Core Phases (0–9)

| Phase | Complexity | File Count | Dependencies |
|-------|------------|------------|--------------|
| 0 | Low | ~15 | — |
| 1 | Medium | ~10 | 0 |
| 2 | Medium | ~8 | 0, 1 |
| 3 | High | ~12 | 0, 1, 2 |
| 4 | Medium | ~8 | 0, 3 |
| 5 | High | ~15 | 0, 1, 4 |
| 6 | High | ~12 | 0-5 |
| 7 | Medium | ~10 | 0, 1, 5 |
| 8 | Medium | ~12 | 0, 1, 7 |
| 9 | Low | ~20 | All |

### Completion Phases (10–24)

| Phase | Complexity | Main Focus |
|-------|------------|------------|
| 10 | High | Safety, PII, Rate Limit |
| 11 | High | Vendor (AIHawk, Skyvern, …) |
| 12 | Medium | Final integration |
| 13 | Medium | Prometheus, Tracing, Logs |
| 14 | Medium | Artifact Store, Learning |
| 15 | Medium | WebSocket, API Client, Shortcuts |
| 16 | Medium | Outcome Tracker, Email, Reports |
| 17 | High | User Context, Profile, Preferences |
| 18 | High | Matching 3 layers, Cover Letter |
| 19 | High | MCP, Cursor/Desktop Plugin, Safeguards |
| 20 | Medium | CLI, Feature Flags, A/B, Deployment |
| 21 | Critical | CapabilityCall, ExecutionResult, Idempotency |
| 22 | Medium | Alert Rules, Grafana, Event Validation |
| 23 | High | Unit/Integration Tests (350+) |
| 24 | Critical | E2E, Golden Traces, Performance |

---

## 📚 Related Documentation

- [references-and-tools.md](../references-and-tools.md) — Reference projects
- [architecture.md](../architecture.md) — Overall architecture
- [project-structure.md](../project-structure.md) — Folder structure
- [data-infrastructure.md](../data-infrastructure.md) — Kafka/Redis
- [ui-design.md](../ui-design.md) — UI design
- [reports/README.md](reports/README.md) — Progress reports and phase completion

---

## 📌 Notes on Phases 15–24

- **15 (UI Integration):** WebSocket, API Client, Keyboard Shortcuts.
- **16 (Outcome):** ApplicationOutcome, Tracker, EmailParser, Reports.
- **17 (User Context):** UserProfile, ProfileBuilder, PreferenceLearner, FeedbackCollector.
- **18 (Matching):** HardFilters, OverlapScorer, LLMJustifier, JobMatcher, CoverLetter.
- **19 (MCP/Plugins):** ARIAMCPClient, CursorPlugin, DesktopPlugin, TaskRouter, Confidence Decay, Rollback, Anti-Poison.
- **20 (CLI/Flags):** `aria` commands, FeatureFlagManager, A/B Testing, Deployment Scripts.
- **21 (Brain↔Hand):** CapabilityCall, ExecutionResult, REST `/api/hand/execute`, Idempotency.
- **22 (Obs. Completion):** Prometheus Alerts, Grafana Dashboards, Event Validator.
- **23 (Component Tests):** Fixtures, Factories, Unit/Integration (350+).
- **24 (E2E):** Full flows, Golden Traces, Performance, Locator Stability — **Final delivery phase.**
