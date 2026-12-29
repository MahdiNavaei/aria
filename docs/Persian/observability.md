---
title: "Observability — Logging, Metrics & Monitoring"
version: v2
date: "2026-02-02"
---

# Observability

این سند استراتژی **Logging**, **Metrics** و **Monitoring** پروژهٔ WorkFinder را تعریف می‌کند.

---

## 1) Three Pillars of Observability

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Logging   │    │   Metrics   │    │   Tracing   │
│  (What?)    │    │  (How much?)│    │  (Where?)   │
└─────────────┘    └─────────────┘    └─────────────┘
      │                  │                  │
      └──────────────────┼──────────────────┘
                         ▼
              ┌─────────────────────┐
              │    Observability    │
              │    Dashboard        │
              └─────────────────────┘
```

---

## 2) Logging

### 2.1 Log Levels

| Level | When to Use | Example |
|-------|-------------|---------|
| **DEBUG** | Detailed debugging info | "Trying locator: css=.btn" |
| **INFO** | Normal operations | "Step completed: web.open_page" |
| **WARNING** | Recoverable issues | "Retry 2/3 for element not found" |
| **ERROR** | Failures requiring attention | "UI_NOT_FOUND: apply_button" |
| **CRITICAL** | System-breaking issues | "Out of memory, aborting" |

### 2.2 Structured Log Format

```json
{
  "timestamp": "2026-02-02T10:30:45.123Z",
  "level": "INFO",
  "logger": "workfinder.hand.executor",
  "message": "Capability executed successfully",
  "context": {
    "trace_id": "trace_abc123",
    "session_id": "sess_xyz789",
    "step_id": "step_5",
    "execution_id": "exec_001"
  },
  "data": {
    "capability": "web.fill_application_form",
    "duration_ms": 2500,
    "success": true
  },
  "host": "workfinder-01",
  "version": "1.0.0"
}
```

### 2.3 Logger Configuration

```python
# workfinder/utils/logging.py
import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "context": getattr(record, "context", {}),
            "data": getattr(record, "data", {}),
        }
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

def setup_logging(level: str = "INFO", log_file: str = "logs/workfinder.log"):
    root_logger = logging.getLogger("workfinder")
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(file_handler)
    
    return root_logger
```

### 2.4 Contextual Logging

```python
import logging
from contextvars import ContextVar

# Context variables
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
session_id_var: ContextVar[str] = ContextVar("session_id", default="")

