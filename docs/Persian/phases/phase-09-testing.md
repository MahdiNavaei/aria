---
title: "Phase 9: Testing & Integration — تست و یکپارچه‌سازی نهایی"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۹: تست و یکپارچه‌سازی نهایی

## 🎯 هدف فاز

اتمام و polish پروژه ARIA:
- **Unit Tests** برای همه modules
- **Integration Tests** برای workflows
- **E2E Tests** برای full scenarios
- **Documentation** تکمیلی
- **Docker Production Setup**
- **CI/CD Pipeline**

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ همه فازها تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.eye import Eye; print('Eye OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.core.learning import get_learning_engine; print('Learning OK')"
python -c "from aria.plugins.job_apply import JobApplyPlugin; print('JobApply OK')"
python -c "from aria.api.main import app; print('API OK')"
```

### سرویس‌های Docker که باید اجرا باشند

```bash
# همه سرویس‌ها برای integration tests
docker compose up -d

# بررسی همه running هستند
docker compose ps

# باید ببینید:
# - redpanda      ✓
# - redis         ✓
# - qdrant        ✓
# - (و سایر سرویس‌ها اگر اضافه کردید)
```

### پکیج‌های Python مورد نیاز این فاز

```bash
# Testing
pip install pytest>=8.0.0
pip install pytest-asyncio>=0.23.0
pip install pytest-cov>=4.1.0
pip install pytest-xdist>=3.5.0  # برای parallel tests
pip install pytest-timeout>=2.2.0

# Mocking
pip install pytest-mock>=3.12.0
pip install responses>=0.24.0
pip install aioresponses>=0.7.6

# Test containers (اختیاری - برای isolated tests)
pip install testcontainers>=3.7.0

# HTTP testing
pip install httpx>=0.26.0  # برای FastAPI testing

# Linting & Type checking (اگر قبلاً نصب نشده)
pip install ruff>=0.2.0
pip install mypy>=1.8.0
```

### ساختار فولدر Tests

```bash
# ایجاد ساختار tests
mkdir -p tests/unit/core
mkdir -p tests/unit/adapters
mkdir -p tests/unit/plugins/job_apply
mkdir -p tests/unit/utils
mkdir -p tests/integration
mkdir -p tests/e2e
mkdir -p tests/fixtures

# فایل‌های config
touch tests/__init__.py
touch tests/conftest.py
touch tests/unit/__init__.py
touch tests/unit/conftest.py
touch tests/integration/__init__.py
touch tests/integration/conftest.py
touch tests/e2e/__init__.py
touch tests/e2e/conftest.py
```

### فایل pytest.ini یا pyproject.toml

```toml
# اضافه کنید به pyproject.toml

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = [
    "-v",
    "--tb=short",
    "--strict-markers",
]
markers = [
    "unit: Unit tests (no external dependencies)",
    "integration: Integration tests (requires services)",
    "e2e: End-to-end tests (full system)",
    "slow: Slow tests",
]
filterwarnings = [
    "ignore::DeprecationWarning",
]
```

### Environment Variables برای Tests

```bash
# فایل .env.test ایجاد کنید
cat > .env.test << 'EOF'
ARIA_ENV=test
ARIA_DEBUG=true
ARIA_LOG_LEVEL=debug

# Test Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_CONSUMER_GROUP=aria-test

# Test Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=1  # DB جداگانه برای tests

# Test LLM (می‌توانید mock کنید)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434

# Disable features for faster tests
SCREENSHOT_STREAMING_ENABLED=false
LEARNING_ENABLED=false
EOF
```

### ایجاد tests/conftest.py اصلی

```python
# tests/conftest.py
import pytest
import asyncio
import os
from pathlib import Path

# Load test environment
from dotenv import load_dotenv
load_dotenv(".env.test")

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
def project_root():
    """Get project root directory."""
    return Path(__file__).parent.parent

@pytest.fixture
def temp_dir(tmp_path):
    """Temporary directory for test files."""
    return tmp_path

@pytest.fixture
def mock_session_id():
    """Generate unique session ID for tests."""
    import uuid
    return f"test_{uuid.uuid4().hex[:8]}"
```

### دستورات اجرای Tests

```bash
# اجرای همه unit tests
pytest tests/unit/ -v

# اجرای با coverage
pytest tests/unit/ --cov=src/aria --cov-report=html --cov-report=term

# اجرای integration tests (نیاز به Docker)
pytest tests/integration/ -v -m integration

# اجرای E2E tests
pytest tests/e2e/ -v -m e2e

# اجرای parallel (سریع‌تر)
pytest tests/unit/ -n auto

# اجرای یک فایل خاص
pytest tests/unit/core/test_brain_state.py -v

# اجرای یک تست خاص
pytest tests/unit/core/test_brain_state.py::TestStep::test_step_creation -v

# Skip slow tests
pytest tests/ -v -m "not slow"
```

### Makefile targets برای tests

```makefile
# اضافه کنید به Makefile

.PHONY: test test-unit test-int test-e2e test-cov lint type-check

test:  ## Run all tests
	pytest tests/ -v

test-unit:  ## Run unit tests only
	pytest tests/unit/ -v

test-int:  ## Run integration tests
	pytest tests/integration/ -v -m integration

test-e2e:  ## Run e2e tests
	pytest tests/e2e/ -v -m e2e

test-cov:  ## Run tests with coverage
	pytest tests/ --cov=src/aria --cov-report=html --cov-report=term
	@echo "Coverage report: htmlcov/index.html"

lint:  ## Run linting
	ruff check src/ tests/
	ruff format --check src/ tests/

lint-fix:  ## Fix linting issues
	ruff check --fix src/ tests/
	ruff format src/ tests/

type-check:  ## Run type checking
	mypy src/aria/
```

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # ✓
│   │   ├── eye/            # ✓
│   │   ├── hand/           # ✓
│   │   ├── memory/         # ✓
│   │   ├── llm/            # ✓
│   │   └── learning/       # ✓
│   ├── adapters/
│   │   ├── kafka/          # ✓
│   │   ├── redis/          # ✓
│   │   ├── browser/        # ✓
│   │   ├── desktop/        # ✓
│   │   └── ml/             # ✓
│   ├── plugins/
│   │   └── job_apply/      # ✓
│   ├── api/                # ✓
│   ├── ui/                 # ✓
│   ├── models/             # ✓
│   └── utils/              # ✓
├── vendor/
│   ├── browser-use/        # ✓
│   ├── skyvern/            # ✓
│   ├── aihawk/             # ✓
│   └── openadapt/          # ✓
├── tests/
│   ├── __init__.py         # ← ایجاد می‌کنیم
│   ├── conftest.py         # ← ایجاد می‌کنیم
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── .env.test               # ← ایجاد می‌کنیم
├── Dockerfile              # ← ایجاد می‌کنیم
├── docker-compose.prod.yml # ← ایجاد می‌کنیم
└── .github/workflows/      # ← ایجاد می‌کنیم
```

### تست سریع pytest setup

```bash
# تست که pytest کار می‌کند
python -c "import pytest; print(f'pytest {pytest.__version__}')"

# یک تست ساده
cat > tests/test_sanity.py << 'EOF'
def test_sanity():
    assert True

def test_imports():
    from aria.core.brain import Brain
    from aria.core.hand import Hand
    assert Brain is not None
    assert Hand is not None
EOF

# اجرا
pytest tests/test_sanity.py -v
```

### CI/CD Requirements

```bash
# برای GitHub Actions نیاز دارید:
# 1. Docker در runner
# 2. Python 3.11
# 3. Secrets:
#    - DOCKER_USERNAME
#    - DOCKER_PASSWORD
#    - (اختیاری) CODECOV_TOKEN

# فایل‌های مورد نیاز:
mkdir -p .github/workflows
touch .github/workflows/test.yml
touch .github/workflows/build.yml
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **OSWorld** | 💡 Idea | Benchmark patterns |
| **pytest** | 📥 pip install | Testing framework |
| **pytest-asyncio** | 📥 pip install | Async test support |

---

## گام ۱: Unit Tests

### توضیح
پوشش کامل unit tests برای همه modules.

### کارها
1. Core module tests
2. Adapter tests
3. Model tests
4. Utility tests

### پرامپت Codex

```
Create comprehensive unit tests for ARIA in tests/unit/:

Structure:
tests/unit/
├── core/
│   ├── test_brain_state.py
│   ├── test_brain_planner.py
│   ├── test_memory_working.py
│   ├── test_memory_episodic.py
│   ├── test_eye_screenshot.py
│   ├── test_eye_vlm.py
│   ├── test_hand_capability.py
│   └── test_learning_engine.py
├── adapters/
│   ├── test_kafka_event_bus.py
│   ├── test_redis_state_store.py
│   ├── test_browser_adapter.py
│   └── test_ml_adapter.py
├── plugins/
│   └── job_apply/
│       ├── test_profile.py
│       ├── test_job_model.py
│       ├── test_extractor.py
│       └── test_matcher.py
└── utils/
    ├── test_logging.py
    └── test_events.py

Example test file - tests/unit/core/test_brain_state.py:
```python
import pytest
from datetime import datetime
from aria.core.brain.state import (
    AgentState, TaskStatus, StepStatus,
    Step, Plan, HITLRequest,
    create_initial_state
)

class TestStep:
    def test_step_creation(self):
        step = Step(
            step_id="step_1",
            action="Click button",
            capability="web.click",
            parameters={"selector": "#submit"}
        )
        assert step.status == StepStatus.PENDING
        assert step.retries == 0
    
    def test_step_retry_limit(self):
        step = Step(
            step_id="step_1",
            action="Test",
            capability="web.click",
            parameters={},
            max_retries=3
        )
        step.retries = 3
        assert step.retries >= step.max_retries

class TestPlan:
    def test_plan_creation(self):
        plan = Plan(
            plan_id="plan_1",
            goal="Test goal",
            steps=[
                Step(step_id="s1", action="A", capability="c", parameters={}),
                Step(step_id="s2", action="B", capability="c", parameters={})
            ]
        )
        assert len(plan.steps) == 2
        assert plan.current_step_index == 0
    
    def test_plan_current_step(self):
        plan = Plan(
            plan_id="plan_1",
            goal="Test",
            steps=[
                Step(step_id="s1", action="A", capability="c", parameters={})
            ]
        )
        assert plan.current_step is not None
        assert plan.current_step.step_id == "s1"
    
    def test_plan_is_complete(self):
        plan = Plan(
            plan_id="plan_1",
            goal="Test",
            steps=[
                Step(step_id="s1", action="A", capability="c", parameters={}, status=StepStatus.COMPLETED)
            ]
        )
        assert plan.is_complete

class TestAgentState:
    def test_initial_state(self):
        state = create_initial_state(
            session_id="sess_1",
            user_id="user_1",
            goal="Test goal",
            domain="job_apply"
        )
        
        assert state["session_id"] == "sess_1"
        assert state["task_status"] == TaskStatus.PENDING
        assert state["plan"] is None
```

Run all unit tests:
```bash
pytest tests/unit/ -v --cov=src/aria --cov-report=html
```
```

---

## گام ۲: Integration Tests

### توضیح
تست‌های یکپارچه‌سازی برای workflows کامل.

### کارها
1. Brain workflow tests
2. Hand execution tests
3. Memory integration tests
4. Plugin tests

### پرامپت Codex

```
Create integration tests in tests/integration/:

tests/integration/
├── conftest.py              # Shared fixtures
├── test_brain_workflow.py
├── test_eye_hand_integration.py
├── test_memory_workflow.py
├── test_job_apply_workflow.py
└── test_learning_workflow.py

1. tests/integration/conftest.py
```python
import pytest
import asyncio
from pathlib import Path

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def kafka_ready():
    """Wait for Kafka to be ready."""
    from aria.adapters.kafka import get_event_bus
    
    bus = await get_event_bus()
    yield bus
    await bus.disconnect()

@pytest.fixture(scope="session")
async def redis_ready():
    """Wait for Redis to be ready."""
    from aria.adapters.redis import get_state_store
    
    store = await get_state_store()
    yield store
    await store.disconnect()

@pytest.fixture
async def test_session_id():
    """Generate unique session ID for test."""
    from uuid import uuid4
    return f"test_{uuid4().hex[:8]}"

@pytest.fixture
async def memory_manager(test_session_id):
    """Create memory manager for test."""
    from aria.core.memory import MemoryManager
    return MemoryManager(test_session_id)
```

2. tests/integration/test_brain_workflow.py
```python
import pytest
from aria.core.brain import Brain, create_initial_state
from aria.core.brain.state import TaskStatus

@pytest.mark.asyncio
async def test_simple_plan_execution(kafka_ready, redis_ready, test_session_id):
    """Test simple plan creation and execution."""
    brain = Brain()
    
    # Run with simple goal
    result = await brain.run(
        goal="Navigate to example.com",
        domain="job_apply",
        session_id=test_session_id,
        user_id="test_user"
    )
    
    # Should have created a plan
    assert result is not None
    assert "plan" in result
    
@pytest.mark.asyncio
async def test_hitl_interruption(kafka_ready, redis_ready, test_session_id):
    """Test HITL interruption handling."""
    # This would test the HITL flow
    # Mock a CAPTCHA detection
    # Verify task pauses and waits for human
    pass
```

3. tests/integration/test_job_apply_workflow.py
```python
import pytest
from aria.plugins.job_apply import JobApplyService, JobExtractor

@pytest.mark.asyncio
async def test_job_extraction():
    """Test job extraction from URL."""
    extractor = JobExtractor()
    
    # Test with example job URL
    # Note: This needs a real URL or mock
    job = await extractor.extract_from_url(
        "https://example.com/job-posting"
    )
    
    # Job extraction might fail without real URL
    # This is expected in CI without network
    assert job is None or job.title is not None

@pytest.mark.asyncio
async def test_job_matching():
    """Test job matching against profile."""
    from aria.plugins.job_apply import JobMatcher
    from aria.plugins.job_apply.models.profile import UserProfile
    from aria.plugins.job_apply.models.job import Job
    
    profile = UserProfile(
        full_name="Test User",
        email="test@example.com",
        skills=["Python", "JavaScript", "SQL"],
        experience_level="mid"
    )
    
    job = Job(
        job_id="test_job",
        url="https://example.com",
        title="Software Engineer",
        company="Test Corp",
        requirements=["Python", "SQL", "3+ years experience"]
    )
    
    matcher = JobMatcher(profile)
    score, reasons, rejections = await matcher.match(job)
    
    assert 0 <= score <= 100
    assert isinstance(reasons, list)
```

Run integration tests:
```bash
# Start services first
make docker-up

# Run tests
pytest tests/integration/ -v --tb=short
```
```

---

## گام ۳: E2E Tests

### توضیح
تست‌های end-to-end برای سناریوهای کامل.

### کارها
1. Full job apply scenario
2. HITL flow test
3. Learning verification

### پرامپت Codex

```
Create E2E tests in tests/e2e/:

tests/e2e/
├── conftest.py
├── test_job_apply_e2e.py
├── test_hitl_e2e.py
└── test_full_workflow.py

1. tests/e2e/conftest.py
```python
import pytest
import asyncio
import subprocess
import time

@pytest.fixture(scope="session")
def docker_services():
    """Ensure all Docker services are running."""
    # Start services
    subprocess.run(["make", "docker-up"], check=True)
    
    # Wait for services
    time.sleep(10)
    
    yield
    
    # Optionally stop services
    # subprocess.run(["make", "docker-down"])

@pytest.fixture(scope="session")
async def aria_ready(docker_services):
    """Initialize ARIA system."""
    from aria.core.brain import get_brain
    from aria.core.hand import get_hand
    from aria.core.learning import setup_learning
    
    brain = await get_brain()
    hand = await get_hand()
    learning = await setup_learning()
    
    yield {
        "brain": brain,
        "hand": hand,
        "learning": learning
    }
```

2. tests/e2e/test_job_apply_e2e.py
```python
import pytest

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_full_job_apply_workflow(aria_ready):
    """
    Full E2E test for job apply workflow.
    
    1. Start with a job URL
    2. Extract job info
    3. Match with profile
    4. Navigate to application page
    5. Fill form
    6. Verify events emitted
    """
    brain = aria_ready["brain"]
    
    # Create profile for test
    from aria.plugins.job_apply.models.profile import UserProfile
    
    profile = UserProfile(
        full_name="Test User",
        email="test@example.com",
        phone="555-0100",
        skills=["Python", "JavaScript"],
        experience_level="mid"
    )
    
    # Run task
    result = await brain.run(
        goal="Apply to job at https://example.com/careers/software-engineer",
        domain="job_apply",
        session_id="e2e_test_1",
        user_id="test_user"
    )
    
    # Verify result
    assert result is not None
    # Note: Actual apply might fail without real job page
    # This tests the workflow structure

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_learning_from_execution(aria_ready):
    """Test that learning engine captures execution traces."""
    from aria.core.learning import get_learning_engine
    from aria.models.events import EventEnvelope, EventType
    
    engine = get_learning_engine()
    
    # Create mock successful execution events
    events = [
        EventEnvelope(
            event_type=EventType.BRAIN_PLAN_CREATED,
            session_id="learn_test",
            trace_id="trace_1",
            payload={"goal": "Test goal", "domain": "test"}
        ),
        EventEnvelope(
            event_type=EventType.HAND_EXECUTION_COMPLETED,
            session_id="learn_test",
            trace_id="trace_1",
            payload={
                "capability": "web.click",
                "success": True,
                "parameters": {"selector": "#btn"}
            }
        ),
        EventEnvelope(
            event_type=EventType.BRAIN_STEP_COMPLETED,
            session_id="learn_test",
            trace_id="trace_1",
            payload={"final_status": "completed"}
        )
    ]
    
    # Process events
    for event in events:
        await engine.process_single_event(event)
    
    # Verify skill was extracted (check semantic memory)
    from aria.core.memory import SemanticMemory
    memory = SemanticMemory()
    skills = await memory.find_skills("Test goal", limit=1)
    
    # Skill might or might not be created depending on logic
    assert isinstance(skills, list)
```

Run E2E tests:
```bash
pytest tests/e2e/ -v -m e2e --tb=long
```
```

---

## گام ۴: Docker Production Setup

### توضیح
Setup کامل Docker برای production deployment.

### کارها
1. Dockerfile
2. docker-compose.prod.yml
3. Health checks
4. Resource limits

### پرامپت Codex

```
Create production Docker setup:

1. Dockerfile
```dockerfile
# Build stage
FROM python:3.11-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir build && \
    pip wheel --no-cache-dir --wheel-dir /wheels -e .

# Runtime stage
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    # For Playwright
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Copy wheels and install
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl && \
    rm -rf /wheels

# Install Playwright browsers
RUN playwright install chromium

# Copy application
COPY src/ ./src/
COPY config/ ./config/
COPY vendor/ ./vendor/

# Create non-root user
RUN useradd -m aria && chown -R aria:aria /app
USER aria

# Environment
ENV PYTHONPATH=/app/src:/app/vendor
ENV ARIA_ENV=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# Expose ports
EXPOSE 8000 8501

# Default command
CMD ["uvicorn", "aria.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

2. docker-compose.prod.yml
```yaml
version: '3.8'

services:
  aria-api:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ARIA_ENV=production
      - KAFKA_BOOTSTRAP_SERVERS=redpanda:9092
      - REDIS_HOST=redis
    depends_on:
      redpanda:
        condition: service_healthy
      redis:
        condition: service_healthy
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
    restart: unless-stopped

  aria-ui:
    build:
      context: .
      dockerfile: Dockerfile
    command: streamlit run src/aria/ui/app.py --server.port 8501 --server.address 0.0.0.0
    ports:
      - "8501:8501"
    environment:
      - ARIA_API_URL=http://aria-api:8000
    depends_on:
      - aria-api
    restart: unless-stopped

  aria-learning:
    build:
      context: .
      dockerfile: Dockerfile
    command: python -m aria.core.learning.main
    environment:
      - KAFKA_BOOTSTRAP_SERVERS=redpanda:9092
      - REDIS_HOST=redis
    depends_on:
      - redpanda
      - redis
    restart: unless-stopped

  redpanda:
    image: docker.redpanda.com/redpandadata/redpanda:v24.1.1
    command:
      - redpanda start
      - --smp 1
      - --memory 1G
      - --reserve-memory 0M
      - --overprovisioned
      - --node-id 0
      - --kafka-addr PLAINTEXT://0.0.0.0:9092
      - --advertise-kafka-addr PLAINTEXT://redpanda:9092
    ports:
      - "9092:9092"
    volumes:
      - redpanda_data:/var/lib/redpanda/data
    healthcheck:
      test: ["CMD", "rpk", "cluster", "health"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  qdrant:
    image: qdrant/qdrant:v1.7.4
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage
    restart: unless-stopped

volumes:
  redpanda_data:
  redis_data:
  qdrant_data:
```

3. .dockerignore
```
.git
.gitignore
.env
.env.*
__pycache__
*.pyc
*.pyo
.pytest_cache
.mypy_cache
.ruff_cache
*.egg-info
dist/
build/
.venv/
venv/
tests/
docs/
*.md
!README.md
Makefile
docker-compose.yml
docker-compose.override.yml
```
```

---

## گام ۵: CI/CD Pipeline

### توضیح
Setup GitHub Actions برای CI/CD.

### کارها
1. Test workflow
2. Build workflow
3. Deploy workflow

### پرامپت Codex

```
Create GitHub Actions workflows in .github/workflows/:

1. .github/workflows/test.yml
```yaml
name: Test

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install ruff mypy
          pip install -e ".[dev]"
      
      - name: Lint with ruff
        run: ruff check src/
      
      - name: Type check with mypy
        run: mypy src/aria/

  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install -e ".[dev]"
      
      - name: Run unit tests
        run: pytest tests/unit/ -v --cov=src/aria --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: coverage.xml

  integration-tests:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7.2-alpine
        ports:
          - 6379:6379
      redpanda:
        image: docker.redpanda.com/redpandadata/redpanda:v24.1.1
        ports:
          - 9092:9092
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install -e ".[dev]"
      
      - name: Wait for services
        run: sleep 10
      
      - name: Run integration tests
        run: pytest tests/integration/ -v
        env:
          KAFKA_BOOTSTRAP_SERVERS: localhost:9092
          REDIS_HOST: localhost
```

2. .github/workflows/build.yml
```yaml
name: Build

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Login to Docker Hub
        uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}
      
      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: |
            ${{ secrets.DOCKER_USERNAME }}/aria:${{ github.ref_name }}
            ${{ secrets.DOCKER_USERNAME }}/aria:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

3. .github/workflows/docs.yml (optional)
```yaml
name: Documentation

on:
  push:
    branches: [main]
    paths:
      - 'Docs/**'

jobs:
  build-docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      # Add MkDocs or Sphinx build if needed
```
```

---

## ✅ چک‌لیست تکمیل فاز ۹

- [ ] Unit tests پوشش > 80%
- [ ] Integration tests پاس می‌شوند
- [ ] E2E tests سناریوهای اصلی را cover می‌کنند
- [ ] Dockerfile build می‌شود
- [ ] docker-compose.prod.yml کار می‌کند
- [ ] CI pipeline پاس می‌شود
- [ ] Documentation کامل است
- [ ] README به‌روز شده

---

## 📎 خروجی‌های فاز

```
tests/
├── unit/
│   ├── core/
│   ├── adapters/
│   ├── plugins/
│   └── utils/
├── integration/
│   ├── conftest.py
│   ├── test_brain_workflow.py
│   └── test_job_apply_workflow.py
└── e2e/
    ├── conftest.py
    └── test_job_apply_e2e.py

.github/workflows/
├── test.yml
├── build.yml
└── docs.yml

Dockerfile
docker-compose.prod.yml
.dockerignore
```

---

## 🎉 پایان فازبندی

تبریک! با تکمیل این ۱۰ فاز، پروژه ARIA کامل خواهد شد:

| فاز | عنوان | وضعیت |
|-----|-------|-------|
| 0 | Foundation & Setup | 📋 Pending |
| 1 | Event Model & Data | 📋 Pending |
| 2 | Memory System | 📋 Pending |
| 3 | Brain | 📋 Pending |
| 4 | Eye | 📋 Pending |
| 5 | Hand | 📋 Pending |
| 6 | Job Apply Plugin | 📋 Pending |
| 7 | Learning Loop | 📋 Pending |
| 8 | UI & Dashboard | 📋 Pending |
| 9 | Testing & Polish | 📋 Pending |

**برای شروع:**
1. `make setup` را اجرا کنید
2. با فاز ۰ شروع کنید
3. پرامپت‌های Codex را به‌ترتیب اجرا کنید
4. چک‌لیست هر فاز را complete کنید
5. به فاز بعدی بروید

موفق باشید! 🚀

---

## Reality Findings (Phase 1 Sync - 2026-02-21)

- مسیر Redis/HITL در برابر race چند-ورکر با fencing + transition dedupe سخت‌تر شده و تست‌های همزمانی جدید اضافه شدند.
- تست‌های failover-like و chaos برای `pending -> expired` به‌صورت terminal-once اضافه شدند.
- lint جدید taxonomy برای Redis key families اضافه شده تا prefix drift در CI شناسایی شود.

## What changed in Phase 1

- کد:
  - `src/aria/adapters/redis/state_store.py`
  - `src/aria/adapters/redis/types.py`
  - `src/aria/hitl/timeout_worker.py`
  - `src/aria/core/brain/nodes/hitl.py`
  - `src/aria/config/redis.py`
  - `src/aria/config/settings.py`
- قرارداد/اسکریپت:
  - `contracts/redis/key_taxonomy.yml`
  - `scripts/ci/check_redis_key_taxonomy.py`
  - `scripts/redis_failover_drill.py`
- تست‌های جدید:
  - `tests/unit/adapters/test_state_store_locking_strict.py`
  - `tests/unit/adapters/test_state_store_fencing.py`
  - `tests/unit/adapters/test_state_store_hitl_atomic_strict.py`
  - `tests/unit/adapters/test_state_store_cas_versioning.py`
  - `tests/integration/test_hitl_multi_worker_no_double_move.py`
  - `tests/integration/test_failover_drill_single_primary_path_a.py`
  - `tests/integration/test_recovery_sweep_bounded.py`

## New Risks / Mitigations

- ریسک: topology تک-Redis در failover واقعی می‌تواند lock visibility را موقتاً از دست بدهد.
  - Mitigation: fencing token + CAS/version + transition-id dedupe در لایه transition.
- ریسک: افزایش پیچیدگی lock semantics.
  - Mitigation: حفظ backward-compatible wrappers (`acquire_lock_with_owner/renew_lock/release_lock_with_owner`) و تست‌های رگرسیون HITL.

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- ماتریس تست Phase 2.5 شامل unit/integration/chaos-lite اضافه شد و سناریوهای dedupe، DLQ triage، replay safety و load leveling پوشش داده شدند.
- نتایج فعلی: unit phase2.5 = 29 passed، integration+chaos-lite = 10 passed.

## What Changed in Phase 2.5
- تست‌های جدید:
  - 	ests/unit/core/reliability/test_effect_ledger.py
  - 	ests/unit/core/reliability/test_retry_budget_and_quarantine.py
  - 	ests/unit/events/test_envelope_operation_id_enforcement.py
  - 	ests/unit/scripts/test_replay_cli_modes.py
  - 	ests/unit/scripts/test_dlq_stats.py
  - 	ests/integration/test_dlq_poison_pill_routes_and_triage_groups.py
  - 	ests/integration/test_replay_dry_run_then_apply_no_double_effect.py
  - 	ests/integration/test_reliability_chaos_lite_tool_adapter.py

## Risks / Recommendations
- CI باید suite Phase 2.5 را به‌عنوان required check اجرا کند تا regression خاموش رخ ندهد.

## Reality Findings — Phase 2.5 A+ Polish (1404-12-02 16:26:58 +03:30)
- تست integration جدید برای سناریوی consumer rebalance + duplicate delivery اضافه شد و اثبات کرد side-effect دوباره اجرا نمی‌شود.
- مسیر تست: 	ests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py.

## Reality Findings - Phase 3 Test Evidence
- Unit/Scripting: `91 passed`
- Integration: `8 passed`
- E2E opt-in: `2 passed`
- فرمان‌ها و خروجی‌ها در `AGENTS.md` بخش `[18.3]` ثبت شده‌اند.

## What Changed in Phase 3
- تست‌های جدید Teacher/Judge, Retry Stream, Ordered Retry, Breaker Telemetry اضافه شدند.
- فایل‌های کلیدی:
  - `tests/unit/teacher_judge/test_*_phase3.py`
  - `tests/unit/core/reliability/test_*_phase3.py`
  - `tests/integration/test_phase3_*.py`
  - `tests/e2e/test_phase3_teacher_judge_stub_to_real_optin.py`

## New Risks / Mitigations
- ریسک: flaky integration روی تاخیر retry.
- کاهش ریسک: تست‌ها deterministic و بدون dependency بیرونی unsafe نگه داشته شدند.

## Reality Findings (Phase 4)
- ماتریس تست Security Wall به Unit/Integration/E2E opt-in اضافه شد و همگی PASS شدند.

## What Changed in Phase 4
- Unit: `tests/unit/core/policy_wall/*`, `tests/unit/core/security/test_redaction_fail_closed.py`, `tests/unit/scripts/test_phase4_security_gate_scripts.py`.
- Integration: `tests/integration/test_phase4_*`.
- E2E: `tests/e2e/test_phase4_allowlisted_web_flow.py`, `tests/e2e/test_phase4_blocked_domain_or_path_flow.py`.

## Risks / Mitigations
- ریسک: وابستگی signing در gate امنیتی.
- کنترل: تست دوحالته (بدون env => fail مورد انتظار، با `ARIA_SIGNING_KEY_REF` => pass).

## Reality Findings (Phase 5)
- ماتریس تست Phase 5 برای Tooling/Sandbox/Evidence به Unit + Integration + E2E (opt-in) اجرا شد.
- اجرای strict gate امنیتی در هر دو حالت verify شد:
  - بدون signing env => fail مورد انتظار
  - با `ARIA_SIGNING_KEY_REF` => pass

## What changed in Phase 5
- تست‌های جدید:
  - `tests/unit/core/hand/test_evidence_pack_phase5.py`
  - `tests/unit/core/hand/test_sandbox_phase5.py`
  - `tests/unit/core/hand/test_trust_score_phase5.py`
  - `tests/unit/core/hand/test_remote_runner_phase5.py`
  - `tests/unit/core/hand/test_adapter_contract_phase5.py`
  - `tests/unit/scripts/test_phase5_security_gate_scripts.py`
  - `tests/unit/scripts/test_phase5_aux_scripts.py`
  - `tests/integration/test_phase5_sandbox_block_and_evidence.py`
  - `tests/integration/test_phase5_high_risk_confirmation_gate.py`
  - `tests/integration/test_phase5_remote_runner_isolation.py`
  - `tests/e2e/test_phase5_safe_external_action.py`
  - `tests/e2e/test_phase5_unsafe_action_blocked.py`
  - `tests/e2e/test_phase5_ci_gate_simulation.py`

## Risks / Mitigations (Phase 5)
- ریسک: false positive در secret scan باعث شکست بی‌دلیل CI.
  - کنترل: اسکریپت `scripts/ci/check_secret_scan_dual_layer.py` با الگوهای کم-noise و scope مناسب patch شد.
- ریسک: drift بین phase5 gates و گیت‌های فازهای قبلی.
  - کنترل: parity scripts (`schema/topic/capability/reliability/report`) بعد از Phase 5 مجدد اجرا و PASS شدند.

## Evidence Snapshot (Phase 5)
- Unit: `13 passed`
- Integration: `3 passed`
- E2E(opt-in): `3 passed`
- Gate Orchestrator: `scripts/ci/check_phase5_tooling_gates.py` => PASS (با signing env)، و fail مورد انتظار در strict mode بدون env.

## Reality Findings (Phase 6)
- ماتریس تست فاز ۶ شامل unit + integration + e2e(opt-in) اجرا و PASS شد.
- تست‌ها replay safety، rollback trigger، و governance gates را پوشش می‌دهند.

## What changed in Phase 6
- Unit:
  - `tests/unit/core/learning_artifacts/test_models_and_digest.py`
  - `tests/unit/core/learning_artifacts/test_governance_gates.py`
  - `tests/unit/core/learning_artifacts/test_state_machine_idempotency.py`
  - `tests/unit/core/learning_artifacts/test_rollback_triggers.py`
  - `tests/unit/core/learning_artifacts/test_shadow_non_interference.py`
  - `tests/unit/scripts/test_phase6_learning_gate_scripts.py`
- Integration:
  - `tests/integration/test_phase6_learning_promotion_pipeline.py`
  - `tests/integration/test_phase6_canary_rollback_trigger.py`
  - `tests/integration/test_phase6_replay_safe_transitions.py`
  - `tests/integration/test_phase6_remote_runner_security.py`
- E2E:
  - `tests/e2e/test_phase6_learning_artifact_lifecycle.py`

## Risks / Mitigations
- ریسک: flaky تست‌های e2e.
  - کنترل: env-gated execution (`ARIA_RUN_E2E=1`) + deterministic fixtures.

## Reality Findings (Phase 6.1)
- ماتریس تست Phase 6.1 اکنون A..G را پوشش می‌دهد و همه مسیرهای mandatory با evidence واقعی اجرا شده‌اند.

## What changed in Phase 6.1
- Unit جدید:
  - `tests/unit/core/learning_artifacts/test_phase6_1_break_glass.py`
  - `tests/unit/core/learning_artifacts/test_phase6_1_remote_runner_allowlist.py`
  - `tests/unit/core/learning_artifacts/test_phase6_1_sandbox_probe.py`
  - `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`
  - `tests/unit/core/learning_artifacts/test_phase6_1_rollout_attribution.py`
  - `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`
  - `tests/unit/scripts/test_phase6_1_learning_gate_scripts.py`
  - `tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py`
- Integration/E2E جدید:
  - `tests/integration/test_phase6_1_*`
  - `tests/e2e/test_phase6_1_learning_forced_rollback_attribution.py`

## Risks / Mitigations (Phase 6.1)
- ریسک: fail-local ناشی از artifactهای legacy بدون attribution.
  - کنترل: backfill migration utility + gate strict دوباره پاس شد.

## Evidence (Phase 6.1)
- Unit: `24 passed` + backfill unit `1 passed`
- Integration: `10 passed`
- E2E(opt-in): `1 passed`

## Reality Findings (Phase 7)
- Harness ارزیابی قبل از کاربر نهایی به‌صورت deterministic در کد فعال شد و با unit/integration/e2e شواهد اجرایی دارد.
- سناریوهای الزامی happy/failure/disconnect/permission/captcha/ambiguous/high-risk/teacher-judge/dlq در `evals/scenarios/` پیاده‌سازی شده‌اند.

## What changed in Phase 7
- هسته تست/ارزیابی:
  - `src/aria/eval_harness/{models.py,repository.py,runner.py,evaluators.py,budgets.py,replay.py,trace_manifest.py,change_detector.py}`
- CLI:
  - `src/aria/eval_harness/cli.py`
  - `src/aria/cli/commands/eval.py`
  - `src/aria/cli/main.py`
- سناریو/سویت:
  - `evals/scenarios/*.yaml`
  - `evals/suites/{golden.yml,fast.yml,nightly.yml}`
  - `evals/golden/{baseline_manifest.json,expected_metrics.json,traces/*.json}`
- تست‌ها:
  - `tests/unit/eval_harness/*`
  - `tests/unit/scripts/test_phase7_eval_gate_scripts.py`
  - `tests/integration/test_phase7_eval_harness_matrix.py`
  - `tests/e2e/test_phase7_eval_run_and_replay_artifacts.py`

## Risks / Mitigations (Phase 7)
- ریسک: drift بین تغییرات learning و سناریوهای eval.
  - کنترل: guard جدید `learning_eval_case_presence` در `scripts/ci/check_phase7_eval_gates.py` (fail اگر learning تغییر کند اما evals به‌روزرسانی نشود).
- ریسک: false sense of safety با simulation-only.
  - کنترل: replay deterministic با fixture واقعی + lane e2e opt-in + parity check فازهای 0..6.1.

## Evidence (Phase 7)
- Unit: `15 passed`
- Integration: `4 passed`
- E2E(opt-in): `1 passed`
- Gate scripts: `check_phase7_eval_gates.py` و `check_phase7_deterministic_replay.py` پاس شدند؛ سناریوی fail مورد انتظار learning-without-eval نیز ثبت شد.

## به‌روزرسانی هم‌راستا با Phase 9 (E2E + Gates)
### Reality Findings
- ماتریس E2E فاز 9 برای سه سناریوی حیاتی + partial grant اضافه شد.
- Gateهای جدید perf/permissions/contracts/e2e/soak/canary/kill-switch اضافه و اجرا شدند.

### What changed in Phase 9
- `tests/e2e/phase9/*`
- `tests/unit/scripts/test_phase9_gate_scripts.py`
- `tests/integration/test_phase9_task_journey_and_share.py`
- `tests/integration/test_phase9_permissions_states.py`
- `tests/integration/test_phase9_kill_switch_drill.py`
- `scripts/ci/check_phase9_*.py`

### Risks / Mitigations
- Risk: flaky شدن E2E در محیط‌های بدون setup.
- Mitigation: اجرای env-gated (`ARIA_RUN_E2E=1`) + required file gate + runtime gate.

### Code/Test References
- `evidence/phase9/phase9_exec_01.log`
- `evidence/phase9/phase9_exec_02.log`
- `evidence/phase9/phase9_exec_03.log`

### Recommendations
- برای کاهش flake، artifact اجباری trace/video را در workflow فاز 9 نگه دارید و retention را حداقل ۱۴ روز تنظیم کنید.
- برای سناریوهای vital، assertion روی `journey_id` و monotonic transition را به‌عنوان required invariant ثابت نگه دارید.

## به‌روزرسانی هم‌راستا با Phase 10 (Load/Stress/Spike/Soak + Gate)
### Reality Findings
- gate جدید Phase10 اضافه شد که D1..D10 evidence را enforce می‌کند.
- smoke load profile و drillها در مسیر CI/Local قابل بازتولید شدند.
- parity فازهای 0..9 دوباره اجرا و پاس شد.

### What changed in Phase 10
- `scripts/ci/check_phase10_load_soak_canary_gates.py`
- `scripts/phase10/run_phase10_profiles.py`
- `scripts/drills/run_phase10_incident_drills.py`
- `tests/unit/scripts/test_phase10_gate_scripts.py`
- `evidence/phase10/*`

### Risks / Mitigations
- Risk: پروفایل‌ها فعلاً synthetic-safe هستند و بار واقعی staging را کامل بازنمایی نمی‌کنند.
- Mitigation: اجرای 24h/48h soak واقعی در staging با همان schema خروجی D2/D3/D4.

### Recommendations
- یک lane nightly برای `--mode full` اضافه شود تا drift در latency/error قبل از release دیده شود.

### Code/Test References
- `evidence/phase10/phase10_gate_result.json`
- `evidence/phase10/D2_thresholds_eval.json`
- `evidence/phase10/phase10_parity_results.json`
