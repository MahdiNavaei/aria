---
title: "Replay & Regression Specification"
version: v1
date: "2026-02-02"
---

# Replay & Regression Specification

این سند مشخصات **replay اجراها** و **regression testing** را تعریف می‌کند: Golden Traces، مقایسه، متریک‌ها، و فرآیند ارزیابی.

**مرجع رویدادها:** [event-model.md](event-model.md)
**مرجع artifact:** [artifact-store.md](artifact-store.md)

---

## 1) اهداف

| هدف | توضیح |
|-----|--------|
| **Reproducibility** | بتوانیم یک run را دوباره پخش کنیم و همان رفتار را ببینیم |
| **Regression Detection** | تشخیص اینکه تغییرات جدید (کد/مدل/skill) کیفیت را خراب کرده |
| **Performance Tracking** | پیگیری روند بهبود/افت در طول زمان |
| **Debugging** | فهمیدن دقیق اینکه کجا و چرا شکست خورد |

---

## 2) Golden Traces

### 2.1 تعریف

**Golden Trace** یک اجرای موفق ثبت‌شده است که به عنوان **مرجع** استفاده می‌شود. هر Golden Trace شامل:

- همهٔ eventهای یک trace_id (از start تا complete)
- artifact refs مورد استفاده (skills, policies, ui_refs)
- snapshot refs (screenshots, DOM) در لحظهٔ اجرا
- metadata (تاریخ، مدل‌های استفاده‌شده، محیط)

### 2.2 Golden Trace Schema

```yaml
golden_trace_id: gt_greenhouse_simple_apply_v1
name: "Greenhouse Simple Apply - Success"
description: "اپلای موفق به یک شغل ساده در Greenhouse"
version: v1
created_at: "2026-02-01T10:00:00Z"
tags:
  - greenhouse
  - simple_form
  - success

# محدودهٔ قابل قبول
domain: boards.greenhouse.io
form_type: simple_form

# رویدادها
trace_id: trace_20260201_GOLDEN_001
session_id: sess_golden_001
events_file_ref: "artifacts/golden_traces/gt_greenhouse_simple_apply_v1/events.jsonl"

# artifactهای مورد استفاده در زمان اجرا
artifacts_snapshot:
  skills:
    - skill_apply_greenhouse_simple@v1
  policies:
    - policy_captcha_requires_human@v1
    - policy_submit_requires_confirmation@v1
  ui_refs:
    - uiref_apply_button_greenhouse@v3
    - uiref_resume_upload_greenhouse@v2

# snapshotهای مهم
key_snapshots:
  - step: step_1_open_page
    screenshot_ref: shot_sha256_abc123
    dom_ref: dom_sha256_def456
  - step: step_5_detect_apply
    screenshot_ref: shot_sha256_ghi789

# نتیجهٔ مورد انتظار
expected_outcome:
  status: completed
  application_submitted: true
  steps_completed: 9
  steps_failed: 0
  human_interventions: 2  # برای confirm
  vision_fallbacks: 0

# محیط اجرا
environment:
  browser: chromium
  viewport: 1920x1080
  models:
    brain: aria-brain  # qwen3-7b-instruct
    eye: null  # not used
  ollama_version: "0.7.2"
```

### 2.3 انتخاب Golden Traces

| معیار | شرح |
|-------|------|
| **Coverage** | هر form_type و domain باید حداقل یک golden داشته باشد |
| **Success** | فقط اجراهای موفق (status=completed, submitted=true) |
| **Clean** | بدون retry غیرضروری یا رفتار غیرعادی |
| **Stable** | سایت هنوز همان ساختار را دارد |
| **Diverse** | شامل حالت‌های مختلف (با/بدون cover letter, multi-step, etc.) |

### 2.4 نگهداری Golden Traces

```
artifacts/
└── golden_traces/
    ├── gt_greenhouse_simple_apply_v1/
    │   ├── metadata.yaml
    │   ├── events.jsonl
    │   └── snapshots/
    │       ├── shot_sha256_abc123.png
    │       └── dom_sha256_def456.html
    ├── gt_lever_multi_step_v1/
    │   └── ...
    └── index.yaml  # فهرست همهٔ golden traces
```

---

## 3) Replay Engine

### 3.1 Replay Modes

| Mode | هدف | چه چیزی mock می‌شود |
|------|-----|---------------------|
| **Full Replay** | بازسازی کامل محیط | هیچی — نیاز به سایت واقعی |
| **Event Replay** | بررسی Brain decisions | Hand responses از events |
| **Snapshot Replay** | بررسی UI locators | صفحات از DOM snapshots |
| **Dry Run** | بررسی plan بدون execute | همه چیز |

