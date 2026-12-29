---
title: "Phase 0: Foundation & Setup — زیرساخت و راه‌اندازی"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۰: زیرساخت و راه‌اندازی

## 🎯 هدف فاز

ایجاد ساختار پایه پروژه ARIA شامل:
- ساختار فولدرها و فایل‌های Python
- تنظیمات Git و pre-commit hooks
- Docker Compose برای Kafka/Redpanda و Redis
- سیستم Configuration با Pydantic
- Logging و Observability پایه

## 📋 پیش‌نیازها و Setup

### نرم‌افزارهای مورد نیاز (باید قبلاً نصب شده باشند)

```bash
# بررسی نصب بودن
python --version    # باید 3.11+ باشد
docker --version    # Docker Desktop
git --version       # Git
node --version      # Node.js (برای برخی ابزارها - اختیاری)
```

### نصب ابزارها (اگر ندارید)

**Windows:**
```powershell
# Python از python.org
# Docker Desktop از docker.com
# Git از git-scm.com

# یا با winget:
winget install Python.Python.3.11
winget install Docker.DockerDesktop
winget install Git.Git
```

**macOS:**
```bash
brew install python@3.11
brew install --cask docker
brew install git
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv docker.io git
```

### تنظیمات اولیه

```bash
# مطمئن شوید Docker در حال اجراست
docker info

# Clone پروژه (اگر هنوز نکردید)
git clone <your-repo-url> WorkFinder
cd WorkFinder
```

### ساختار فولدر قبل از شروع

```
WorkFinder/
├── Docs/           # ✅ موجود (گزارش‌ها)
└── (بقیه را می‌سازیم)
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **n8n** | 💡 Idea | الگوی project structure |
| **OpenClaw** | 💡 Idea | Configuration patterns |

---

## گام ۱: ایجاد ساختار فولدرها

### توضیح
ساختار فولدرهای اصلی پروژه را بر اساس `project-structure.md` ایجاد کنید.

### کارها
1. ایجاد فولدر `src/aria/` و زیرفولدرها
2. ایجاد فولدر `vendor/` برای پروژه‌های fork شده
3. ایجاد فولدر `config/` برای فایل‌های YAML
4. ایجاد فولدر `tests/` برای تست‌ها
5. ایجاد `__init__.py` در همه پکیج‌ها

### پرامپت Codex

```
You are setting up the ARIA project structure. Create the following folder structure:

src/aria/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── brain/
│   │   └── __init__.py
│   ├── eye/
│   │   └── __init__.py
│   ├── hand/
│   │   └── __init__.py
│   ├── memory/
│   │   └── __init__.py
│   ├── voice/
│   │   └── __init__.py
│   └── learning/
│       └── __init__.py
├── adapters/
│   ├── __init__.py
│   ├── browser/
│   │   └── __init__.py
│   ├── desktop/
│   │   └── __init__.py
│   ├── kafka/
│   │   └── __init__.py
│   ├── redis/
│   │   └── __init__.py
│   └── crawler/
│       └── __init__.py
├── plugins/
│   ├── __init__.py
│   └── job_apply/
│       └── __init__.py
├── ui/
│   ├── __init__.py
│   ├── components/
│   │   └── __init__.py
│   └── pages/
│       └── __init__.py
├── api/
│   ├── __init__.py
│   └── websocket/
│       └── __init__.py
├── models/
│   └── __init__.py
└── utils/
    └── __init__.py

Also create:
- vendor/ (empty, with README.md explaining vendor strategy)
- config/ (empty, for YAML configs)
- tests/ with unit/, integration/, e2e/ subfolders
- scripts/ for utility scripts

Each __init__.py should have a docstring explaining the module purpose.
Reference: Docs/project-structure.md
```

---

## گام ۲: ایجاد pyproject.toml

### توضیح
فایل `pyproject.toml` با همه dependencies و تنظیمات پروژه.

### کارها
1. تعریف metadata پروژه
2. اضافه کردن همه dependencies
3. تنظیم pytest, ruff, mypy
4. تنظیم vendor packages

### پرامپت Codex

```
Create pyproject.toml for ARIA project with the following specifications:

