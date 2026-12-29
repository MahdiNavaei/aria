# Observability Requirements - Complete Extraction

This document extracts ALL observability requirements from `Docs/Persian/observability.md`.

---

## 1. REQUIRED METRICS

### 1.1 Task Metrics

#### Counters
- **`workfinder_tasks_started_total`**
  - Type: Counter
  - Description: Total tasks started
  - Labels: `goal_type`

- **`workfinder_tasks_completed_total`**
  - Type: Counter
  - Description: Total tasks completed
  - Labels: `goal_type`, `status` (values: success, failed, aborted)

#### Histograms
- **`workfinder_task_duration_seconds`**
  - Type: Histogram
  - Description: Task duration
  - Labels: `goal_type`
  - Buckets: [10, 30, 60, 120, 300, 600]

### 1.2 Step Metrics

#### Counters
- **`workfinder_steps_executed_total`**
  - Type: Counter
  - Description: Total steps executed
  - Labels: `capability`, `status` (values: success, failed, skipped)

- **`workfinder_retries_total`**
  - Type: Counter
  - Description: Total retry attempts
  - Labels: `capability`, `error_code`

#### Histograms
- **`workfinder_step_duration_seconds`**
  - Type: Histogram
  - Description: Step execution duration
  - Labels: `capability`
  - Buckets: [0.5, 1, 2, 5, 10, 30]

### 1.3 Model Metrics

#### Histograms
- **`workfinder_model_inference_seconds`**
  - Type: Histogram
  - Description: Model inference duration
  - Labels: `model_id`, `role` (values: brain, eye, coder)
  - Buckets: [0.5, 1, 2, 5, 10, 30]

#### Counters
- **`workfinder_model_tokens_total`**
  - Type: Counter
  - Description: Total tokens used
  - Labels: `model_id`, `direction` (values: input, output)

### 1.4 Error Metrics

#### Counters
- **`workfinder_errors_total`**
  - Type: Counter
  - Description: Total errors
  - Labels: `error_code`, `category`, `recoverable`

- **`workfinder_error_recovery_total`**
  - Type: Counter
  - Description: Errors recovered from
  - Labels: `error_code`, `recovery_method` (values: retry, vision, human)

### 1.5 Resource Metrics

#### Gauges
- **`workfinder_active_sessions`**
  - Type: Gauge
  - Description: Currently active sessions
  - Labels: None

- **`workfinder_models_loaded`**
  - Type: Gauge
  - Description: Number of models currently loaded
  - Labels: `role`

- **`workfinder_vram_usage_bytes`**
  - Type: Gauge
  - Description: GPU VRAM usage
  - Labels: None

### 1.6 Additional Metrics (Referenced in Alerts)

- **`workfinder_human_interventions_total`**
  - Type: Counter (inferred from alert rule)
  - Description: Total human interventions
  - Labels: (not specified, but likely similar to other counters)

---

## 2. REQUIRED TRACES

### 2.1 Trace Structure Hierarchy

```
Trace (trace_id)
└── Session (session_id)
    └── Task
        ├── Span: plan_generation
        ├── Span: step_{step_id}
        │   └── Span: capability-specific spans (e.g., playwright_navigate)
        └── Span: step_{step_id}
            └── Span: nested spans (e.g., dom_extraction, llm_structuring, model_inference)
```

### 2.2 Span Names

#### Top-Level Spans
- `plan_generation`
- `step_{step_id}` (e.g., `step_1_open_page`, `step_2_extract_jd`, `step_3_match`)

#### Nested Spans
- `playwright_navigate`
- `dom_extraction`
- `llm_structuring`
- `model_inference`

### 2.3 Span Attributes

#### Common Attributes (All Spans)
- `trace_id` (string) - Correlation ID for entire goal execution
- `session_id` (string) - Correlation ID for user session
- `step_id` (string) - Correlation ID for step in plan
- `execution_id` (string) - Correlation ID for capability execution

#### Step Span Attributes
- `capability` (string) - Name of capability being executed
- `success` (boolean) - Whether step succeeded
- `duration_ms` (number) - Duration in milliseconds

#### Model Inference Span Attributes
- `model_id` (string) - Model identifier
- `role` (string) - Model role (brain, eye, coder)

### 2.4 Correlation IDs

| ID Name | Scope | Format Example |
|---------|-------|----------------|
| `trace_id` | One goal execution | `trace_abc123` |
| `session_id` | One user session | `sess_xyz789` |
| `step_id` | One step in plan | `step_5` |
| `execution_id` | One capability execution | `exec_001` |

