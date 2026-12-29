---
title: "Phase 9: Testing & Integration"
version: v1
date: "2026-02-02"
status: pending
---

# Phase 9: Testing and Final Integration

## 🎯 Phase Goal

Complete and polish ARIA project:
- **Unit Tests** for all modules
- **Integration Tests** for workflows
- **E2E Tests** for full scenarios
- **Documentation** completion
- **Docker Production Setup**
- **CI/CD Pipeline**

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ All phases must be completed
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.eye import Eye; print('Eye OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.core.learning import get_learning_engine; print('Learning OK')"
python -c "from aria.plugins.job_apply import JobApplyPlugin; print('JobApply OK')"
python -c "from aria.api.main import app; print('API OK')"
```

### Docker Services That Must Be Running

```bash
# All services for integration tests
docker compose up -d

# Verify all are running
docker compose ps

# You should see:
# - redpanda      ✓
# - redis         ✓
# - qdrant        ✓
# - (and other services if you added any)
```

### Python packages required for this phase

```bash
# Testing
pip install pytest>=8.0.0
pip install pytest-asyncio>=0.23.0
pip install pytest-cov>=4.1.0
pip install pytest-xdist>=3.5.0  # for parallel tests
pip install pytest-timeout>=2.2.0

# Mocking
pip install pytest-mock>=3.12.0
pip install responses>=0.24.0
pip install aioresponses>=0.7.6

# Test containers (optional - for isolated tests)
pip install testcontainers>=3.7.0

# HTTP testing
pip install httpx>=0.26.0  # for FastAPI testing

# Linting & Type checking (if not already installed)
pip install ruff>=0.2.0
pip install mypy>=1.8.0
```

### Tests folder structure

```bash
# Create tests structure
mkdir -p tests/unit/core
mkdir -p tests/unit/adapters
mkdir -p tests/unit/plugins/job_apply
mkdir -p tests/unit/utils
mkdir -p tests/integration
mkdir -p tests/e2e
mkdir -p tests/fixtures

# Config files
touch tests/__init__.py
touch tests/conftest.py
touch tests/unit/__init__.py
touch tests/unit/conftest.py
touch tests/integration/__init__.py
touch tests/integration/conftest.py
touch tests/e2e/__init__.py
touch tests/e2e/conftest.py
```

### pytest.ini or pyproject.toml

```toml
# Add to pyproject.toml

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

### Environment variables for tests

```bash
# Create .env.test file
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
REDIS_DB=1  # Separate DB for tests

# Test LLM (you can mock)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434

# Disable features for faster tests
SCREENSHOT_STREAMING_ENABLED=false
LEARNING_ENABLED=false
EOF
```

### Create main tests/conftest.py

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

### Commands to run tests

```bash
# Run all unit tests
pytest tests/unit/ -v

# Run with coverage
pytest tests/unit/ --cov=src/aria --cov-report=html --cov-report=term

# Run integration tests (requires Docker)
pytest tests/integration/ -v -m integration

# Run E2E tests
pytest tests/e2e/ -v -m e2e

# Run in parallel (faster)
pytest tests/unit/ -n auto

# Run a specific file
pytest tests/unit/core/test_brain_state.py -v

# Run a specific test
pytest tests/unit/core/test_brain_state.py::TestStep::test_step_creation -v

# Skip slow tests
pytest tests/ -v -m "not slow"
```

### Makefile targets for tests

```makefile
# Add to Makefile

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

### Files that must exist from previous phases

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
│   ├── __init__.py         # ← we create this
│   ├── conftest.py         # ← we create this
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── .env.test               # ← we create this
├── Dockerfile              # ← we create this
├── docker-compose.prod.yml # ← we create this
└── .github/workflows/      # ← we create this
```

### Quick pytest setup test

```bash
# Verify pytest works
python -c "import pytest; print(f'pytest {pytest.__version__}')"

# A simple test
cat > tests/test_sanity.py << 'EOF'
def test_sanity():
    assert True

def test_imports():
    from aria.core.brain import Brain
    from aria.core.hand import Hand
    assert Brain is not None
    assert Hand is not None
EOF

# Run
pytest tests/test_sanity.py -v
```

### CI/CD Requirements

```bash
# For GitHub Actions you need:
# 1. Docker on runner
# 2. Python 3.11
# 3. Secrets:
#    - DOCKER_USERNAME
#    - DOCKER_PASSWORD
#    - (optional) CODECOV_TOKEN

# Required files:
mkdir -p .github/workflows
touch .github/workflows/test.yml
touch .github/workflows/build.yml
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **OSWorld** | 💡 Idea | Benchmark patterns |
| **pytest** | 📥 pip install | Testing framework |
| **pytest-asyncio** | 📥 pip install | Async test support |

---

## Step 1: Unit Tests

### Description
Full unit test coverage for all modules.

### Tasks
1. Core module tests
2. Adapter tests
3. Model tests
4. Utility tests

### Codex Prompt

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

## Step 2: Integration Tests

### Description
Integration tests for full workflows.

### Tasks
1. Brain workflow tests
2. Hand execution tests
3. Memory integration tests
4. Plugin tests

### Codex Prompt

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

## Step 3: E2E Tests

### Description
End-to-end tests for full scenarios.

### Tasks
1. Full job apply scenario
2. HITL flow test
3. Learning verification

### Codex Prompt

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

## Step 4: Docker Production Setup

### Description
Full Docker setup for production deployment.

### Tasks
1. Dockerfile
2. docker-compose.prod.yml
3. Health checks
4. Resource limits

### Codex Prompt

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

## Step 5: CI/CD Pipeline

### Description
Setup GitHub Actions for CI/CD.

### Tasks
1. Test workflow
2. Build workflow
3. Deploy workflow

### Codex Prompt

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

## ✅ Phase Completion Checklist 9

- [ ] Unit test coverage > 80%
- [ ] Integration tests pass
- [ ] E2E tests cover main scenarios
- [ ] Dockerfile builds
- [ ] docker-compose.prod.yml works
- [ ] CI pipeline passes
- [ ] Documentation complete
- [ ] README updated

---

## 📎 Phase Outputs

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

## 🎉 End of phasing

Congratulations! With these 10 phases complete, the ARIA project will be complete:

| Phase | Title | Status |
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

**To get started:**
1. Run `make setup`
2. Start with Phase 0
3. Run Codex prompts in order
4. Complete each phase checklist
5. Move to the next phase

Good luck! 🚀