[project]
name = "aria"
version = "0.1.0"
description = "Adaptive Reasoning & Intelligent Automation - Personal AI Assistant"
requires-python = ">=3.11"

Dependencies to include:
# Orchestration
- langgraph>=0.2.0
- langchain>=0.3.0

# Memory
- mem0ai>=0.1.0

# Web Crawling
- crawl4ai>=0.4.0

# Browser Automation
- playwright>=1.40.0
- agentql>=1.0.0

# Desktop Automation
- pyautogui>=0.9.54
- pywinauto>=0.6.8

# RPA Libraries
- rpaframework>=31.0.0

# Protocol
- mcp>=1.0.0

# Events & Data
- aiokafka>=0.9.0
- redis>=5.0.0

# LLM
- ollama>=0.3.0
- openai>=1.0.0
- transformers>=4.36.0              # 🆕 برای whisper-persian-v4 و aya-expanse
- sentence-transformers>=2.2.0      # 🆕 برای Tooka-SBERT embedding
- torch>=2.0.0                      # 🆕 PyTorch backend

# Voice/Audio 🆕
- librosa>=0.10.0                   # پردازش audio
- sounddevice>=0.4.6                # ضبط صدا
- soundfile>=0.12.1                 # خواندن/نوشتن audio files

# API
- fastapi>=0.110.0
- uvicorn>=0.27.0
- websockets>=12.0

# UI
- streamlit>=1.30.0
- gradio>=4.0.0

# Config & Utils
- pydantic>=2.5.0
- pydantic-settings>=2.1.0
- pyyaml>=6.0
- python-dotenv>=1.0.0

# Observability
- structlog>=24.1.0
- opentelemetry-api>=1.20.0
- opentelemetry-sdk>=1.20.0

# Dev dependencies
[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.2.0",
    "mypy>=1.8.0",
    "pre-commit>=3.6.0",
]

Configure:
- [tool.setuptools.packages.find] to include src/ and vendor/
- [tool.ruff] with line-length=100, Python 3.11 target
- [tool.pytest.ini_options] with asyncio_mode="auto"
- [tool.mypy] with strict mode

Reference: Docs/references-and-tools.md for package versions
```

---

## گام ۳: ایجاد Docker Compose

### توضیح
Docker Compose برای services زیرساختی: Redpanda (Kafka-compatible)، Redis، و Qdrant (Vector DB).

### کارها
1. Service برای Redpanda با Console UI
2. Service برای Redis با RedisInsight
3. Service برای Qdrant (Vector DB برای Memory)
4. Network و volumes
5. Health checks

### پرامپت Codex

```
Create docker-compose.yml for ARIA infrastructure services:

Services needed:
1. redpanda (Kafka-compatible event bus)
   - Image: docker.redpanda.com/redpandadata/redpanda:v24.1.1
   - Ports: 9092 (Kafka), 8081 (Schema Registry), 9644 (Admin)
   - Single-node mode for development
   - Auto-create topics enabled

2. redpanda-console (Web UI for Kafka)
   - Image: docker.redpanda.com/redpandadata/console:v2.4.0
   - Port: 8080
   - Connect to redpanda

3. redis (State store)
   - Image: redis:7.2-alpine
   - Port: 6379
   - Persistence with appendonly
   - Volume for data

4. redis-insight (Web UI for Redis)
   - Image: redis/redisinsight:latest
   - Port: 5540
   - Connect to redis

5. qdrant (Vector Database for Memory) 🆕
   - Image: qdrant/qdrant:v1.7.4
   - Ports: 6333 (HTTP API), 6334 (gRPC)
   - Volume for storage
   - QDRANT__SERVICE__GRPC_PORT=6334

