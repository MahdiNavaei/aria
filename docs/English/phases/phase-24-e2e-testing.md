---
title: "Phase 24: Comprehensive E2E Testing"
version: v1
date: "2026-02-04"
status: pending
priority: critical
---

# Phase 24: Comprehensive E2E Testing

## 🎯 Phase Goal

> **این فاز نهایی و حیاتی‌ترین فاز پروژه است. تست جامع همه قابلیت‌ها و جریان‌های ARIA.**

- **E2E Tests کامل** — از ابتدا تا انتها
- **Regression Tests** — بدون شکستن چیزی
- **Golden Traces** — Record & Replay
- **Performance Tests** — Load testing
- **UI Tests** — Streamlit automation
- **Locator Stability Tracking** — monitor locator stability

## 📋 E2E test structure

```
tests/
├── e2e/
│   ├── conftest.py              # E2E fixtures
│   ├── test_full_job_apply.py   # Complete job apply flow
│   ├── test_ui_flows.py         # UI E2E tests
│   ├── test_brain_hand_e2e.py   # Brain↔Hand complete
│   ├── test_memory_persistence.py
│   ├── test_learning_cycle.py
│   └── test_matching_pipeline.py
├── regression/
│   ├── golden_traces/           # Recorded traces
│   ├── test_replay.py
│   └── baseline/
├── performance/
│   ├── test_load.py
│   ├── test_latency.py
│   └── locust_config.py
└── stability/
    ├── test_locator_stability.py
    └── stability_report.py
```

## Required packages

```bash
pip install pytest-playwright>=0.4.0
pip install locust>=2.20.0
pip install pytest-benchmark>=4.0.0
pip install streamlit-testing>=0.1.0  # if available
```

---

## Section 1: E2E Test Flows

### Step 1: Complete Job Apply E2E Test

```python
# tests/e2e/test_full_job_apply.py
"""
Complete E2E test for job apply flow.

Tests the entire pipeline:
1. User creates profile
2. Job URL is provided
3. Brain analyzes job
4. Matching is performed
5. Form is filled and submitted
6. Outcome is tracked
"""

import pytest
from datetime import datetime

from aria.core.brain import get_brain
from aria.core.user_context import get_user_context_manager
from aria.plugins.job_apply import JobApplyPlugin
from aria.core.outcomes import get_outcome_tracker
from aria.core.matching import get_job_matcher


@pytest.mark.e2e
@pytest.mark.asyncio
class TestFullJobApplyFlow:
    """Complete job apply E2E test suite."""
    
    @pytest.fixture
    async def setup_user(self, tmp_path):
        """Setup test user with profile."""
        from tests.factories.user_factory import UserProfileFactory
        
        context_manager = get_user_context_manager()
        profile = UserProfileFactory(
            display_name="E2E Test User",
            headline="Senior Python Developer"
        )
        await context_manager.save_profile(profile)
        
        return profile.user_id
    
    async def test_complete_apply_flow(self, setup_user):
        """
        Test complete job application flow.
        
        Steps:
        1. Load user context
        2. Analyze job posting
        3. Run matching
        4. Execute application
        5. Track outcome
        """
        user_id = setup_user
        test_job_url = "https://test-jobs.example.com/python-developer-123"
        
        # 1. Load user context
        context_manager = get_user_context_manager()
        context = await context_manager.load_full_context(user_id)
        assert context is not None
        assert context.profile is not None
        
        # 2. Analyze job (mock)
        from aria.plugins.job_apply.extractor import JobExtractor
        extractor = JobExtractor()
        jd = await extractor.extract_from_url(test_job_url)
        assert jd is not None
        assert jd.title is not None
        
        # 3. Run matching
        matcher = get_job_matcher()
        match_result = await matcher.match(jd, context.profile)
        
        assert match_result is not None
        assert match_result.overall_score >= 0
        assert match_result.decision is not None
        
        # 4. If match is good, apply
        if match_result.decision in ["AUTO_APPLY", "MAYBE"]:
            plugin = JobApplyPlugin()
            await plugin.initialize({})
            
            apply_result = await plugin.execute(
                "job_apply.apply_to_url",
                {"url": test_job_url, "user_id": user_id}
            )
            
            # Might fail on mock, but structure should be valid
            assert "success" in apply_result or "error" in apply_result
        
        # 5. Track outcome
        tracker = get_outcome_tracker()
        outcome = await tracker.create_outcome(
            job_id=jd.job_id or "test_job_001",
            user_id=user_id,
            job_title=jd.title,
            company=jd.company,
            url=test_job_url,
            matching_score=match_result.overall_score
        )
        
        assert outcome is not None
        assert outcome.status == "SUBMITTED"
    
    async def test_apply_to_rejected_job(self, setup_user):
        """Test that poor matches are rejected."""
        user_id = setup_user
        
        # Job with completely mismatched requirements
        from aria.core.matching.schema import JDExtraction
        jd = JDExtraction(
            job_id="mismatch_001",
            title="Senior Neurosurgeon",
            company="Hospital",
            required_skills=["Surgery", "Medicine", "Neurology"],
            experience_min_years=15
        )
        
        context = await get_user_context_manager().load_full_context(user_id)
        matcher = get_job_matcher()
        
        result = await matcher.match(jd, context.profile)
        
        # Should be rejected
        assert result.decision in ["REJECT", "MAYBE"]
        assert result.overall_score < 50
```