### 3.2 Full Replay Flow

```python
async def full_replay(golden: GoldenTrace) -> ReplayResult:
    """
    اجرای کامل یک golden trace روی سایت واقعی
    """
    # 1. Load artifacts from golden
    artifacts = load_artifacts_snapshot(golden.artifacts_snapshot)
    
    # 2. Initialize execution
    session = create_session()
    state = ExecutionState(
        session_id=session.id,
        trace_id=f"replay_{golden.golden_trace_id}_{timestamp()}",
        goal=golden.goal
    )
    
    # 3. Execute same plan
    for event in golden.events:
        if event.type == "agent.plan":
            # Use same plan
            plan = event.plan
        elif event.type == "hand.execution":
            # Execute and compare
            result = await hand.execute(event.capability_call)
            comparison = compare_execution(event, result)
            record_comparison(comparison)
    
    # 4. Calculate metrics
    metrics = calculate_replay_metrics(golden, state)
    
    return ReplayResult(
        golden_trace_id=golden.golden_trace_id,
        replay_trace_id=state.trace_id,
        status=determine_status(metrics),
        metrics=metrics,
        comparisons=comparisons
    )
```

### 3.3 Event Replay (Mock Hand)

```python
async def event_replay(golden: GoldenTrace) -> ReplayResult:
    """
    Replay Brain decisions with mocked Hand responses
    """
    # Load golden events
    events = load_events(golden.events_file_ref)
    hand_responses = {e.call_id: e for e in events if e.type == "hand.execution"}
    
    # Mock Hand
    class MockHand:
        async def execute(self, call: CapabilityCall) -> ExecutionResult:
            # Return golden response
            return hand_responses.get(call.call_id)
    
    # Run Brain with mock
    brain = Brain(hand=MockHand())
    result = await brain.run(golden.goal)
    
    # Compare Brain decisions
    return compare_brain_decisions(golden, result)
```

---

## 4) Comparison & Diff

### 4.1 چه چیزهایی مقایسه می‌شوند

| Component | Comparison Type | Tolerance |
|-----------|-----------------|-----------|
| **Plan steps** | exact match | 0 — باید یکسان باشند |
| **Capability sequence** | ordered list | 0 |
| **Success/Failure** | boolean | 0 |
| **Execution time** | numeric | ±50% قابل قبول |
| **Retry count** | numeric | ±1 قابل قبول |
| **Human interventions** | count | ±0 — باید یکسان باشند |
| **Vision fallbacks** | count | +N قابل قبول (رگرسیون نیست) |
| **Output values** | semantic | depends on field |

### 4.2 Diff Schema

```json
{
  "diff_id": "diff_20260202_001",
  "golden_trace_id": "gt_greenhouse_simple_apply_v1",
  "replay_trace_id": "trace_replay_20260202_001",
  "timestamp": "2026-02-02T15:00:00Z",
  "overall_status": "regression|pass|improvement",
  "summary": {
    "total_steps": 9,
    "matching_steps": 8,
    "divergent_steps": 1,
    "regression_detected": true
  },
  "divergences": [
    {
      "step_id": "step_5",
      "capability": "web.detect_apply_entry",
      "golden": {
        "success": true,
        "duration_ms": 2500
      },
      "replay": {
        "success": false,
        "error_code": "UI_NOT_FOUND",
        "duration_ms": 10000
      },
      "severity": "critical",
      "analysis": "UI locator may have changed"
    }
  ],
  "metrics_comparison": {
    "total_duration_ms": {
      "golden": 45000,
      "replay": 62000,
      "delta_pct": 37.8,
      "status": "degraded"
    },
    "human_interventions": {
      "golden": 2,
      "replay": 3,
      "delta": 1,
      "status": "regression"
    }
  }
}
```

### 4.3 Severity Levels

| Severity | Description | Auto-action |
|----------|-------------|-------------|
| **critical** | کل flow شکست خورد | Block deploy |
| **major** | یک step مهم fail شد ولی recovery کرد | Warn |
| **minor** | تفاوت در timing یا retry count | Log |
| **info** | تفاوت غیرمهم (مثل screenshot size) | Ignore |

---

## 5) Regression Metrics

### 5.1 Core KPIs

| Metric | Definition | Target | Alert |
|--------|------------|--------|-------|
| **Success Rate** | successful_runs / total_runs | ≥ 95% | < 90% |
| **Avg Duration** | mean(completion_time_ms) | baseline ± 20% | > baseline × 1.5 |
| **Human Intervention Rate** | runs_with_human / total_runs | ≤ 20% | > 30% |
| **Vision Fallback Rate** | runs_with_vision / total_runs | ≤ 15% | > 25% |
| **Retry Rate** | total_retries / total_steps | ≤ 10% | > 20% |
| **Locator Stability** | locator_success / locator_attempts | ≥ 90% | < 80% |

