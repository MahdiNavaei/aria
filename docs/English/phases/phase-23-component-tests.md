---
title: "Phase 23: Component Tests — Complete tests"
version: v1
date: "2026-02-04"
status: pending
priority: high
---

# Phase 23: Component Tests (Test Completion)

## 🎯 Phase Goal

تکمیل تست‌های کامپوننت‌ها — Unit و Integration:
- **Shared Fixtures و Factories**
- **Unit Tests** برای همه modules
- **Integration Tests** برای API و flows
- **Test Coverage** هدف: 70%+

> 🧪 **اهمیت:** بدون تست‌های جامع، نمی‌توانیم با اطمینان deploy کنیم.

## 📋 ساختار تست‌ها

```
tests/
├── conftest.py              # Shared fixtures
├── factories/               # Test factories
│   ├── __init__.py
│   ├── user_factory.py
│   ├── job_factory.py
│   └── event_factory.py
├── unit/
│   ├── safety/
│   ├── brain/
│   ├── memory/
│   ├── learning/
│   ├── adapters/
│   ├── plugins/
│   ├── schemas/
│   ├── outcomes/
│   ├── matching/
│   └── events/
├── integration/
│   ├── test_brain_hand.py
│   ├── test_api_endpoints.py
│   ├── test_job_apply_flow.py
│   └── test_memory_persistence.py
└── fixtures/
    ├── sample_resume.pdf
    ├── sample_jd.json
    └── mock_responses/
```

## Required packages

```bash
pip install pytest>=7.4.0
pip install pytest-asyncio>=0.21.0
pip install pytest-cov>=4.1.0
pip install factory-boy>=3.3.0
pip install faker>=20.0.0
pip install respx>=0.20.0
pip install aioresponses>=0.7.0
pip install freezegun>=1.2.0
```

---

## Step ۱: Shared Fixtures

```python
# tests/conftest.py
"""
Shared pytest fixtures for ARIA tests.
"""

import asyncio
import pytest
from datetime import datetime
from typing import AsyncGenerator

import redis.asyncio as redis


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def redis_client() -> AsyncGenerator[redis.Redis, None]:
    """Provide Redis client for tests."""
    client = redis.from_url("redis://localhost:6379/15")  # Test DB
    await client.flushdb()
    yield client
    await client.flushdb()
    await client.close()


@pytest.fixture
def sample_user_profile():
    """Sample user profile for tests."""
    from aria.core.user_context.schema import (
        UserProfile, Skill, SkillLevel, Experience, Location
    )
    
    return UserProfile(
        profile_id="profile_test_001",
        user_id="test_user",
        display_name="Test User",
        headline="Senior Software Engineer",
        email="test@example.com",
        location=Location(
            city="Tehran",
            country="Iran",
            timezone="Asia/Tehran",
            willing_to_relocate=True,
            acceptable_locations=["Remote", "Dubai"]
        ),
        skills=[
            Skill(name="Python", level=SkillLevel.EXPERT, years=5),
            Skill(name="JavaScript", level=SkillLevel.ADVANCED, years=3),
            Skill(name="Docker", level=SkillLevel.INTERMEDIATE, years=2),
        ],
        experience=[
            Experience(
                company="TechCorp",
                title="Senior Engineer",
                start_date="2020-01",
                end_date=None,  # Current
                description="Leading development team"
            )
        ]
    )


@pytest.fixture
def sample_jd():
    """Sample job description for tests."""
    from aria.core.matching.schema import JDExtraction
    
    return JDExtraction(
        job_id="job_test_001",
        title="Senior Python Developer",
        company="TestCompany",
        location="Remote",
        remote=True,
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        preferred_skills=["Docker", "Kubernetes"],
        experience_min_years=3,
        experience_max_years=7,
        education_level="bachelors",
        seniority="senior"
    )


@pytest.fixture
def mock_llm_response(monkeypatch):
    """Mock LLM client responses."""
    async def mock_generate(*args, **kwargs):
        return '{"reasoning": "Test response", "confidence_adjustment": 0, "red_flags": [], "green_flags": []}'
    
    monkeypatch.setattr(
        "aria.core.llm.client.LLMClient.generate",
        mock_generate
    )


@pytest.fixture
def frozen_time():
    """Freeze time for deterministic tests."""
    from freezegun import freeze_time
    with freeze_time("2026-02-04 12:00:00"):
        yield datetime(2026, 2, 4, 12, 0, 0)
```