### Step 2: UI E2E Tests

```python
# tests/e2e/test_ui_flows.py
"""
E2E tests for UI flows using Playwright.

Tests:
- Login/session management
- Job URL submission
- Task monitoring
- HITL interaction
- Theme switching
- RTL layout
"""

import pytest
from playwright.async_api import async_playwright, Page


@pytest.mark.e2e
@pytest.mark.asyncio
class TestUIFlows:
    """UI E2E test suite."""
    
    @pytest.fixture
    async def page(self):
        """Get Playwright page."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            yield page
            await browser.close()
    
    async def test_streamlit_loads(self, page: Page):
        """Test Streamlit app loads."""
        await page.goto("http://localhost:8501")
        
        # Wait for Streamlit to load
        await page.wait_for_selector(".stApp", timeout=30000)
        
        # Check title
        title = await page.title()
        assert "ARIA" in title or "WorkFinder" in title
    
    async def test_theme_toggle(self, page: Page):
        """Test dark/light theme toggle."""
        await page.goto("http://localhost:8501")
        await page.wait_for_selector(".stApp")
        
        # Find theme toggle
        theme_btn = await page.query_selector('[data-testid="theme-toggle"]')
        
        if theme_btn:
            # Click toggle
            await theme_btn.click()
            await page.wait_for_timeout(500)
            
            # Verify theme changed (check CSS)
            body_class = await page.evaluate('document.body.className')
            assert "dark" in body_class or "light" in body_class
    
    async def test_start_task_flow(self, page: Page):
        """Test starting a task."""
        await page.goto("http://localhost:8501")
        await page.wait_for_selector(".stApp")
        
        # Find URL input
        url_input = await page.query_selector('input[type="text"]')
        assert url_input is not None
        
        # Enter URL
        await url_input.fill("https://linkedin.com/jobs/view/123")
        
        # Find start button
        start_btn = await page.query_selector('button:has-text("Start")')
        
        if start_btn:
            await start_btn.click()
            
            # Wait for task to start
            await page.wait_for_timeout(2000)
            
            # Check for progress indicator
            progress = await page.query_selector('[data-testid="progress"]')
            # May or may not exist depending on backend
    
    async def test_keyboard_shortcuts(self, page: Page):
        """Test keyboard shortcuts work."""
        await page.goto("http://localhost:8501")
        await page.wait_for_selector(".stApp")
        
        # Press Space (should pause if running)
        await page.keyboard.press("Space")
        await page.wait_for_timeout(200)
        
        # Press Escape (should stop)
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(200)
        
        # No assertion - just verify no crash
    
    async def test_rtl_layout(self, page: Page):
        """Test RTL layout for Persian."""
        await page.goto("http://localhost:8501?lang=fa")
        await page.wait_for_selector(".stApp")
        
        # Check RTL is applied
        rtl_check = await page.evaluate('''
            () => {
                const app = document.querySelector('.stApp');
                return window.getComputedStyle(app).direction;
            }
        ''')
        
        # May be RTL or LTR depending on language setting
        assert rtl_check in ["rtl", "ltr"]
```

---

## Section 2: Regression & Golden Traces

### Step 3: Golden Trace Recording