class ContextLogger(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        kwargs.setdefault("extra", {})
        kwargs["extra"]["context"] = {
            "trace_id": trace_id_var.get(),
            "session_id": session_id_var.get(),
        }
        return msg, kwargs

# Usage
logger = ContextLogger(logging.getLogger("workfinder.brain"), {})

async def run_task(goal: str):
    trace_id_var.set(f"trace_{uuid4().hex[:12]}")
    logger.info("Starting task", extra={"data": {"goal": goal}})
```

### 2.5 What to Log

| Component | Log Events |
|-----------|------------|
| **Brain** | Plan generated, Policy triggered, Decision made, State change |
| **Hand** | Capability start/end, UIRef resolved, Retry attempt, Error |
| **Eye** | Vision request, Proposals returned, Confidence scores |
| **Matching** | Score calculated, Decision (apply/skip/review) |
| **Learning** | Artifact induced, UIRef updated, Skill created |

### 2.6 What NOT to Log

- ❌ PII (names, emails, passwords)
- ❌ Full resume content
- ❌ API keys or tokens
- ❌ Large payloads (use refs instead)

---

## 3) Metrics

### 3.1 Metrics Types

| Type | Description | Example |
|------|-------------|---------|
| **Counter** | Cumulative count | `tasks_completed_total` |
| **Gauge** | Current value | `active_sessions` |
| **Histogram** | Distribution | `step_duration_seconds` |
| **Summary** | Quantiles | `model_inference_seconds` |

### 3.2 Key Metrics

#### 3.2.1 Task Metrics

```python
# Counters
tasks_started_total = Counter(
    "workfinder_tasks_started_total",
    "Total tasks started",
    ["goal_type"]
)

tasks_completed_total = Counter(
    "workfinder_tasks_completed_total",
    "Total tasks completed",
    ["goal_type", "status"]  # status: success, failed, aborted
)

# Histograms
task_duration_seconds = Histogram(
    "workfinder_task_duration_seconds",
    "Task duration",
    ["goal_type"],
    buckets=[10, 30, 60, 120, 300, 600]
)
```

#### 3.2.2 Step Metrics

```python
steps_executed_total = Counter(
    "workfinder_steps_executed_total",
    "Total steps executed",
    ["capability", "status"]  # status: success, failed, skipped
)

step_duration_seconds = Histogram(
    "workfinder_step_duration_seconds",
    "Step execution duration",
    ["capability"],
    buckets=[0.5, 1, 2, 5, 10, 30]
)

retries_total = Counter(
    "workfinder_retries_total",
    "Total retry attempts",
    ["capability", "error_code"]
)
```

#### 3.2.3 Model Metrics

```python
model_inference_seconds = Histogram(
    "workfinder_model_inference_seconds",
    "Model inference duration",
    ["model_id", "role"],  # role: brain, eye, coder
    buckets=[0.5, 1, 2, 5, 10, 30]
)

model_tokens_used = Counter(
    "workfinder_model_tokens_total",
    "Total tokens used",
    ["model_id", "direction"]  # direction: input, output
)
```

#### 3.2.4 Error Metrics

```python
errors_total = Counter(
    "workfinder_errors_total",
    "Total errors",
    ["error_code", "category", "recoverable"]
)

error_recovery_total = Counter(
    "workfinder_error_recovery_total",
    "Errors recovered from",
    ["error_code", "recovery_method"]  # retry, vision, human
)
```

#### 3.2.5 Resource Metrics

```python
active_sessions = Gauge(
    "workfinder_active_sessions",
    "Currently active sessions"
)

models_loaded = Gauge(
    "workfinder_models_loaded",
    "Number of models currently loaded",
    ["role"]
)

vram_usage_bytes = Gauge(
    "workfinder_vram_usage_bytes",
    "GPU VRAM usage"
)
```

### 3.3 Prometheus Integration

```python
# workfinder/utils/metrics.py
from prometheus_client import start_http_server, Counter, Histogram, Gauge

# Start metrics server
def start_metrics_server(port: int = 9090):
    start_http_server(port)

# FastAPI integration
from prometheus_client import make_asgi_app

def add_metrics_endpoint(app):
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)
```

### 3.4 Metrics Endpoint

```
GET /metrics

# HELP workfinder_tasks_completed_total Total tasks completed
# TYPE workfinder_tasks_completed_total counter
workfinder_tasks_completed_total{goal_type="job_apply",status="success"} 42
workfinder_tasks_completed_total{goal_type="job_apply",status="failed"} 3

# HELP workfinder_step_duration_seconds Step execution duration
# TYPE workfinder_step_duration_seconds histogram
workfinder_step_duration_seconds_bucket{capability="web.open_page",le="0.5"} 10
workfinder_step_duration_seconds_bucket{capability="web.open_page",le="1"} 25
...
```

---

## 4) Tracing

### 4.1 Trace Structure

```
Trace: trace_abc123
└── Session: sess_xyz789
    └── Task: Apply to TechCorp
        ├── Span: plan_generation (2.5s)
        ├── Span: step_1_open_page (3.2s)
        │   └── Span: playwright_navigate (3.0s)
        ├── Span: step_2_extract_jd (1.8s)
        │   ├── Span: dom_extraction (0.5s)
        │   └── Span: llm_structuring (1.2s)
        └── Span: step_3_match (1.5s)
            └── Span: model_inference (1.3s)
```

### 4.2 Correlation IDs

| ID | Scope | Example |
|----|-------|---------|
| `trace_id` | یک goal execution | `trace_abc123` |
| `session_id` | یک session کاربر | `sess_xyz789` |
| `step_id` | یک step در plan | `step_5` |
| `execution_id` | یک capability execution | `exec_001` |

### 4.3 OpenTelemetry Integration

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger import JaegerExporter

# Setup
provider = TracerProvider()
processor = BatchSpanProcessor(JaegerExporter(
    agent_host_name="localhost",
    agent_port=6831,
))
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

tracer = trace.get_tracer("workfinder")

# Usage
async def execute_step(step: PlannedStep):
    with tracer.start_as_current_span(f"step_{step.step_id}") as span:
        span.set_attribute("capability", step.capability)
        span.set_attribute("trace_id", trace_id_var.get())
        
        result = await hand.execute(step)
        
        span.set_attribute("success", result.success)
        span.set_attribute("duration_ms", result.metrics.duration_ms)
        
        return result
```

---