---

## Step ۲: Test Factories

```python
# tests/factories/user_factory.py
"""
Factories for user-related test data.
"""

import factory
from factory import fuzzy
from datetime import datetime, timedelta

from aria.core.user_context.schema import (
    UserIdentity,
    UserProfile,
    UserPreferences,
    Skill,
    SkillLevel,
    Experience,
)


class SkillFactory(factory.Factory):
    class Meta:
        model = Skill
    
    name = factory.Faker('job', locale='en_US')
    level = fuzzy.FuzzyChoice([SkillLevel.BEGINNER, SkillLevel.INTERMEDIATE, SkillLevel.ADVANCED, SkillLevel.EXPERT])
    years = fuzzy.FuzzyFloat(0.5, 10.0)
    category = "technical"


class ExperienceFactory(factory.Factory):
    class Meta:
        model = Experience
    
    company = factory.Faker('company')
    title = factory.Faker('job')
    start_date = factory.LazyFunction(lambda: (datetime.now() - timedelta(days=365*2)).strftime("%Y-%m"))
    end_date = None
    description = factory.Faker('paragraph')


class UserProfileFactory(factory.Factory):
    class Meta:
        model = UserProfile
    
    profile_id = factory.LazyFunction(lambda: f"profile_{factory.Faker('uuid4').generate()[:12]}")
    user_id = factory.LazyFunction(lambda: f"user_{factory.Faker('uuid4').generate()[:8]}")
    display_name = factory.Faker('name')
    headline = factory.Faker('job')
    email = factory.Faker('email')
    
    @factory.lazy_attribute
    def skills(self):
        return [SkillFactory() for _ in range(5)]
    
    @factory.lazy_attribute
    def experience(self):
        return [ExperienceFactory() for _ in range(2)]
```

```python
# tests/factories/event_factory.py
"""
Factories for event test data.
"""

import factory
from datetime import datetime
import uuid


class BaseEventFactory(factory.DictFactory):
    schema_version = "1.0"
    event_id = factory.LazyFunction(lambda: f"evt_{uuid.uuid4().hex[:12]}")
    event_type = "test.event"
    produced_at = factory.LazyFunction(lambda: datetime.utcnow().isoformat())
    session_id = factory.LazyFunction(lambda: f"sess_{uuid.uuid4().hex[:8]}")
    trace_id = factory.LazyFunction(lambda: f"trace_{uuid.uuid4().hex[:16]}")


class ExecutionEventFactory(BaseEventFactory):
    event_type = "hand.execution.v1"
    capability = "web.click"
    success = True
    duration_ms = factory.fuzzy.FuzzyInteger(100, 5000)
```

---

## Step ۳: Unit Tests

### Safety Module Tests

```python
# tests/unit/safety/test_domain_policy.py
"""Tests for Domain Policy."""

import pytest
from aria.core.safety.domain_policy import DomainPolicy, DomainAction


class TestDomainPolicy:
    
    @pytest.fixture
    def policy(self, tmp_path):
        # Create test allowlist
        allowlist = tmp_path / "allowlist.yaml"
        allowlist.write_text("""
job_apply:
  allowed:
    - "*.linkedin.com"
    - "*.indeed.com"
  read_only:
    - "*.google.com"

global_denylist:
  - "*.bank.*"
  - "paypal.com"
""")
        return DomainPolicy(
            allowlist_path=str(allowlist),
            denylist_path=str(tmp_path / "denylist.yaml"),
            default_action=DomainAction.BLOCK
        )
    
    def test_allowed_domain(self, policy):
        result = policy.check("https://www.linkedin.com/jobs/123")
        assert result.allowed
        assert result.action == DomainAction.ALLOW
    
    def test_blocked_domain(self, policy):
        result = policy.check("https://www.bank.example.com")
        assert not result.allowed
        assert result.action == DomainAction.BLOCK
    
    def test_read_only_domain(self, policy):
        result = policy.check("https://www.google.com/search")
        assert result.allowed
        assert result.action == DomainAction.READ_ONLY
    
    def test_unknown_domain_blocked(self, policy):
        result = policy.check("https://unknown-site.com")
        assert not result.allowed
```

### Matching Tests

