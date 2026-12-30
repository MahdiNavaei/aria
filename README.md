<div align="center">

# ARIA

### Adaptive Reasoning & Intelligent Automation

<img src="docs/English/phases/aria-agent-overview.png" alt="ARIA Agent Overview" width="800"/>

*A local-first agent framework with authenticated task controls, review gates, and experimental automation components*

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)](LICENSE)
[![Release preview](https://img.shields.io/badge/release-preview%20gates%20pending-orange?style=for-the-badge)](docs/English/release-readiness.md)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000?style=for-the-badge)](https://github.com/astral-sh/ruff)

[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-blue?style=flat-square)](https://github.com/langchain-ai/langgraph)
[![Kafka](https://img.shields.io/badge/Kafka-Event%20Sourcing-231F20?style=flat-square&logo=apachekafka)](https://kafka.apache.org/)
[![Redis](https://img.shields.io/badge/Redis-State%20Store-DC382D?style=flat-square&logo=redis)](https://redis.io/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector%20DB-24B47E?style=flat-square)](https://qdrant.tech/)

</div>

---

## Overview

**ARIA** is a modular, event-sourced AI agent framework designed for complex automation tasks that require visual perception, intelligent planning, and safe execution with human oversight. Built with a cognitive architecture inspired by human cognition (Brain/Eye/Hand/Memory), ARIA can observe, reason, plan, and act autonomously while maintaining safety through human-in-the-loop checkpoints.

The job workflow supports search, extraction, matching, and reviewable application drafts. Third-party application submission is currently blocked; approving a draft records review only and does not submit a form.

### Key Differentiators

- **Cognitive Architecture**: Modular Brain (planning), Eye (perception), Hand (execution), Memory (context) design
- **Event Sourcing**: Event history and trace replay components via Kafka/Redpanda
- **Human-in-the-Loop**: Request-bound review gates are available for selected flows; external application submission remains blocked.
- **Learning**: Skill and policy learning components exist; promotion quality and end-to-end safety gates require current evidence.
- **Vision**: Screenshot and VLM components are implemented, with limited real CPU model/scene evidence; broad visual grounding and headed desktop behavior remain unverified.

---

## Architecture

<div align="center">

<img src="docs/English/phases/aria-architecture.png" alt="ARIA Cognitive Architecture" width="600"/>

*Cognitive Architecture: Brain, Eye, Hand, Memory, and Learning components*

</div>

### System Components

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              ARIA Core                                   │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────────────────┐  │
│   │  Brain  │◄──►│   Eye   │◄──►│  Hand   │◄──►│   Memory Manager    │  │
│   │ Planner │    │ VLM/OCR │    │ Actions │    │ Working/Episodic/   │  │
│   │Executor │    │ UIRef   │    │ Browser │    │ Semantic            │  │
│   │Observer │    │Screenshot│   │ Desktop │    └─────────────────────┘  │
│   │  HITL   │    └─────────┘    │   ML    │                             │
│   └─────────┘                   └─────────┘                             │
│        │                             │                                   │
│        ▼                             ▼                                   │
│   ┌─────────────────────────────────────────────────────────────────┐   │
│   │                    Event Bus (Kafka/Redpanda)                    │   │
│   └─────────────────────────────────────────────────────────────────┘   │
│        │                             │                                   │
│        ▼                             ▼                                   │
│   ┌──────────────┐           ┌──────────────┐                           │
│   │ State Store  │           │ Vector Store │                           │
│   │   (Redis)    │           │   (Qdrant)   │                           │
│   └──────────────┘           └──────────────┘                           │
│                                                                          │
├─────────────────────────────────────────────────────────────────────────┤
│                           Plugins & Adapters                             │
├─────────────────────────────────────────────────────────────────────────┤
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐            │
│   │  Job Apply     │  │  Browser-Use   │  │   OpenAdapt    │            │
│   │  (LinkedIn,    │  │  (Playwright)  │  │  (Recording)   │            │
│   │   Indeed)      │  │                │  │                │            │
│   └────────────────┘  └────────────────┘  └────────────────┘            │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Features

### Core Capabilities

| Component | Description |
|-----------|-------------|
| **Brain** | LangGraph-based orchestration with Planner, Executor, Observer, and HITL nodes |
| **Eye** | VLM-powered perception with screenshot capture, element detection, and OCR |
| **Hand** | Browser and deterministic ML execution in authenticated API task scopes; local desktop/IDE adapters require an unscoped CLI runtime until dedicated user isolation is verified |
| **Memory** | Three-tier memory: Working (Redis), Episodic (Mem0), Semantic (Qdrant vectors) |

### Additional capabilities (release gates pending)

- **Event Sourcing**: Kafka/Redis-backed event and replay components; configured fixtures verified, production acceptance pending
- **Human-in-the-Loop**: Configurable safety gates for sensitive operations
- **Learning Loop**: Skill extraction and policy-learning components with quarantine and review gates; live production promotion remains unverified
- **Persian Language Support**: Local Persian embeddings and one real CPU speech-transcription fixture verified; representative WER and GPU tests remain pending
- **Real-time UI**: Next.js dashboard with live activity and HITL workflows
- **REST API & WebSocket**: Full programmatic control and real-time updates

### Job Preparation

- Search, extraction, matching, and cover-letter generation are available subject to configured integrations.
- Authenticated users can create a persisted draft preview and approve or reject its exact fingerprint.
- Approval records review only. Third-party submission remains blocked because a safe task-bound executor is not wired.

---

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- 8GB+ RAM recommended
- **LLM Models**: See [MODELS.md](MODELS.md) for download instructions

### Installation

```bash
# Clone the repository
git clone https://github.com/mahdinavaei/aria.git
cd aria

# Create virtual environment
python -m venv .venv

# Activate (Linux/macOS)
source .venv/bin/activate

# Activate (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -e ".[dev]"
# For a headed desktop/RPA workstation only:
# pip install -e ".[dev,desktop]"
# Legacy Streamlit interface without development tools (optional):
# pip install -e ".[legacy-ui]"

# Copy environment configuration
cp .env.example .env

# Download LLM models (required)
# See MODELS.md for detailed instructions
python scripts/download_models.py --models core

# Explicitly provision local Mem0 assets before running (network setup step)
python -m spacy download en_core_web_sm
hf download PartAI/Tooka-SBERT-V2-Large --revision b59682efa961122cc0e4408296d5852870c82eae
# Set memory.mem0.embedder.config.model_name in config/memory.yaml to the returned snapshot path.

# Start infrastructure services
docker compose up -d

# Verify services are healthy
docker compose ps
```

> **⚠️ Important**: LLM model files are **not included** in this repository. You must download them separately. See [MODELS.md](MODELS.md) for complete setup instructions.
>
> **⚠️ Important**: Third-party clones under `vendor/` are **not stored in git** either. Only ARIA's own packages (`vendor/*/aria_extensions/`) are tracked. Fetch the upstream clones locally before building Docker images or using the vendor integrations:
>
> ```bash
> bash scripts/vendor-clone.sh
> ```

### Running the Application

```bash
# Start the API server
uvicorn aria.api.main:app --host 0.0.0.0 --port 8000

# In another terminal, start the React UI
cd frontend
npm install
npm run dev
```

Access the dashboard at `http://localhost:3000`

---

## Model Setup

**⚠️ Important**: LLM model files are **not included** in this repository due to their large size. You must download them separately before running ARIA.

### Quick Setup

```bash
# Option 1: Use the automated download script (recommended)
pip install huggingface-hub
python scripts/download_models.py --models core

# Option 2: Download manually using Ollama
ollama pull qwen2.5:7b

# Option 3: Download from HuggingFace (see MODELS.md for links)
```

### Detailed Instructions

For complete model setup instructions, including:
- Required vs optional models
- Download links and methods
- Configuration and verification
- Troubleshooting

👉 **See [MODELS.md](MODELS.md)** for the complete guide.

---

## Project Structure

```
aria/
├── src/aria/
│   ├── adapters/          # External service adapters
│   │   ├── kafka/         # Event bus (Redpanda/Kafka)
│   │   ├── redis/         # State store
│   │   ├── browser/       # Playwright automation
│   │   ├── desktop/       # PyAutoGUI automation
│   │   └── ml/            # ML inference adapter
│   ├── api/               # FastAPI REST & WebSocket
│   ├── config/            # Pydantic settings
│   ├── core/
│   │   ├── brain/         # LangGraph orchestration
│   │   ├── eye/           # VLM perception
│   │   ├── hand/          # Action execution
│   │   ├── memory/        # Unified memory manager
│   │   ├── learning/      # Skill & policy extraction
│   │   ├── llm/           # LLM client abstraction
│   │   └── voice/         # STT integration
│   ├── models/            # Pydantic models & events
│   ├── plugins/
│   │   └── job_apply/     # Job application plugin
│   └── utils/             # Logging, tracing utilities
├── frontend/              # Next.js React dashboard
├── config/                # YAML configuration files
├── tests/                 # Test suite (80 tests)
│   ├── unit/              # 49 unit tests
│   ├── integration/       # 28 integration tests
│   └── e2e/               # 3 end-to-end tests
├── vendor/                # Third-party clones (local only, see below)
│   ├── browser-use/       # Browser automation (aria_extensions tracked)
│   ├── skyvern/           # Form filling (aria_extensions tracked)
│   ├── aihawk/            # LinkedIn automation (aria_extensions tracked)
│   └── openadapt/         # Action recording (aria_extensions tracked)
├── docs/                  # Documentation (English / Persian / product / research)
│   ├── English/           # English docs, ADRs and phase specs
│   │   ├── phases/        # Development phase specs and diagrams
│   │   └── adr/           # Architecture decisions
│   └── Persian/           # Persian docs and QA reports
└── scripts/               # Setup, vendor cloning, CI helpers
```

---

## Configuration

ARIA uses a layered configuration system:

1. **YAML files** in `config/` (base settings)
2. **Environment variables** (overrides)
3. **`.env` file** (local development)

Key configuration files:

| File | Purpose |
|------|---------|
| `config/default.yaml` | Base configuration |
| `config/llm.yaml` | LLM provider settings (Ollama/OpenAI) |
| `config/memory.yaml` | Memory tiers and vector store |
| `config/eye.yaml` | VLM and screenshot settings |
| `config/hand.yaml` | Browser/desktop automation |
| `config/job_apply.yaml` | Job application plugin |

---

## Testing

<div align="center">

![ARIA Test Results](docs/English/phases/aria-test-results.png)

</div>

```bash
# Run all tests
pytest tests/ -v

# Run unit tests only (fast, no dependencies)
pytest tests/unit/ -v
# Result: 49 passed

# Run integration tests (requires Docker services)
docker compose up -d
pytest tests/integration/ -v
# Result: 28 passed, 1 skipped

# Run end-to-end tests
ARIA_RUN_E2E=1 pytest tests/e2e/ -v -m e2e
# Result: 3 passed

# Code quality checks
ruff check src/aria/
ruff check tests/
```

**Test status:** Historical counts above are not current verification. See [release readiness](docs/English/release-readiness.md) for checkpoint-specific evidence and open gates.

---

## Documentation

Comprehensive documentation is available in the `docs/` directory (English in
`docs/English/`, Persian in `docs/Persian/`):

- **[Architecture Overview](docs/English/architecture.md)** - System design and components
- **[Project Structure](docs/English/project-structure.md)** - Codebase organization
- **[Configuration Guide](docs/English/configuration.md)** - Settings and environment
- **[Event Model](docs/English/event-model.md)** - Event sourcing design
- **[Testing Strategy](docs/English/testing-strategy.md)** - Test approach and coverage

### Architecture Decision Records (ADRs)

- [ADR-001: Event Sourcing](docs/English/adr/ADR-001-event-sourcing.md)
- [ADR-006: HITL First-Class](docs/English/adr/ADR-006-hitl-first-class.md)
- [ADR-007: Vision Fallback](docs/English/adr/ADR-007-vision-fallback.md)

---

## Tech Stack

| Category | Technologies |
|----------|-------------|
| **Orchestration** | LangGraph, LangChain |
| **LLM** | Ollama (local), OpenAI (cloud) |
| **Vision** | Qwen-VL, custom VLM models |
| **Automation** | Playwright, PyAutoGUI, PyWinAuto |
| **Event Streaming** | Redpanda (Kafka-compatible) |
| **State Store** | Redis |
| **Vector DB** | Qdrant |
| **Memory** | Mem0 |
| **API** | FastAPI, WebSockets |
| **UI** | Next.js (React) |
| **Testing** | pytest, pytest-asyncio |
| **Code Quality** | Ruff, MyPy |

---

## Roadmap

- [x] Phase 0: Infrastructure & Setup
- [x] Phase 1: Event Model & Data Infrastructure
- [x] Phase 2: Memory System (Mem0)
- [x] Phase 3: Brain (LangGraph Orchestration)
- [x] Phase 4: Eye (VLM Perception)
- [x] Phase 5: Hand (Execution Adapters)
- [ ] Phase 6: Job application submission (draft review available; external submit blocked)
- [ ] Phase 7: Learning-loop release evidence
- [x] Phase 8: UI & Dashboard
- [ ] Phase 9: Current-head testing and integration
- [ ] Phase 10: Production Deployment
- [ ] Phase 11: Additional Plugins (Email, Calendar)

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for:

- Code style guidelines (Ruff, type hints)
- Commit message conventions
- Pull request process
- Testing requirements

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Author

<div align="center">

**Mahdi Navaei**

*Senior AI/ML Engineer | GenAI (LLM/RAG) | ML Platform/MLOps*

[![Email](https://img.shields.io/badge/Email-mahdinavaei1367%40gmail.com-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:mahdinavaei1367@gmail.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-mahdinavaei-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://linkedin.com/in/mahdinavaei)
[![Portfolio](https://img.shields.io/badge/Portfolio-Resume-000000?style=for-the-badge&logo=github&logoColor=white)](https://mahdinavaei.github.io/resume-site)

</div>

---

<div align="center">

*Built with passion for intelligent automation*

If you find this project useful, please consider giving it a star!

</div>