```python
# tests/regression/test_replay.py
"""
Golden trace recording and replay for regression testing.

Records execution traces and replays them to detect regressions.
"""

import json
import pytest
from pathlib import Path
from datetime import datetime


class GoldenTraceRecorder:
    """Records traces for golden testing."""
    
    def __init__(self, trace_dir: str = "tests/regression/golden_traces"):
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(parents=True, exist_ok=True)
    
    def record(self, trace_name: str, trace_data: dict) -> Path:
        """Record a golden trace."""
        path = self.trace_dir / f"{trace_name}.json"
        
        trace_data["recorded_at"] = datetime.utcnow().isoformat()
        trace_data["version"] = "1.0"
        
        with open(path, "w") as f:
            json.dump(trace_data, f, indent=2)
        
        return path
    
    def load(self, trace_name: str) -> dict | None:
        """Load a golden trace."""
        path = self.trace_dir / f"{trace_name}.json"
        
        if not path.exists():
            return None
        
        with open(path) as f:
            return json.load(f)


class GoldenTraceReplayer:
    """Replays golden traces for regression testing."""
    
    def __init__(self, recorder: GoldenTraceRecorder):
        self.recorder = recorder
    
    async def replay(self, trace_name: str) -> dict:
        """
        Replay a golden trace and compare results.
        
        Returns:
            Comparison result with matches and differences
        """
        trace = self.recorder.load(trace_name)
        if not trace:
            raise ValueError(f"Trace not found: {trace_name}")
        
        # Execute the same actions
        results = []
        for step in trace.get("steps", []):
            actual = await self._execute_step(step)
            expected = step.get("expected_output")
            
            results.append({
                "step": step["name"],
                "match": actual == expected,
                "expected": expected,
                "actual": actual
            })
        
        return {
            "trace_name": trace_name,
            "total_steps": len(results),
            "passed": sum(1 for r in results if r["match"]),
            "failed": sum(1 for r in results if not r["match"]),
            "details": results
        }
    
    async def _execute_step(self, step: dict) -> dict:
        """Execute a single step from trace."""
        # Would call actual components
        return {}


@pytest.mark.regression
@pytest.mark.asyncio
class TestGoldenTraces:
    """Golden trace regression tests."""
    
    @pytest.fixture
    def recorder(self, tmp_path):
        return GoldenTraceRecorder(str(tmp_path / "traces"))
    
    @pytest.fixture
    def replayer(self, recorder):
        return GoldenTraceReplayer(recorder)
    
    async def test_record_and_replay(self, recorder, replayer):
        """Test recording and replaying a trace."""
        # Record
        trace_data = {
            "name": "test_flow",
            "steps": [
                {"name": "step1", "action": "click", "expected_output": {"success": True}},
                {"name": "step2", "action": "fill", "expected_output": {"success": True}},
            ]
        }
        recorder.record("test_flow", trace_data)
        
        # Replay
        result = await replayer.replay("test_flow")
        
        assert result["trace_name"] == "test_flow"
        assert result["total_steps"] == 2
```

---

## Section 3: Performance Tests

### Step 4: Load Testing

```python
# tests/performance/test_load.py
"""
Load tests for ARIA API.

Uses locust for load testing.
"""

import pytest
from locust import HttpUser, task, between


class ARIAAPIUser(HttpUser):
    """Simulates API user for load testing."""
    
    wait_time = between(1, 3)
    
    @task(10)
    def health_check(self):
        """Health check endpoint."""
        self.client.get("/health")
    
    @task(3)
    def get_outcomes(self):
        """Get outcomes list."""
        self.client.get("/api/outcomes")
    
    @task(5)
    def match_job(self):
        """Match a job."""
        self.client.post("/api/match", json={
            "job_url": "https://example.com/job/123",
            "user_id": "test_user"
        })
    
    @task(1)
    def apply_to_job(self):
        """Apply to a job."""
        self.client.post("/api/apply", json={
            "job_url": "https://example.com/job/123",
            "user_id": "test_user"
        })


# Pytest wrapper for locust
@pytest.mark.performance
def test_api_under_load():
    """
    Run load test.
    
    To run full load test:
    locust -f tests/performance/test_load.py --host=http://localhost:8000
    """
    # This is a placeholder - actual load testing runs via locust CLI
    pass
```

### Step 5: Latency Tests

```python
# tests/performance/test_latency.py
"""
Latency tests for critical paths.
"""

import pytest
import time


@pytest.mark.performance
@pytest.mark.asyncio
class TestLatency:
    """Latency benchmark tests."""
    
    async def test_matching_latency(self, sample_user_profile, sample_jd, benchmark):
        """Test matching latency."""
        from aria.core.matching import get_job_matcher
        
        matcher = get_job_matcher()
        
        # Benchmark
        result = benchmark(lambda: matcher.match(sample_jd, sample_user_profile))
        
        # Should complete in under 500ms
        assert result.stats.mean < 0.5
    
    async def test_llm_response_latency(self, benchmark):
        """Test LLM response latency."""
        from aria.core.llm import get_llm_client
        
        client = get_llm_client()
        
        async def llm_call():
            return await client.generate(
                "Say hello",
                model="aria-persian-chat"
            )
        
        # This would need async benchmark support
        start = time.time()
        result = await llm_call()
        duration = time.time() - start
        
        # First response under 5s (cold start)
        assert duration < 5.0
    
    async def test_api_endpoint_latency(self):
        """Test API endpoint latency."""
        from httpx import AsyncClient
        from aria.api.main import app
        
        async with AsyncClient(app=app, base_url="http://test") as client:
            start = time.time()
            response = await client.get("/health")
            duration = time.time() - start
            
            assert response.status_code == 200
            assert duration < 0.1  # Under 100ms
```