Include:
- Health checks for all services
- Proper depends_on with conditions
- Named volumes for persistence
- Network named 'aria-network'
- Environment variables from .env file

Also create docker-compose.override.yml for development extras.

Reference: Docs/data-infrastructure.md for configuration details
```

---

## گام ۴: سیستم Configuration

### توضیح
سیستم configuration با Pydantic Settings برای مدیریت تنظیمات از environment variables و YAML files.

### کارها
1. BaseSettings class
2. Config classes برای هر بخش
3. YAML loader
4. Environment variable support

### پرامپت Codex

```
Create the configuration system for ARIA in src/aria/config/:

Files to create:

1. src/aria/config/__init__.py
   - Export all config classes
   - get_settings() function with caching

2. src/aria/config/settings.py
   - ARIASettings(BaseSettings) as main config class
   - Nested configs: KafkaConfig, RedisConfig, LLMConfig, UIConfig
   - Load from .env and config/*.yaml
   - Validation with Pydantic

3. src/aria/config/kafka.py
   - KafkaConfig with:
     - bootstrap_servers: list[str]
     - topics: dict[str, TopicConfig]
     - consumer_group: str
     - auto_offset_reset: str

4. src/aria/config/redis.py
   - RedisConfig with:
     - host, port, db
     - password (optional)
     - ttl_defaults: dict[str, int]
     - key_prefixes: dict[str, str]

5. src/aria/config/llm.py
   - LLMConfig with:
     - provider: Literal["ollama", "openai", "anthropic"]
     - model_name: str
     - base_url: str (for Ollama)
     - api_key: str (for cloud)
     - roles: dict[str, ModelConfig] for Brain/Eye/ML

Also create config/*.yaml files:
- config/default.yaml (base config)
- config/development.yaml (dev overrides)
- config/production.yaml (prod settings)

Example usage:
```python
from aria.config import get_settings

settings = get_settings()
print(settings.kafka.bootstrap_servers)
print(settings.redis.host)
```

Reference: Docs/configuration.md for all config options
```

---

## گام ۵: سیستم Logging

### توضیح
Structured logging با structlog و OpenTelemetry integration.

### کارها
1. Logger factory
2. JSON formatting
3. Context propagation
4. Correlation ID support

### پرامپت Codex

```
Create the logging system for ARIA in src/aria/utils/logging.py:

Requirements:
1. Use structlog for structured logging
2. JSON output for production, colored console for dev
3. Automatic context propagation (session_id, trace_id)
4. Integration with OpenTelemetry spans

Create:

1. src/aria/utils/logging.py
   - configure_logging(env: str) function
   - get_logger(name: str) function
   - LogContext class for context management
   - Processors for adding metadata

2. src/aria/utils/tracing.py
   - OpenTelemetry setup
   - Tracer provider
   - Span context propagation
   - Export to console/OTLP

Example usage:
```python
from aria.utils.logging import get_logger, LogContext

logger = get_logger(__name__)

with LogContext(session_id="sess_123", user_id="user_456"):
    logger.info("Starting task", task_type="job_apply", url="...")
    # All logs within this context will have session_id and user_id
```

Output format (JSON):
{
    "timestamp": "2026-02-02T10:30:00Z",
    "level": "info",
    "logger": "aria.core.brain",
    "message": "Starting task",
    "session_id": "sess_123",
    "trace_id": "abc123",
    "task_type": "job_apply",
    "url": "..."
}

Reference: Docs/observability.md for logging standards
```

---

## گام ۶: Git Setup و Pre-commit

### توضیح
تنظیمات Git شامل .gitignore, pre-commit hooks, و branch protection.

### کارها
1. .gitignore جامع
2. pre-commit config
3. Commit message template

### پرامپت Codex

```
Create Git configuration files for ARIA project:

1. .gitignore
   Include patterns for:
   - Python: __pycache__, *.pyc, .pytest_cache, .mypy_cache
   - Virtual env: venv/, .venv/, env/
   - IDE: .vscode/, .idea/, *.swp
   - Environment: .env, .env.local, .env.*.local
   - Build: dist/, build/, *.egg-info/
   - Logs: *.log, logs/
   - Data: data/, *.db, *.sqlite
   - Vendor git: vendor/*/.git/
   - OS: .DS_Store, Thumbs.db
   - Secrets: *.pem, *.key, credentials.json