```python
# tests/unit/matching/test_hard_filters.py
"""Tests for hard filters."""

import pytest
from aria.core.matching.hard_filters import HardFilterChecker
from aria.core.matching.schema import JDExtraction


class TestHardFilters:
    
    def test_location_pass_remote(self, sample_user_profile, sample_jd):
        sample_jd.remote = True
        checker = HardFilterChecker(sample_user_profile)
        
        result = checker.check_location(sample_jd)
        
        assert result.passed
        assert "remote" in result.reason.lower()
    
    def test_location_fail_not_in_acceptable(self, sample_user_profile, sample_jd):
        sample_jd.remote = False
        sample_jd.location = "New York"
        sample_user_profile.location.acceptable_locations = ["London"]
        sample_user_profile.location.willing_to_relocate = False
        
        checker = HardFilterChecker(sample_user_profile)
        result = checker.check_location(sample_jd)
        
        assert not result.passed
    
    def test_skills_pass_enough_match(self, sample_user_profile, sample_jd):
        sample_jd.required_skills = ["Python", "JavaScript"]
        
        checker = HardFilterChecker(sample_user_profile)
        result = checker.check_must_have_skills(sample_jd)
        
        assert result.passed
    
    def test_skills_fail_missing_critical(self, sample_user_profile, sample_jd):
        sample_jd.required_skills = ["Go", "Rust", "C++", "Haskell", "Scala"]
        
        checker = HardFilterChecker(sample_user_profile)
        result = checker.check_must_have_skills(sample_jd)
        
        assert not result.passed
```

### Schema Tests

```python
# tests/unit/schemas/test_execution.py
"""Tests for execution schemas."""

import pytest
from aria.core.schemas.execution import (
    CapabilityCall,
    ExecutionResult,
    ExecutionContext,
    ErrorCategory,
)


class TestCapabilityCall:
    
    def test_create_capability_call(self):
        call = CapabilityCall(
            capability="web.click",
            parameters={"selector": "#submit"},
            context=ExecutionContext(
                trace_id="trace_123",
                step_id="step_1",
                session_id="sess_456"
            )
        )
        
        assert call.capability == "web.click"
        assert call.call_id.startswith("call_")
    
    def test_generate_idempotency_key(self):
        call = CapabilityCall(
            capability="web.fill",
            context=ExecutionContext(
                trace_id="trace_abc",
                step_id="step_5",
                session_id="sess_xyz"
            )
        )
        
        key = call.generate_idempotency_key()
        
        assert key == "trace_abc_step_5_web.fill"
        assert call.idempotency_key == key


class TestExecutionResult:
    
    def test_success_result(self):
        result = ExecutionResult.success_result(
            call_id="call_123",
            output={"clicked": True},
            duration_ms=150
        )
        
        assert result.success
        assert result.error is None
        assert result.metrics.duration_ms == 150
    
    def test_failure_result(self):
        result = ExecutionResult.failure_result(
            call_id="call_456",
            error_code="ELEMENT_NOT_FOUND",
            error_message="Button not found",
            recoverable=True,
            category=ErrorCategory.ELEMENT_NOT_FOUND,
            duration_ms=500
        )
        
        assert not result.success
        assert result.error.code == "ELEMENT_NOT_FOUND"
        assert result.error.recoverable
```

### Idempotency Tests

```python
# tests/unit/safety/test_idempotency.py
"""Tests for idempotency manager."""

import pytest
from aria.core.safety.idempotency import IdempotencyManager
from aria.core.schemas.execution import ExecutionResult


class TestIdempotencyManager:
    
    @pytest.fixture
    async def manager(self, redis_client):
        mgr = IdempotencyManager(ttl_seconds=60)
        mgr._redis = redis_client
        return mgr
    
    @pytest.mark.asyncio
    async def test_store_and_retrieve(self, manager):
        key = "test_key_123"
        result = ExecutionResult.success_result(
            call_id="call_test",
            output={"status": "ok"}
        )
        
        await manager.store_result(key, result)
        cached = await manager.get_cached_result(key)
        
        assert cached is not None
        assert cached.call_id == "call_test"
        assert cached.success
    
    @pytest.mark.asyncio
    async def test_check_idempotency_exists(self, manager):
        key = "existing_key"
        result = ExecutionResult.success_result(call_id="test", output={})
        
        await manager.store_result(key, result)
        exists = await manager.check_idempotency(key)
        
        assert exists
    
    @pytest.mark.asyncio
    async def test_check_idempotency_not_exists(self, manager):
        exists = await manager.check_idempotency("nonexistent_key")
        assert not exists
```