## 5) Dashboards

### 5.1 Overview Dashboard

```
┌─────────────────────────────────────────────────────────────────────┐
│                    WorkFinder Overview                              │
├─────────────────┬─────────────────┬─────────────────┬──────────────┤
│  Tasks Today    │  Success Rate   │  Avg Duration   │ Active Now   │
│      127        │     94.5%       │     52s         │     3        │
├─────────────────┴─────────────────┴─────────────────┴──────────────┤
│                                                                     │
│  Tasks Over Time (24h)                                             │
│  ▃▄▅▆▇█▇▆▅▄▃▂▁▁▂▃▄▅▆▇█▇▆▅                                          │
│  00  02  04  06  08  10  12  14  16  18  20  22                    │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Success Rate by Domain                                            │
│  ┌──────────────────────┬────────┐                                 │
│  │ boards.greenhouse.io │ 96.2%  │ ████████████████████            │
│  │ jobs.lever.co        │ 91.8%  │ ██████████████████              │
│  │ custom               │ 88.5%  │ █████████████████               │
│  └──────────────────────┴────────┘                                 │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Error Distribution                                                │
│  UI_NOT_FOUND:     ████████  (35%)                                 │
│  TIMEOUT:          ████      (18%)                                 │
│  BLOCKER_CAPTCHA:  ███       (12%)                                 │
│  OTHER:            ████████  (35%)                                 │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.2 Performance Dashboard

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Performance Metrics                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Step Duration Distribution (p50, p95, p99)                        │
│  ┌────────────────────┬────────┬────────┬────────┐                 │
│  │ web.open_page      │ 2.1s   │ 4.5s   │ 8.2s   │                 │
│  │ web.fill_form      │ 8.5s   │ 15.2s  │ 25.0s  │                 │
│  │ ml.match           │ 1.2s   │ 2.1s   │ 3.5s   │                 │
│  │ eye.locate         │ 3.5s   │ 6.2s   │ 10.0s  │                 │
│  └────────────────────┴────────┴────────┴────────┘                 │
│                                                                     │
│  Model Inference Latency                                           │
│  Brain (aria-brain):   █████████████  1.8s avg                     │
│  Eye (aria-eye):       ████████████████████  3.2s avg              │
│                                                                     │
│  Resource Usage                                                    │
│  VRAM: ████████████░░░░  6.2/8.0 GB (77%)                          │
│  RAM:  ████████░░░░░░░░  18.5/32 GB (58%)                          │
│  CPU:  ██████░░░░░░░░░░  35%                                       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.3 Grafana Dashboard JSON

```json
{
  "title": "WorkFinder Overview",
  "panels": [
    {
      "title": "Tasks Completed",
      "type": "stat",
      "targets": [{
        "expr": "sum(increase(workfinder_tasks_completed_total[24h]))"
      }]
    },
    {
      "title": "Success Rate",
      "type": "gauge",
      "targets": [{
        "expr": "sum(rate(workfinder_tasks_completed_total{status='success'}[1h])) / sum(rate(workfinder_tasks_completed_total[1h])) * 100"
      }]
    },
    {
      "title": "Error Rate by Code",
      "type": "piechart",
      "targets": [{
        "expr": "sum by (error_code) (increase(workfinder_errors_total[24h]))"
      }]
    }
  ]
}
```

---

## 6) Alerting

### 6.1 Alert Rules

```yaml
# alerts/workfinder.yml
groups:
  - name: workfinder
    rules:
      - alert: HighErrorRate
        expr: |
          sum(rate(workfinder_errors_total[5m])) 
          / sum(rate(workfinder_steps_executed_total[5m])) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }}"

      - alert: LowSuccessRate
        expr: |
          sum(rate(workfinder_tasks_completed_total{status="success"}[1h])) 
          / sum(rate(workfinder_tasks_completed_total[1h])) < 0.9
        for: 15m
        labels:
          severity: critical
        annotations:
          summary: "Success rate below 90%"

      - alert: HighVRAMUsage
        expr: workfinder_vram_usage_bytes / 8589934592 > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "VRAM usage above 90%"

      - alert: ModelUnavailable
        expr: workfinder_models_loaded{role="brain"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Brain model not loaded"

      - alert: HighHumanInterventionRate
        expr: |
          sum(rate(workfinder_human_interventions_total[1h])) 
          / sum(rate(workfinder_tasks_completed_total[1h])) > 0.3
        for: 30m
        labels:
          severity: warning
        annotations:
          summary: "Human intervention rate above 30%"
```

### 6.2 Notification Channels

```yaml
# alertmanager.yml
receivers:
  - name: slack
    slack_configs:
      - channel: '#workfinder-alerts'
        send_resolved: true
        title: '{{ .Status | toUpper }}: {{ .CommonAnnotations.summary }}'
        text: '{{ .CommonAnnotations.description }}'

  - name: email
    email_configs:
      - to: 'team@example.com'
        send_resolved: true
```

---

## 7) Log Aggregation

### 7.1 ELK Stack Setup

```yaml
# docker-compose.logging.yml
services:
  elasticsearch:
    image: elasticsearch:8.10.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"

  logstash:
    image: logstash:8.10.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
    depends_on:
      - elasticsearch

  kibana:
    image: kibana:8.10.0
    ports:
      - "5601:5601"
    depends_on:
      - elasticsearch
```

### 7.2 Filebeat Configuration

```yaml
# filebeat.yml
filebeat.inputs:
  - type: log
    enabled: true
    paths:
      - /var/log/workfinder/*.log
    json:
      keys_under_root: true
      add_error_key: true

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  index: "workfinder-%{+yyyy.MM.dd}"
```

---

## 8) Health Checks

### 8.1 Health Endpoint

```python
# workfinder/api.py
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/health")
async def health_check():
    checks = {
        "ollama": await check_ollama(),
        "redis": await check_redis(),
        "disk": check_disk_space(),
        "memory": check_memory(),
    }
    
    all_healthy = all(c["healthy"] for c in checks.values())
    status_code = 200 if all_healthy else 503
    
    return Response(
        content=json.dumps({
            "status": "healthy" if all_healthy else "unhealthy",
            "checks": checks,
            "timestamp": datetime.utcnow().isoformat()
        }),
        status_code=status_code,
        media_type="application/json"
    )

async def check_ollama():
    try:
        response = await httpx.get("http://localhost:11434/api/tags", timeout=5)
        return {"healthy": response.status_code == 200}
    except Exception as e:
        return {"healthy": False, "error": str(e)}
```

### 8.2 Liveness & Readiness

```python
@app.get("/health/live")
async def liveness():
    """Kubernetes liveness probe"""
    return {"status": "alive"}

@app.get("/health/ready")
async def readiness():
    """Kubernetes readiness probe"""
    # Check if system is ready to accept requests
    brain_ready = await brain.is_ready()
    hand_ready = await hand.is_ready()
    
    if brain_ready and hand_ready:
        return {"status": "ready"}
    else:
        return Response(status_code=503, content='{"status": "not ready"}')
```

---

---

## 9) UI Real-time Observability

UI از طریق WebSocket events را از Kafka دریافت می‌کند و به کاربر نمایش می‌دهد.

### 9.1 WebSocket Streaming

```
Kafka Topics                WebSocket Server              UI
─────────────               ────────────────              ──
hand.execution.v1    ─────►    │                          │
hand.observation.v1  ─────►    │  Filter by session_id    │
agent.plan.v1        ─────►    │        │                 │
learning.artifact.v1 ─────►    │        ▼                 │
                               │  WebSocket Stream ──────► Activity Log
                               │                          │  Live View
                               │                          │  Step Panel
```

### 9.2 UI Dashboard Components

| Component | Data Source | Update Frequency |
|-----------|-------------|------------------|
| **Activity Log** | hand.execution events | Real-time |
| **Live Browser View** | Playwright screenshots | 500ms |
| **Current Step** | agent.plan + hand.execution | Per step |
| **Status Bar** | Redis session:state | 1s polling |

**جزئیات کامل:** [ui-design.md](ui-design.md)

---

## 10) وابستگی به سندهای دیگر

- **Error Taxonomy:** [error-taxonomy.md](error-taxonomy.md) — error codes for metrics
- **Event Model:** [event-model.md](event-model.md) — correlation IDs
- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka/Redis
- **UI Design:** [ui-design.md](ui-design.md) — UI observability components
- **Deployment Guide:** [deployment-guide.md](deployment-guide.md) — monitoring setup

---

**خلاصه:**

> **Logging:** JSON structured با trace_id. **Metrics:** Prometheus counters/histograms. **Tracing:** OpenTelemetry spans. **Alerting:** بر اساس thresholds. **UI:** Real-time streaming via WebSocket. هدف: دید کامل به رفتار سیستم.