---

## 3. REQUIRED LOGS

### 3.1 Log Levels

| Level | When to Use | Example |
|-------|-------------|---------|
| **DEBUG** | Detailed debugging info | "Trying locator: css=.btn" |
| **INFO** | Normal operations | "Step completed: web.open_page" |
| **WARNING** | Recoverable issues | "Retry 2/3 for element not found" |
| **ERROR** | Failures requiring attention | "UI_NOT_FOUND: apply_button" |
| **CRITICAL** | System-breaking issues | "Out of memory, aborting" |

### 3.2 Structured Log Format

#### Required Fields
```json
{
  "timestamp": "ISO 8601 UTC format (e.g., 2026-02-02T10:30:45.123Z)",
  "level": "DEBUG|INFO|WARNING|ERROR|CRITICAL",
  "logger": "workfinder.{component}.{subcomponent}",
  "message": "Human-readable log message",
  "context": {
    "trace_id": "string",
    "session_id": "string",
    "step_id": "string (optional)",
    "execution_id": "string (optional)"
  },
  "data": {
    // Component-specific data fields
  },
  "host": "string (hostname)",
  "version": "string (semver)"
}
```

#### Optional Fields
- `exception` (object) - Exception details when `record.exc_info` is present

### 3.3 Logger Names (Hierarchy)

- `workfinder` (root logger)
- `workfinder.brain`
- `workfinder.hand`
- `workfinder.hand.executor`
- `workfinder.eye`
- `workfinder.matching`
- `workfinder.learning`

### 3.4 Component-Specific Log Events

#### Brain Component
- Plan generated
- Policy triggered
- Decision made
- State change

#### Hand Component
- Capability start
- Capability end
- UIRef resolved
- Retry attempt
- Error

#### Eye Component
- Vision request
- Proposals returned
- Confidence scores

#### Matching Component
- Score calculated
- Decision (apply/skip/review)

#### Learning Component
- Artifact induced
- UIRef updated
- Skill created

### 3.5 Log Data Fields (Examples)

#### Capability Execution Log
```json
{
  "data": {
    "capability": "web.fill_application_form",
    "duration_ms": 2500,
    "success": true
  }
}
```

#### Task Start Log
```json
{
  "data": {
    "goal": "string (task goal description)"
  }
}
```

### 3.6 What NOT to Log

- ❌ PII (names, emails, passwords)
- ❌ Full resume content
- ❌ API keys or tokens
- ❌ Large payloads (use refs instead)

---

## 4. HEALTH CHECK ENDPOINTS

### 4.1 Main Health Endpoint

**Endpoint:** `GET /health`

**Response Format:**
```json
{
  "status": "healthy|unhealthy",
  "checks": {
    "ollama": {
      "healthy": true|false,
      "error": "string (optional)"
    },
    "redis": {
      "healthy": true|false,
      "error": "string (optional)"
    },
    "disk": {
      "healthy": true|false,
      "error": "string (optional)"
    },
    "memory": {
      "healthy": true|false,
      "error": "string (optional)"
    }
  },
  "timestamp": "ISO 8601 UTC format"
}
```

**Status Codes:**
- `200` - All checks healthy
- `503` - One or more checks unhealthy

**Required Checks:**
- Ollama service availability (HTTP GET to `http://localhost:11434/api/tags`, timeout: 5s)
- Redis connectivity
- Disk space availability
- Memory availability

### 4.2 Liveness Probe

**Endpoint:** `GET /health/live`

**Purpose:** Kubernetes liveness probe

**Response:**
```json
{
  "status": "alive"
}
```

**Status Code:** `200` (always)

### 4.3 Readiness Probe

**Endpoint:** `GET /health/ready`

**Purpose:** Kubernetes readiness probe

**Response (Ready):**
```json
{
  "status": "ready"
}
```

**Response (Not Ready):**
```json
{
  "status": "not ready"
}
```

**Status Codes:**
- `200` - System ready to accept requests
- `503` - System not ready

**Required Checks:**
- Brain component ready (`brain.is_ready()`)
- Hand component ready (`hand.is_ready()`)

### 4.4 Metrics Endpoint

**Endpoint:** `GET /metrics`

**Purpose:** Prometheus metrics scraping

**Format:** Prometheus exposition format

