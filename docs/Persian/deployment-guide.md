---
title: "Deployment Guide — راهنمای استقرار"
version: v2
date: "2026-02-02"
---

# Deployment Guide

این سند راهنمای **استقرار و اجرای** پروژهٔ WorkFinder را شامل می‌شود: پیش‌نیازها، local setup، Docker، و production considerations.

---

## 1) پیش‌نیازها (Prerequisites)

### 1.1 سخت‌افزار

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| **RAM** | 16 GB | 32 GB |
| **VRAM** | 6 GB | 8 GB |
| **CPU** | 4 cores | 8 cores |
| **Disk** | 50 GB SSD | 100 GB NVMe |
| **OS** | Windows 10/11, Ubuntu 22.04 | Windows 11, Ubuntu 24.04 |

### 1.2 نرم‌افزار

| Software | Version | Notes |
|----------|---------|-------|
| **Python** | 3.11+ | 3.12 recommended |
| **Node.js** | 18+ | برای Playwright |
| **Docker** | 24+ | اختیاری برای services |
| **Git** | 2.40+ | — |
| **Ollama** | 0.7+ | برای مدل‌های LLM/VLM |
| **CUDA** | 12.0+ | برای GPU acceleration |

---

## 2) Local Development Setup

### 2.1 Clone Repository

```bash
git clone https://github.com/yourorg/workfinder.git
cd workfinder
```

### 2.2 Python Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Linux/Mac)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 2.3 Install Playwright Browsers

```bash
playwright install chromium
# یا همه browsers
playwright install
```

### 2.4 Install & Configure Ollama

```bash
# Install Ollama (Windows - از ollama.com دانلود کنید)
# Install Ollama (Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Models are already available locally, just create Modelfiles:
# See CODEX_MASTER_PROMPT.md for setup instructions

# Create aria-brain from local GGUF
cat > Modelfile.aria-brain << 'EOF'
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf
PARAMETER temperature 0.7
EOF
ollama create aria-brain -f Modelfile.aria-brain

# Create aria-eye from local GGUF
cat > Modelfile.aria-eye << 'EOF'
FROM E:/Programs/.ollama/models/Qwen3-VL-4B-Thinking-Q4_K_M.gguf
PARAMETER temperature 0.1
EOF
ollama create aria-eye -f Modelfile.aria-eye

# Verify
ollama list
```

### 2.5 Environment Variables

فایل `.env` را ایجاد کنید:

```bash
# .env
# ─────────────────────────────────────────────────
# WorkFinder Configuration
# ─────────────────────────────────────────────────

# ── Application ──
APP_ENV=development
APP_DEBUG=true
LOG_LEVEL=DEBUG

# ── Ollama ──
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODELS_PATH=E:\Programs\.ollama\models
OLLAMA_KEEP_ALIVE=5m
OLLAMA_MAX_LOADED_MODELS=2
OLLAMA_NUM_PARALLEL=4

# ── Models (ARIA naming convention) ──
BRAIN_MODEL=aria-brain                    # qwen3-7b-instruct
BRAIN_PERSIAN_MODEL=aria-persian-chat     # aya-expanse-8b
EYE_MODEL=aria-eye                        # Qwen3-VL-4B-Thinking
CODER_MODEL=aria-coder                    # qwen2.5-coder-7b

# ── Redis (optional) ──
REDIS_URL=redis://localhost:6379/0

# ── Kafka/Redpanda (optional) ──
KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# ── Browser ──
BROWSER_HEADLESS=false
BROWSER_SLOW_MO=0
BROWSER_VIEWPORT_WIDTH=1920
BROWSER_VIEWPORT_HEIGHT=1080

# ── Safety ──
DOMAIN_ALLOWLIST=boards.greenhouse.io,jobs.lever.co
REQUIRE_HUMAN_FOR_SUBMIT=true

# ── Artifacts ──
ARTIFACTS_PATH=./artifacts
SNAPSHOTS_RETENTION_DAYS=7
```

### 2.6 Create Directory Structure

```bash
# Windows
mkdir artifacts\skills artifacts\policies artifacts\ui_refs artifacts\snapshots

# Linux
mkdir -p artifacts/{skills,policies,ui_refs,snapshots}
```

### 2.7 Verify Installation

```bash
# Run tests
pytest tests/unit/ -v

# Check Ollama connection
python -c "import ollama; print(ollama.list())"

# Check Playwright
python -c "from playwright.sync_api import sync_playwright; print('OK')"
```

---

## 3) Docker Setup

### 3.1 Docker Compose (Development)