### 5.2 Metrics Over Time

```
┌─────────────────────────────────────────────────────────────┐
│ Success Rate (Last 30 Days)                                 │
│                                                             │
│ 100% ─────────────────────────────────────────────────────  │
│  95% ───────────────────────○───────────────────────────── Target
│  90% ─────────────────────────────○─────────○─────────────  │
│  85% ─────────○─────────────────────────────────────────── Alert
│  80% ─○───────────────────────────────────────────────────  │
│       │   │   │   │   │   │   │   │   │   │   │   │   │   │ │
│      W1  W2  W3  W4  W5  W6  W7  W8  ...                    │
└─────────────────────────────────────────────────────────────┘
```

### 5.3 Metrics Storage

```yaml
# metrics/regression_report_20260202.yaml
report_date: "2026-02-02"
period: daily
golden_traces_run: 15
golden_traces_passed: 14
golden_traces_failed: 1

aggregate_metrics:
  success_rate: 0.933
  avg_duration_ms: 48500
  human_intervention_rate: 0.18
  vision_fallback_rate: 0.12
  retry_rate: 0.08

by_domain:
  boards.greenhouse.io:
    traces_run: 8
    traces_passed: 8
    success_rate: 1.0
  jobs.lever.co:
    traces_run: 5
    traces_passed: 4
    success_rate: 0.80
  custom_ats:
    traces_run: 2
    traces_passed: 2
    success_rate: 1.0

regressions:
  - golden_trace_id: gt_lever_multi_step_v1
    failure_reason: "UI_NOT_FOUND at step_3"
    severity: critical
    ticket: "JIRA-1234"

comparison_to_previous:
  success_rate_delta: -0.02
  duration_delta_pct: +5.3
  trend: slight_degradation
```

---

## 6) Regression Test Suite

### 6.1 Suite Structure

```
tests/
└── regression/
    ├── conftest.py          # pytest fixtures
    ├── test_golden_traces.py
    ├── test_locator_stability.py
    ├── test_brain_decisions.py
    └── golden_traces/       # symlink to artifacts/golden_traces
```

### 6.2 Example Test

```python
# tests/regression/test_golden_traces.py
import pytest
from workfinder.replay import ReplayEngine, ReplayMode

@pytest.fixture
def replay_engine():
    return ReplayEngine()

@pytest.fixture
def golden_traces():
    return load_golden_traces("artifacts/golden_traces/index.yaml")

@pytest.mark.parametrize("golden", golden_traces())
async def test_golden_trace_replay(replay_engine, golden):
    """
    هر golden trace باید با همان نتیجه replay شود
    """
    result = await replay_engine.replay(golden, mode=ReplayMode.FULL)
    
    # Assert success
    assert result.status == "pass", f"Regression in {golden.golden_trace_id}: {result.summary}"
    
    # Assert no critical divergences
    critical_divergences = [d for d in result.divergences if d.severity == "critical"]
    assert len(critical_divergences) == 0, f"Critical divergences: {critical_divergences}"
    
    # Assert metrics within tolerance
    assert result.metrics.duration_delta_pct < 50, "Duration regression"
    assert result.metrics.human_intervention_delta <= 0, "Human intervention regression"

@pytest.mark.parametrize("golden", golden_traces())
async def test_brain_decisions_stable(replay_engine, golden):
    """
    Brain decisions باید با همان inputs ثابت باشند
    """
    result = await replay_engine.replay(golden, mode=ReplayMode.EVENT_REPLAY)
    
    # Plan should be identical
    assert result.plan_match == True, "Plan diverged"
    
    # Capability sequence should match
    assert result.capability_sequence_match == True, "Capability sequence diverged"
```

### 6.3 CI Integration

```yaml
# .github/workflows/regression.yml
name: Regression Tests

on:
  push:
    branches: [main]
  schedule:
    - cron: '0 6 * * *'  # Daily at 6 AM

jobs:
  regression:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Start services
        run: docker-compose up -d ollama redis
      
      - name: Run regression tests
        run: pytest tests/regression/ --tb=short -v
        env:
          OLLAMA_HOST: http://localhost:11434
      
      - name: Upload regression report
        uses: actions/upload-artifact@v4
        with:
          name: regression-report
          path: reports/regression_*.yaml
      
      - name: Fail on regression
        if: failure()
        run: |
          echo "Regression detected! Check the report."
          exit 1
```