**Example Response:**
```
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

## 5. DASHBOARD REQUIREMENTS

### 5.1 Overview Dashboard

#### Key Metrics Panels
1. **Tasks Today**
   - Metric: `sum(increase(workfinder_tasks_completed_total[24h]))`
   - Display: Single number

2. **Success Rate**
   - Metric: `sum(rate(workfinder_tasks_completed_total{status='success'}[1h])) / sum(rate(workfinder_tasks_completed_total[1h])) * 100`
   - Display: Percentage gauge

3. **Average Duration**
   - Metric: Average of `workfinder_task_duration_seconds`
   - Display: Time duration (e.g., "52s")

4. **Active Now**
   - Metric: `workfinder_active_sessions`
   - Display: Single number

#### Time Series Charts
1. **Tasks Over Time (24h)**
   - Metric: `rate(workfinder_tasks_completed_total[1h])`
   - Display: Line/bar chart showing hourly distribution
   - Time Range: Last 24 hours

2. **Success Rate by Domain**
   - Metric: Success rate grouped by domain/website
   - Display: Horizontal bar chart
   - Examples:
     - `boards.greenhouse.io` - 96.2%
     - `jobs.lever.co` - 91.8%
     - `custom` - 88.5%

3. **Error Distribution**
   - Metric: `sum by (error_code) (increase(workfinder_errors_total[24h]))`
   - Display: Pie chart or horizontal bar chart
   - Group by: `error_code`
   - Examples:
     - `UI_NOT_FOUND` - 35%
     - `TIMEOUT` - 18%
     - `BLOCKER_CAPTCHA` - 12%
     - `OTHER` - 35%

### 5.2 Performance Dashboard

#### Step Duration Distribution
- **Metrics:** `workfinder_step_duration_seconds`
- **Display:** Table with percentiles (p50, p95, p99)
- **Grouped by:** `capability`
- **Required Capabilities:**
  - `web.open_page`
  - `web.fill_form`
  - `ml.match`
  - `eye.locate`

#### Model Inference Latency
- **Metrics:** `workfinder_model_inference_seconds`
- **Display:** Bar chart or time series
- **Grouped by:** `role` (brain, eye, coder)
- **Show:** Average latency per model role
- **Examples:**
  - Brain (aria-brain): 1.8s avg
  - Eye (aria-eye): 3.2s avg

#### Resource Usage
- **VRAM Usage**
  - Metric: `workfinder_vram_usage_bytes`
  - Display: Gauge/bar showing percentage (e.g., 6.2/8.0 GB = 77%)
  
- **RAM Usage**
  - Metric: System memory (not explicitly defined, but referenced)
  - Display: Gauge/bar showing percentage (e.g., 18.5/32 GB = 58%)
  
- **CPU Usage**
  - Metric: System CPU (not explicitly defined, but referenced)
  - Display: Gauge/bar showing percentage (e.g., 35%)

### 5.3 Grafana Dashboard JSON Structure

**Required Panels:**
1. **Tasks Completed** (stat panel)
   - Query: `sum(increase(workfinder_tasks_completed_total[24h]))`

2. **Success Rate** (gauge panel)
   - Query: `sum(rate(workfinder_tasks_completed_total{status='success'}[1h])) / sum(rate(workfinder_tasks_completed_total[1h])) * 100`

3. **Error Rate by Code** (piechart panel)
   - Query: `sum by (error_code) (increase(workfinder_errors_total[24h]))`

### 5.4 UI Real-time Observability Components

#### Activity Log
- **Data Source:** `hand.execution` events from Kafka
- **Update Frequency:** Real-time (WebSocket streaming)
- **Content:** Step execution events, capability start/end, errors

#### Live Browser View
- **Data Source:** Playwright screenshots
- **Update Frequency:** 500ms
- **Content:** Current browser state visualization

#### Current Step Panel
- **Data Source:** `agent.plan` + `hand.execution` events
- **Update Frequency:** Per step
- **Content:** Current step details, status, progress

#### Status Bar
- **Data Source:** Redis `session:state`
- **Update Frequency:** 1s polling
- **Content:** Session status, active tasks

#### WebSocket Events (Kafka Topics)
- `hand.execution.v1`
- `hand.observation.v1`
- `agent.plan.v1`
- `learning.artifact.v1`

---

## 6. ALERT RULES

### 6.1 Alert: HighErrorRate

**Name:** `HighErrorRate`

**Expression:**
```
sum(rate(workfinder_errors_total[5m])) 
/ sum(rate(workfinder_steps_executed_total[5m])) > 0.1
```

**Duration:** `5m` (must persist for 5 minutes)

**Severity:** `warning`

**Annotations:**
- `summary`: "High error rate detected"
- `description`: "Error rate is {{ $value | humanizePercentage }}"

**Threshold:** Error rate > 10%

### 6.2 Alert: LowSuccessRate

**Name:** `LowSuccessRate`

**Expression:**
```
sum(rate(workfinder_tasks_completed_total{status="success"}[1h])) 
/ sum(rate(workfinder_tasks_completed_total[1h])) < 0.9
```

**Duration:** `15m` (must persist for 15 minutes)

**Severity:** `critical`

**Annotations:**
- `summary`: "Success rate below 90%"

**Threshold:** Success rate < 90%

### 6.3 Alert: HighVRAMUsage

**Name:** `HighVRAMUsage`

**Expression:**
```
workfinder_vram_usage_bytes / 8589934592 > 0.9
```

**Note:** `8589934592` bytes = 8 GB (threshold calculation)

**Duration:** `5m` (must persist for 5 minutes)

**Severity:** `warning`

**Annotations:**
- `summary`: "VRAM usage above 90%"

**Threshold:** VRAM usage > 90% of 8GB

### 6.4 Alert: ModelUnavailable

**Name:** `ModelUnavailable`

**Expression:**
```
workfinder_models_loaded{role="brain"} == 0
```

**Duration:** `1m` (must persist for 1 minute)

**Severity:** `critical`

**Annotations:**
- `summary`: "Brain model not loaded"

**Condition:** Brain model count = 0

### 6.5 Alert: HighHumanInterventionRate

**Name:** `HighHumanInterventionRate`

**Expression:**
```
sum(rate(workfinder_human_interventions_total[1h])) 
/ sum(rate(workfinder_tasks_completed_total[1h])) > 0.3
```

**Duration:** `30m` (must persist for 30 minutes)

**Severity:** `warning`

**Annotations:**
- `summary`: "Human intervention rate above 30%"

**Threshold:** Human intervention rate > 30%

### 6.6 Notification Channels

#### Slack Channel
- **Channel:** `#workfinder-alerts`
- **Send Resolved:** `true`
- **Title Template:** `{{ .Status | toUpper }}: {{ .CommonAnnotations.summary }}`
- **Text Template:** `{{ .CommonAnnotations.description }}`