```yaml
# docker-compose.yml
version: '3.8'

services:
  # ── Ollama ──
  ollama:
    image: ollama/ollama:latest
    container_name: workfinder-ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama-models:/root/.ollama/models
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    restart: unless-stopped

  # ── Redis ──
  redis:
    image: redis:7-alpine
    container_name: workfinder-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    restart: unless-stopped

  # ── Redpanda (Kafka-compatible) ──
  redpanda:
    image: redpandadata/redpanda:latest
    container_name: workfinder-redpanda
    command:
      - redpanda start
      - --mode dev-container
      - --smp 1
      - --memory 1G
    ports:
      - "9092:9092"
      - "8081:8081"   # Schema Registry
      - "8082:8082"   # REST Proxy
      - "9644:9644"   # Admin
    volumes:
      - redpanda-data:/var/lib/redpanda/data
    restart: unless-stopped

volumes:
  ollama-models:
  redis-data:
  redpanda-data:
```

### 3.2 Start Services

```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f ollama
```

### 3.3 Pull Models in Docker

```bash
# Create models inside container (using local GGUF files mounted to /models)
docker exec -it workfinder-ollama ollama create aria-brain -f /models/Modelfile.aria-brain
docker exec -it workfinder-ollama ollama create aria-eye -f /models/Modelfile.aria-eye
```

---

## 4) Running the Application

### 4.1 Development Mode

```bash
# Run with hot reload
python -m workfinder.main --dev

# Or with specific config
python -m workfinder.main --config config/dev.yaml
```

### 4.2 CLI Usage

```bash
# Apply to a single job
workfinder apply --url "https://boards.greenhouse.io/company/jobs/123"

# Batch apply from file
workfinder batch --jobs jobs.csv --profile profile.yaml

# Check matching score only
workfinder match --url "https://boards.greenhouse.io/company/jobs/123"

# Interactive mode
workfinder interactive
```

### 4.3 API Server

```bash
# Start API server
uvicorn workfinder.api:app --host 0.0.0.0 --port 8000 --reload

# Health check
curl http://localhost:8000/health
```

### 4.4 UI (Streamlit MVP)

```bash
# Start UI
streamlit run src/aria/ui/app.py --server.port 8501

# Or with environment variables
ARIA_API_URL=http://localhost:8000 streamlit run src/aria/ui/app.py
```

**UI URL:** http://localhost:8501

---

## 5) Configuration Files

### 5.1 Main Configuration

```yaml
# config/default.yaml
app:
  name: WorkFinder
  version: 1.0.0
  env: ${APP_ENV:development}

brain:
  model: ${BRAIN_MODEL:aria-brain}  # qwen3-7b-instruct
  persian_model: ${BRAIN_PERSIAN_MODEL:aria-persian-chat}  # aya-expanse-8b
  temperature: 0.3
  max_tokens: 4096
  timeout_ms: 60000

eye:
  model: ${EYE_MODEL:aria-eye}  # Qwen3-VL-4B-Thinking
  enabled: true
  fallback_only: true

hand:
  adapters:
    - playwright
  browser:
    headless: ${BROWSER_HEADLESS:true}
    slow_mo: ${BROWSER_SLOW_MO:0}
    viewport:
      width: ${BROWSER_VIEWPORT_WIDTH:1920}
      height: ${BROWSER_VIEWPORT_HEIGHT:1080}

matching:
  min_score_to_apply: 75
  review_band: [60, 74]
  auto_skip_below: 60

safety:
  domain_allowlist: ${DOMAIN_ALLOWLIST:boards.greenhouse.io,jobs.lever.co}
  require_human_for_submit: ${REQUIRE_HUMAN_FOR_SUBMIT:true}
  max_retries: 3

artifacts:
  path: ${ARTIFACTS_PATH:./artifacts}
  snapshots_retention_days: ${SNAPSHOTS_RETENTION_DAYS:7}

logging:
  level: ${LOG_LEVEL:INFO}
  format: json
  file: logs/workfinder.log
```

### 5.2 Profile Configuration

```yaml
# config/profile.yaml
profile_id: my_profile
name: "John Doe"
email: "john@example.com"
phone: "+1-555-0123"

location:
  city: "San Francisco"
  country: "USA"
  willing_to_relocate: true
  remote_preference: flexible

skills:
  - name: Python
    level: expert
    years: 5
  - name: Django
    level: advanced
    years: 3
  - name: PostgreSQL
    level: advanced
    years: 4

experience:
  total_years: 5

education:
  highest_level: masters
  field: Computer Science

preferences:
  acceptable_seniority_levels:
    - mid
    - senior
  exclude_keywords:
    - "clearance required"
    - "on-site only"
  needs_sponsorship: false

resume_file_path: ./data/resume.pdf
```

---

## 6) Directory Structure