2. .pre-commit-config.yaml
   Hooks to include:
   - ruff (linting and formatting)
   - mypy (type checking)
   - check-yaml
   - check-json
   - end-of-file-fixer
   - trailing-whitespace
   - detect-secrets
   - commitlint (conventional commits)

3. .commitlintrc.yaml
   Conventional commits config:
   - types: feat, fix, docs, style, refactor, test, chore, ci
   - scopes: core, brain, eye, hand, memory, ui, api, config

4. .editorconfig
   - UTF-8 encoding
   - LF line endings
   - 4 space indent for Python
   - 2 space indent for YAML/JSON

Instructions for setup:
```bash
# Install pre-commit
pip install pre-commit
pre-commit install
pre-commit install --hook-type commit-msg
```
```

---

## گام ۷: Makefile و Scripts

### توضیح
Makefile برای taskهای رایج و اسکریپت‌های utility.

### کارها
1. Makefile با targets
2. scripts/setup.sh
3. scripts/dev.sh

### پرامپت Codex

```
Create Makefile and utility scripts for ARIA:

1. Makefile with targets:

```makefile
.PHONY: help install dev test lint format docker-up docker-down clean

help:           ## Show this help
install:        ## Install production dependencies
dev:            ## Install dev dependencies and setup pre-commit
test:           ## Run all tests
test-unit:      ## Run unit tests only
test-int:       ## Run integration tests
lint:           ## Run linting (ruff + mypy)
format:         ## Format code with ruff
docker-up:      ## Start infrastructure services
docker-down:    ## Stop infrastructure services
docker-logs:    ## Show docker logs
clean:          ## Clean build artifacts
vendor-setup:   ## Clone and setup vendor projects
playwright-install: ## Install Playwright browsers
```

2. scripts/setup.sh
   - Check Python version
   - Create virtual environment
   - Install dependencies
   - Setup pre-commit
   - Install Playwright browsers
   - Create .env from .env.example

3. scripts/dev.sh
   - Start docker services
   - Wait for services to be ready
   - Run development server

4. scripts/vendor-clone.sh
   - Clone AIHawk to vendor/aihawk/
   - Clone Skyvern to vendor/skyvern/
   - Clone browser-use to vendor/browser-use/
   - Clone OpenAdapt to vendor/openadapt/
   - Create UPSTREAM_VERSION.md files

Include Windows-compatible versions (PowerShell) in scripts/windows/
```

---

## گام ۸: Environment Files و Documentation

### توضیح
فایل‌های environment و README اصلی.

### کارها
1. .env.example
2. README.md پروژه
3. CONTRIBUTING.md

### پرامپت Codex

```
Create environment and documentation files for ARIA:

1. .env.example
```env
# ARIA Configuration
ARIA_ENV=development
ARIA_DEBUG=true
ARIA_LOG_LEVEL=debug

# Kafka/Redpanda
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_CONSUMER_GROUP=aria-dev

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Qdrant (Vector DB) 🆕
QDRANT_HOST=localhost
QDRANT_PORT=6333

# LLM Provider (Ollama)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL_BRAIN=aria-brain              # qwen3-7b-instruct
OLLAMA_MODEL_BRAIN_PERSIAN=aria-persian-chat  # aya-expanse-8b (needs GGUF conversion)
OLLAMA_MODEL_EYE=aria-eye                  # Qwen3-VL-4B-Thinking
OLLAMA_MODEL_CODER=aria-coder              # qwen2.5-coder-7b
OLLAMA_MODEL_AUDIO=aria-audio              # Qwen2-Audio-7B

# Embedding (sentence-transformers, NOT Ollama)
EMBEDDING_MODEL=PartAI/Tooka-SBERT-V2-Large
EMBEDDING_DIMS=1024

# STT (transformers, NOT Ollama)
STT_MODEL=nezamisafa/whisper-persian-v4

# Optional: Cloud LLM
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...

# UI
UI_HOST=0.0.0.0
UI_PORT=8501

# API
API_HOST=0.0.0.0
API_PORT=8000
```