---

## 7) Locator Stability Testing

### 7.1 هدف

تشخیص زودهنگام تغییرات UI که باعث شکست locatorها می‌شوند.

### 7.2 Stability Check Flow

```python
async def check_locator_stability(ui_ref: UIRef, page: Page) -> LocatorStabilityResult:
    """
    بررسی پایداری همهٔ locatorهای یک UIRef
    """
    results = []
    
    for locator in ui_ref.locators:
        try:
            element = await resolve_locator(locator, page)
            success = element is not None and await element.is_visible()
            results.append(LocatorResult(
                locator_type=locator.type,
                success=success,
                confidence=locator.confidence
            ))
        except Exception as e:
            results.append(LocatorResult(
                locator_type=locator.type,
                success=False,
                error=str(e)
            ))
    
    # Calculate stability score
    successful = sum(1 for r in results if r.success)
    total = len(results)
    stability_score = successful / total if total > 0 else 0
    
    return LocatorStabilityResult(
        ui_ref_id=ui_ref.ui_ref_id,
        stability_score=stability_score,
        locator_results=results,
        needs_update=stability_score < 0.5
    )
```

### 7.3 Scheduled Stability Checks

```yaml
# Run daily for all ui_refs on their domains
stability_check:
  schedule: "0 4 * * *"  # 4 AM daily
  domains:
    - boards.greenhouse.io
    - jobs.lever.co
  actions_on_failure:
    - create_ticket
    - trigger_vision_update
    - alert_slack
```

---

## 8) Reporting

### 8.1 Daily Report

```
═══════════════════════════════════════════════════════════════
           WorkFinder Regression Report — 2026-02-02
═══════════════════════════════════════════════════════════════

📊 Summary
───────────────────────────────────────────────────────────────
Golden Traces Run:     15
Passed:                14 (93.3%)
Failed:                1  (6.7%)

📈 Metrics (vs Yesterday)
───────────────────────────────────────────────────────────────
Success Rate:          93.3%  (↓ 2.0%)
Avg Duration:          48.5s  (↑ 5.3%)
Human Interventions:   18.0%  (→ 0.0%)
Vision Fallbacks:      12.0%  (↑ 2.0%)

🚨 Regressions
───────────────────────────────────────────────────────────────
1. gt_lever_multi_step_v1
   - Step: step_3 (web.detect_apply_entry)
   - Error: UI_NOT_FOUND
   - Analysis: Apply button selector changed
   - Action: Vision update triggered

✅ Improvements
───────────────────────────────────────────────────────────────
- gt_greenhouse_cover_letter_v1: Duration improved by 15%

📋 Locator Stability
───────────────────────────────────────────────────────────────
Total UIRefs:          45
Stable (>80%):         42 (93.3%)
Degraded (50-80%):     2  (4.4%)
Broken (<50%):         1  (2.2%)

═══════════════════════════════════════════════════════════════
```

### 8.2 Dashboard Metrics (Grafana)

```
Panels:
1. Success Rate Over Time (line chart)
2. Duration Distribution (histogram)
3. Regression Count by Domain (bar chart)
4. Locator Stability Heatmap
5. Human Intervention Trend
6. Vision Fallback Trend
7. Active Alerts Table
```

---

## 9) Recovery Actions

### 9.1 On Regression Detection

| Severity | Auto Action | Manual Action |
|----------|-------------|---------------|
| **Critical** | Block deploy, Alert | Investigate immediately |
| **Major** | Alert, Create ticket | Review within 24h |
| **Minor** | Log | Review in sprint |

### 9.2 UIRef Auto-Update Flow

```
Locator fail → Vision fallback → Success
                    ↓
            Extract new locator
                    ↓
            Create UIRef update (learned)
                    ↓
            Run stability tests
                    ↓
            If stable: promote to validated
                    ↓
            PR for review → stable
```

---

## 10) وابستگی به سندهای دیگر

- **Event Model:** [event-model.md](event-model.md) — ساختار eventها
- **Artifact Store:** [artifact-store.md](artifact-store.md) — ذخیرهٔ golden traces
- **Learning Loop:** [learning-loop.md](learning-loop.md) — UIRef update از regression
- **Testing Strategy:** [testing-strategy.md](testing-strategy.md) — جایگاه regression در pyramid

---

**خلاصه:**

> **Golden Traces** اجراهای موفق مرجع هستند. **Replay Engine** آن‌ها را دوباره اجرا می‌کند. **Diff** تفاوت‌ها را پیدا می‌کند. **Metrics** روند را نشان می‌دهد. هدف: تشخیص زودهنگام regression و بهبود مداوم.