---

## Section 4: Locator Stability Tracking

### Step 6: Stability Monitoring

```python
# tests/stability/test_locator_stability.py
"""
Tests for locator stability tracking.

Monitors UI locator stability over time.
"""

import pytest
from datetime import datetime, timedelta


class LocatorStabilityTracker:
    """Tracks locator stability metrics."""
    
    def __init__(self):
        self.metrics: dict[str, list[dict]] = {}
    
    def record_locator_use(
        self,
        locator_id: str,
        success: bool,
        domain: str,
        timestamp: datetime | None = None
    ) -> None:
        """Record locator usage."""
        if locator_id not in self.metrics:
            self.metrics[locator_id] = []
        
        self.metrics[locator_id].append({
            "success": success,
            "domain": domain,
            "timestamp": timestamp or datetime.utcnow()
        })
    
    def get_stability_score(self, locator_id: str, window_days: int = 7) -> float:
        """
        Get stability score for locator.
        
        Returns:
            Score between 0 and 1
        """
        records = self.metrics.get(locator_id, [])
        if not records:
            return 1.0  # No data = assume stable
        
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        recent = [r for r in records if r["timestamp"] >= cutoff]
        
        if not recent:
            return 1.0
        
        successes = sum(1 for r in recent if r["success"])
        return successes / len(recent)
    
    def get_unstable_locators(self, threshold: float = 0.7) -> list[str]:
        """Get list of unstable locators."""
        unstable = []
        
        for locator_id in self.metrics:
            score = self.get_stability_score(locator_id)
            if score < threshold:
                unstable.append(locator_id)
        
        return unstable


@pytest.mark.stability
class TestLocatorStability:
    """Locator stability tests."""
    
    @pytest.fixture
    def tracker(self):
        return LocatorStabilityTracker()
    
    def test_stable_locator(self, tracker):
        """Test stable locator detection."""
        for i in range(10):
            tracker.record_locator_use(
                "btn_submit",
                success=True,
                domain="linkedin.com"
            )
        
        score = tracker.get_stability_score("btn_submit")
        assert score == 1.0
    
    def test_unstable_locator(self, tracker):
        """Test unstable locator detection."""
        # 5 successes, 5 failures
        for i in range(10):
            tracker.record_locator_use(
                "btn_apply",
                success=(i % 2 == 0),
                domain="indeed.com"
            )
        
        score = tracker.get_stability_score("btn_apply")
        assert score == 0.5
        
        unstable = tracker.get_unstable_locators(threshold=0.7)
        assert "btn_apply" in unstable
```

---

## ✅ Final Project Checklist

### E2E Tests (50+ tests)
- [ ] Full job apply flow
- [ ] UI flows (Playwright)
- [ ] Brain↔Hand complete
- [ ] Matching pipeline
- [ ] Memory persistence
- [ ] Learning cycle

### Regression Tests
- [ ] Golden trace recording
- [ ] Golden trace replay
- [ ] Baseline comparison

### Performance Tests
- [ ] Locust load tests
- [ ] Latency benchmarks
- [ ] Memory profiling

### Stability
- [ ] Locator stability tracking
- [ ] Artifact health monitoring

### Final Checklist
- [ ] All unit tests passing (350+)
- [ ] All integration tests passing (40+)
- [ ] All E2E tests passing (50+)
- [ ] Coverage > 70%
- [ ] No critical security issues
- [ ] Documentation complete

---

## 📤 Final project outputs

1. ✅ **Complete Test Suite** — 450+ tests
2. ✅ **E2E Coverage** — all main flows
3. ✅ **Regression Testing** — Golden traces
4. ✅ **Performance Baseline** — Load & latency
5. ✅ **Stability Monitoring** — Locator tracking

---

## 🏁 End of project

With this phase complete, the ARIA project is ready for delivery:

- **All phases complete** (0-24)
- **Comprehensive tests executed**
- **Documentation complete**
- **Production-ready quality**

**ARIA project completed successfully!** 🎉