2. README.md (project root)
   - Project description (ARIA - Personal AI Assistant)
   - Features list
   - Quick start guide
   - Architecture overview (link to docs)
   - Development setup
   - Running tests
   - Contributing guidelines
   - License (MIT)

3. CONTRIBUTING.md
   - Code style (ruff, mypy)
   - Commit conventions
   - PR process
   - Testing requirements
   - Documentation standards

4. LICENSE (MIT)

Make sure README.md includes badges:
- Python version
- License
- Tests status (placeholder)
- Code coverage (placeholder)
```

---

## ✅ چک‌لیست تکمیل فاز ۰

- [ ] ساختار فولدرها ایجاد شده
- [ ] pyproject.toml کامل است
- [ ] Docker Compose کار می‌کند (`docker compose up`)
- [ ] سیستم Config کار می‌کند
- [ ] Logging تنظیم شده
- [ ] Pre-commit hooks نصب شده
- [ ] Makefile targets کار می‌کنند
- [ ] .env.example موجود است
- [ ] README.md نوشته شده

---

## 📎 خروجی‌های فاز

پس از اتمام این فاز، باید داشته باشید:

```
WorkFinder/
├── .env.example
├── .gitignore
├── .pre-commit-config.yaml
├── .editorconfig
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── README.md
├── CONTRIBUTING.md
├── LICENSE
├── config/
│   ├── default.yaml
│   └── development.yaml
├── scripts/
│   ├── setup.sh
│   ├── dev.sh
│   └── vendor-clone.sh
├── src/aria/
│   ├── __init__.py
│   ├── config/
│   ├── core/
│   ├── adapters/
│   ├── plugins/
│   ├── ui/
│   ├── api/
│   ├── models/
│   └── utils/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── vendor/
    └── README.md
```

---

## 🔧 تغییرات Infrastructure Auto-Start (2026-02-10)

### Infrastructure Auto-Start Module
- **فایل جدید:** `src/aria/core/resilience/infra_autostart.py`
- **قابلیت:** `ensure_infra_services()` - Auto-start Docker containers برای Redis/Kafka/Qdrant
- **روش:**
  - Check Docker CLI availability
  - Check Docker daemon status
  - Run `docker compose up -d` برای services
  - Wait for ports to open (health check)
  - Exponential backoff retry
  - Cooldown برای جلوگیری از spam

### Health Checks
- **فایل جدید:** `src/aria/core/resilience/checks.py`
- **قابلیت‌ها:** `check_redis()`, `check_kafka()`, `check_qdrant()`
- **خروجی:** `HealthCheckResult` با status, latency, details

### Preflight Check
- **فایل جدید:** `src/aria/core/resilience/preflight.py`
- **قابلیت:** `ensure_infrastructure_ready()` - Preflight قبل از Brain run
- **فرآیند:** Health check → Auto-start اگر unhealthy → Retry → Fail fast اگر هنوز unhealthy

### Integration در Adapters
- **Redis StateStore:** Auto-start در connection failure
- **Kafka EventBus:** Auto-start در connection failure
- **Event Bus Factory:** Auto-start برای RedisStreamsEventBus

---

## ➡️ فاز بعدی

[Phase 1: Event Model و Data Infrastructure](phase-01-events-data.md)