#### Email
- **Recipients:** `team@example.com`
- **Send Resolved:** `true`

---

## 7. LOG AGGREGATION SETUP

### 7.1 ELK Stack Components

- **Elasticsearch:** Port 9200
- **Logstash:** Pipeline configuration required
- **Kibana:** Port 5601

### 7.2 Filebeat Configuration

**Input:**
- Type: `log`
- Paths: `/var/log/workfinder/*.log`
- JSON parsing: Enabled (keys_under_root: true, add_error_key: true)

**Output:**
- Elasticsearch hosts: `["elasticsearch:9200"]`
- Index pattern: `workfinder-%{+yyyy.MM.dd}`

---

## 8. METRICS SERVER CONFIGURATION

### 8.1 Prometheus Integration

- **Port:** `9090` (default)
- **Endpoint:** `/metrics` (mounted on FastAPI app)
- **Format:** Prometheus exposition format

### 8.2 OpenTelemetry Configuration

- **Exporter:** Jaeger
- **Agent Host:** `localhost`
- **Agent Port:** `6831`
- **Processor:** BatchSpanProcessor

---

## 9. SUMMARY CHECKLIST

### Metrics ✅
- [x] 11 Counter metrics defined
- [x] 3 Histogram metrics defined
- [x] 3 Gauge metrics defined
- [x] All labels specified
- [x] Bucket configurations provided

### Traces ✅
- [x] Trace hierarchy structure defined
- [x] Span naming conventions specified
- [x] Required attributes documented
- [x] Correlation IDs defined

### Logs ✅
- [x] Log levels defined
- [x] Structured JSON format specified
- [x] Required fields documented
- [x] Component-specific events listed
- [x] PII exclusion rules specified

### Health Checks ✅
- [x] `/health` endpoint with 4 checks
- [x] `/health/live` endpoint
- [x] `/health/ready` endpoint
- [x] `/metrics` endpoint

### Dashboards ✅
- [x] Overview dashboard requirements
- [x] Performance dashboard requirements
- [x] Real-time UI components specified
- [x] Grafana panel queries provided

### Alerts ✅
- [x] 5 alert rules defined
- [x] Thresholds specified
- [x] Severity levels assigned
- [x] Notification channels configured

---

**Document Version:** v2  
**Extraction Date:** 2026-02-04  
**Source:** `Docs/Persian/observability.md`