### Event Validation Tests

```python
# tests/unit/events/test_validator.py
"""Tests for event validator."""

import pytest
from aria.core.events.validator import EventValidator, ValidationResult


class TestEventValidator:
    
    @pytest.fixture
    def validator(self):
        return EventValidator()
    
    def test_valid_event(self, validator):
        event = {
            "schema_version": "1.0",
            "event_id": "evt_123",
            "event_type": "hand.execution.v1",
            "produced_at": "2026-02-04T12:00:00Z",
            "session_id": "sess_abc",
            "trace_id": "trace_xyz",
            "data": {"success": True}
        }
        
        result = validator.validate_event(event)
        
        assert result.valid
        assert len(result.errors) == 0
    
    def test_missing_required_fields(self, validator):
        event = {
            "event_type": "test",
            "data": {}
        }
        
        result = validator.validate_event(event)
        
        assert not result.valid
        assert any("schema_version" in e for e in result.errors)
    
    def test_pii_detection_email(self, validator):
        event = {
            "schema_version": "1.0",
            "event_id": "evt_123",
            "event_type": "test",
            "produced_at": "2026-02-04T12:00:00Z",
            "session_id": "sess_abc",
            "trace_id": "trace_xyz",
            "data": {"user_email": "test@example.com"}
        }
        
        result = validator.validate_event(event)
        
        assert not result.valid
        assert any("PII" in e and "email" in e for e in result.errors)
    
    def test_payload_size_limit(self, validator):
        large_data = "x" * (300 * 1024)  # 300KB
        event = {
            "schema_version": "1.0",
            "event_id": "evt_123",
            "event_type": "test",
            "produced_at": "2026-02-04T12:00:00Z",
            "session_id": "sess_abc",
            "trace_id": "trace_xyz",
            "data": large_data
        }
        
        result = validator.validate_event(event)
        
        assert not result.valid
        assert any("too large" in e for e in result.errors)
```

---

## Step ۴: Integration Tests

```python
# tests/integration/test_brain_hand_api.py
"""Integration tests for Brain↔Hand API."""

import pytest
from httpx import AsyncClient
from aria.api.main import app


@pytest.mark.asyncio
class TestBrainHandAPI:
    
    @pytest.fixture
    async def client(self):
        async with AsyncClient(app=app, base_url="http://test") as ac:
            yield ac
    
    async def test_execute_capability(self, client):
        request = {
            "capability": "web.get_page_info",
            "parameters": {},
            "context": {
                "trace_id": "trace_test",
                "step_id": "step_1",
                "session_id": "sess_test"
            }
        }
        
        response = await client.post("/api/hand/execute", json=request)
        
        assert response.status_code == 200
        data = response.json()
        assert "execution_id" in data
        assert "success" in data
    
    async def test_health_check(self, client):
        response = await client.get("/api/hand/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "degraded"]
        assert "adapters" in data
```

---

## ✅ Phase Completion Checklist

### Setup
- [ ] `tests/conftest.py` — Shared fixtures
- [ ] `tests/factories/` — Test factories
- [ ] `pytest.ini` — pytest configuration

### Unit Tests (target: 350+ tests)
- [ ] Safety module (60+ tests)
- [ ] Brain components (50+ tests)
- [ ] Memory components (40+ tests)
- [ ] Learning components (40+ tests)
- [ ] Adapters (50+ tests)
- [ ] Plugins (40+ tests)
- [ ] Core Schemas (30+ tests)
- [ ] Idempotency (20+ tests)
- [ ] Event Validation (25+ tests)

### Integration Tests (40+ tests)
- [ ] Brain↔Hand contract (15+ tests)
- [ ] API endpoints (15+ tests)
- [ ] Job Apply flow (10+ tests)

### Coverage
- [ ] Target: 70%+ coverage
- [ ] `pytest.ini` with coverage config

---

## 📤 خروجی‌های فاز

1. **Test Infrastructure** — Fixtures, factories
2. **Unit Tests** — 350+ تست
3. **Integration Tests** — 40+ تست
4. **Coverage Report** — 70%+

---

## 🔗 Next phase

[Phase 24: Comprehensive E2E Testing →](phase-24-e2e-testing.md)