```
workfinder/
├── .env                    # Environment variables
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── README.md
│
├── config/
│   ├── default.yaml        # Main configuration
│   ├── dev.yaml            # Development overrides
│   ├── prod.yaml           # Production overrides
│   └── profile.yaml        # User profile
│
├── workfinder/             # Main package
│   ├── __init__.py
│   ├── main.py             # Entry point
│   ├── api.py              # FastAPI application
│   │
│   ├── brain/              # Planning & orchestration
│   │   ├── __init__.py
│   │   ├── planner.py
│   │   ├── policy.py
│   │   └── state.py
│   │
│   ├── hand/               # Execution
│   │   ├── __init__.py
│   │   ├── executor.py
│   │   ├── uiref.py
│   │   └── adapters/
│   │       ├── playwright_adapter.py
│   │       └── desktop_adapter.py
│   │
│   ├── eye/                # Vision
│   │   ├── __init__.py
│   │   └── vision.py
│   │
│   ├── matching/           # JD-Resume matching
│   │   ├── __init__.py
│   │   ├── scorer.py
│   │   └── profile.py
│   │
│   ├── learning/           # Learning engine
│   │   ├── __init__.py
│   │   └── inducer.py
│   │
│   ├── schemas/            # Data models
│   │   ├── __init__.py
│   │   ├── uiref.py
│   │   ├── skill.py
│   │   ├── policy.py
│   │   └── events.py
│   │
│   ├── ui/                 # User Interface
│   │   ├── __init__.py
│   │   ├── app.py          # Main Streamlit app
│   │   ├── components/     # UI components
│   │   └── pages/          # UI pages
│   │
│   └── utils/              # Utilities
│       ├── __init__.py
│       ├── config.py
│       └── logging.py
│
├── artifacts/              # Runtime artifacts
│   ├── skills/
│   ├── policies/
│   ├── ui_refs/
│   └── snapshots/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── regression/
│
├── Docs/                   # Documentation
│   └── ...
│
└── logs/                   # Log files
```

---

## 7) Production Deployment

### 7.1 Production Checklist

- [ ] Set `APP_ENV=production`
- [ ] Set `APP_DEBUG=false`
- [ ] Configure proper logging (JSON format, log aggregation)
- [ ] Set up monitoring (Prometheus, Grafana)
- [ ] Configure Redis for caching
- [ ] Configure Kafka/Redpanda for events
- [ ] Set up backup for artifacts
- [ ] Configure SSL/TLS
- [ ] Set resource limits
- [ ] Enable rate limiting

### 7.2 Production Docker Compose

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  workfinder:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: workfinder-app
    env_file:
      - .env.prod
    volumes:
      - ./artifacts:/app/artifacts
      - ./logs:/app/logs
    depends_on:
      - ollama
      - redis
      - redpanda
    restart: always
    deploy:
      resources:
        limits:
          memory: 8G

  # ... other services with production configs
```

### 7.3 Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright dependencies
RUN pip install playwright && playwright install-deps chromium

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium

# Copy application
COPY workfinder/ ./workfinder/
COPY config/ ./config/

# Create directories
RUN mkdir -p artifacts logs

# Set environment
ENV PYTHONUNBUFFERED=1
ENV APP_ENV=production

# Run
CMD ["python", "-m", "workfinder.main"]
```

---

## 8) Troubleshooting

### 8.1 Common Issues

| Issue | Solution |
|-------|----------|
| **Ollama not responding** | Check if service is running: `ollama list` |
| **Out of VRAM** | Reduce model size or use CPU offload |
| **Browser crash** | Increase memory, check Playwright version |
| **Slow inference** | Check GPU usage, model quantization |
| **Connection refused** | Check ports, firewall, Docker networking |

### 8.2 Debug Commands

```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check GPU
nvidia-smi

# Check Docker logs
docker logs workfinder-ollama -f

# Check Python environment
pip list | grep -E "ollama|playwright|fastapi"

# Test browser
python -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto('https://example.com')
    print(page.title())
    browser.close()
"
```

### 8.3 Log Locations

| Log | Path |
|-----|------|
| Application | `logs/workfinder.log` |
| Ollama | Docker: `docker logs workfinder-ollama` |
| Playwright | Set `DEBUG=pw:*` environment variable |

---

## 9) Backup & Recovery

### 9.1 What to Backup

| Data | Frequency | Method |
|------|-----------|--------|
| **artifacts/skills** | Daily | Git or rsync |
| **artifacts/policies** | Daily | Git or rsync |
| **artifacts/ui_refs** | Daily | Git or rsync |
| **config/** | On change | Git |
| **logs/** | Weekly | Archive to S3 |
| **snapshots/** | Don't backup | Auto-cleanup |

### 9.2 Backup Script

```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d)
BACKUP_DIR=/backups/workfinder/$DATE

mkdir -p $BACKUP_DIR

# Backup artifacts (except snapshots)
rsync -av --exclude='snapshots' artifacts/ $BACKUP_DIR/artifacts/

# Backup config
cp -r config/ $BACKUP_DIR/config/

# Compress
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

echo "Backup complete: $BACKUP_DIR.tar.gz"
```

---

---

## 10) وابستگی به سندهای دیگر

- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka/Redis Docker setup details
- **Configuration:** [configuration.md](configuration.md) — environment variables
- **UI Design:** [ui-design.md](ui-design.md) — UI architecture and components
- **Project Structure:** [project-structure.md](project-structure.md) — full directory structure

---

**خلاصه:**

> **Local:** Python venv + Ollama + Playwright. **Docker:** compose برای services (Kafka/Redis/Ollama). **UI:** Streamlit MVP. **Production:** resource limits, monitoring, backup.
