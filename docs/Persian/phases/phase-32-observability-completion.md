---
title: "Phase 32: Observability Completion"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-25", "phase-30", "phase-31"]
enables: ["phase-33"]
---

# فاز ۳۲: Observability Completion

## 🎯 هدف فاز

تکمیل سیستم observability:
- **Prometheus Alert Rules** — هشدارهای خودکار
- **Grafana Dashboards** — داشبوردهای production
- **Event Validation** — اعتبارسنجی events
- **Keyboard Shortcuts** — میانبرهای UI (از فاز 15)

## 📋 ساختار فولدرها

```bash
mkdir -p config/prometheus
mkdir -p config/alertmanager
mkdir -p config/grafana/dashboards
mkdir -p src/aria/core/events

touch config/prometheus/alerts.yml
touch config/alertmanager/config.yml
touch config/grafana/dashboards/aria-overview.json
touch config/grafana/dashboards/aria-performance.json
touch config/grafana/dashboards/aria-learning.json
touch src/aria/core/events/validator.py
```

---

## بخش ۱: Prometheus Alert Rules

### گام ۱: Alert Rules

```yaml
# config/prometheus/alerts.yml
groups:
  - name: aria-alerts
    rules:
      # High Error Rate
      - alert: HighErrorRate
        expr: |
          sum(rate(aria_execution_errors_total[5m])) / 
          sum(rate(aria_execution_total[5m])) > 0.10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} over the last 5 minutes"

      # Low Success Rate
      - alert: LowSuccessRate
        expr: |
          sum(rate(aria_task_success_total[10m])) / 
          sum(rate(aria_task_total[10m])) < 0.90
        for: 10m
        labels:
          severity: critical
        annotations:
          summary: "Low success rate"
          description: "Success rate dropped to {{ $value | humanizePercentage }}"

      # High VRAM Usage
      - alert: HighVRAMUsage
        expr: aria_vram_usage_bytes / aria_vram_total_bytes > 0.90
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High VRAM usage"
          description: "VRAM usage is at {{ $value | humanizePercentage }}"

      # Model Unavailable
      - alert: ModelUnavailable
        expr: aria_model_available == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Model unavailable"
          description: "Model {{ $labels.model }} is not responding"

      # High Human Intervention Rate
      - alert: HighHumanInterventionRate
        expr: |
          sum(rate(aria_hitl_requests_total[15m])) / 
          sum(rate(aria_execution_total[15m])) > 0.30
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "High HITL rate"
          description: "HITL rate is {{ $value | humanizePercentage }} - consider improving automation"

      # Artifact Health Degraded
      - alert: ArtifactHealthDegraded
        expr: aria_artifact_success_rate < 0.70
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Artifact health degraded"
          description: "Artifact {{ $labels.artifact_id }} has {{ $value | humanizePercentage }} success rate"

      # API Latency High
      - alert: HighAPILatency
        expr: histogram_quantile(0.95, rate(aria_api_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High API latency"
          description: "95th percentile latency is {{ $value }}s"

      # Redis Connection Down
      - alert: RedisDown
        expr: aria_redis_connected == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis connection lost"
          description: "Cannot connect to Redis"

      # Kafka Lag High
      - alert: KafkaConsumerLag
        expr: aria_kafka_consumer_lag > 1000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High Kafka consumer lag"
          description: "Consumer lag is {{ $value }} messages"
```

### گام ۲: AlertManager Config

```yaml
# config/alertmanager/config.yml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'severity']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  receiver: 'default'
  
  routes:
    - match:
        severity: critical
      receiver: 'critical'
      continue: true
    
    - match:
        severity: warning
      receiver: 'warning'

receivers:
  - name: 'default'
    # Webhook for logging
    webhook_configs:
      - url: 'http://localhost:8000/api/alerts/webhook'

  - name: 'critical'
    # Email for critical alerts
    email_configs:
      - to: 'admin@example.com'
        from: 'aria-alerts@example.com'
        smarthost: 'smtp.example.com:587'
        require_tls: true
        # auth_username: ''
        # auth_password: ''
    
    # Slack webhook (optional)
    # slack_configs:
    #   - api_url: 'https://hooks.slack.com/services/xxx'
    #     channel: '#aria-alerts'

  - name: 'warning'
    # Just log warnings
    webhook_configs:
      - url: 'http://localhost:8000/api/alerts/webhook'

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname']
```

---

## بخش ۲: Grafana Dashboards

### گام ۳: Overview Dashboard

```json
// config/grafana/dashboards/aria-overview.json
{
  "dashboard": {
    "title": "ARIA Overview",
    "uid": "aria-overview",
    "tags": ["aria", "overview"],
    "timezone": "browser",
    "panels": [
      {
        "title": "Task Success Rate",
        "type": "gauge",
        "gridPos": {"x": 0, "y": 0, "w": 6, "h": 6},
        "targets": [{
          "expr": "sum(rate(aria_task_success_total[1h])) / sum(rate(aria_task_total[1h])) * 100",
          "legendFormat": "Success Rate"
        }],
        "fieldConfig": {
          "defaults": {
            "unit": "percent",
            "min": 0,
            "max": 100,
            "thresholds": {
              "mode": "absolute",
              "steps": [
                {"color": "red", "value": 0},
                {"color": "yellow", "value": 70},
                {"color": "green", "value": 90}
              ]
            }
          }
        }
      },
      {
        "title": "Active Sessions",
        "type": "stat",
        "gridPos": {"x": 6, "y": 0, "w": 3, "h": 3},
        "targets": [{
          "expr": "aria_active_sessions",
          "legendFormat": "Sessions"
        }]
      },
      {
        "title": "Error Distribution",
        "type": "piechart",
        "gridPos": {"x": 9, "y": 0, "w": 6, "h": 6},
        "targets": [{
          "expr": "sum by (error_code) (aria_execution_errors_total)",
          "legendFormat": "{{error_code}}"
        }]
      },
      {
        "title": "Response Time (p95)",
        "type": "timeseries",
        "gridPos": {"x": 0, "y": 6, "w": 12, "h": 6},
        "targets": [{
          "expr": "histogram_quantile(0.95, rate(aria_api_request_duration_seconds_bucket[5m]))",
          "legendFormat": "p95"
        }, {
          "expr": "histogram_quantile(0.50, rate(aria_api_request_duration_seconds_bucket[5m]))",
          "legendFormat": "p50"
        }],
        "fieldConfig": {
          "defaults": {
            "unit": "s"
          }
        }
      },
      {
        "title": "HITL Rate",
        "type": "timeseries",
        "gridPos": {"x": 12, "y": 0, "w": 12, "h": 6},
        "targets": [{
          "expr": "sum(rate(aria_hitl_requests_total[5m])) / sum(rate(aria_execution_total[5m])) * 100",
          "legendFormat": "HITL Rate %"
        }]
      }
    ],
    "refresh": "30s",
    "time": {"from": "now-6h", "to": "now"}
  }
}
```

---

## بخش ۳: Event Validation

### گام ۴: EventValidator

```python
# src/aria/core/events/validator.py
"""
Event Validator for ARIA.

Validates events before publishing:
- Payload size limit
- PII exclusion
- Required fields
- Format validation
"""

import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Event validation error."""
    pass


class ValidationResult(BaseModel):
    """Result of event validation."""
    valid: bool
    errors: list[str] = []
    warnings: list[str] = []


class EventValidator:
    """
    Validates events before publishing.
    
    Rules:
    - Max payload size: 256 KB
    - Required fields: schema_version, event_id, event_type, produced_at, session_id, trace_id
    - No raw PII in payload
    - Refs only for heavy data
    """
    
    MAX_PAYLOAD_KB = 256
    
    REQUIRED_BASE_FIELDS = [
        "schema_version",
        "event_id", 
        "event_type",
        "produced_at",
        "session_id",
        "trace_id"
    ]
    
    PII_PATTERNS = [
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 'email'),
        (r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b', 'phone'),
        (r'\b\d{10}\b', 'national_id'),
        (r'password["\']?\s*[:=]\s*["\']?[^"\']+', 'password'),
    ]
    
    def __init__(self):
        self._pii_regexes = [
            (re.compile(pattern, re.IGNORECASE), name)
            for pattern, name in self.PII_PATTERNS
        ]
    
    def validate_event(self, event: dict[str, Any]) -> ValidationResult:
        """
        Validate an event.
        
        Args:
            event: Event dict to validate
        
        Returns:
            ValidationResult with errors/warnings
        """
        errors = []
        warnings = []
        
        # Check payload size
        size_result = self.check_payload_size(event)
        if not size_result[0]:
            errors.append(size_result[1])
        
        # Check required fields
        fields_result = self.check_required_fields(event)
        if not fields_result[0]:
            errors.extend(fields_result[1])
        
        # Check PII
        pii_result = self.check_pii_exclusion(event)
        if not pii_result[0]:
            errors.extend(pii_result[1])
        
        # Check format
        format_result = self.check_format(event)
        if not format_result[0]:
            warnings.extend(format_result[1])
        
        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    def check_payload_size(
        self,
        event: dict,
        max_kb: int | None = None
    ) -> tuple[bool, str | None]:
        """Check payload size."""
        import json
        
        max_kb = max_kb or self.MAX_PAYLOAD_KB
        
        try:
            size_bytes = len(json.dumps(event).encode('utf-8'))
            size_kb = size_bytes / 1024
            
            if size_kb > max_kb:
                return False, f"Payload too large: {size_kb:.1f}KB > {max_kb}KB"
            
            return True, None
            
        except Exception as e:
            return False, f"Cannot serialize event: {e}"
    
    def check_pii_exclusion(self, event: dict) -> tuple[bool, list[str]]:
        """Check for PII in event payload."""
        errors = []
        
        def check_value(value: Any, path: str) -> None:
            if isinstance(value, str):
                for regex, pii_type in self._pii_regexes:
                    if regex.search(value):
                        errors.append(f"PII detected ({pii_type}) at {path}")
            elif isinstance(value, dict):
                for k, v in value.items():
                    check_value(v, f"{path}.{k}")
            elif isinstance(value, list):
                for i, v in enumerate(value):
                    check_value(v, f"{path}[{i}]")
        
        check_value(event, "root")
        
        return len(errors) == 0, errors
    
    def check_format(self, event: dict) -> tuple[bool, list[str]]:
        """Check format conventions."""
        warnings = []
        
        # Check ISO-8601 timestamps
        for field in ["produced_at", "timestamp", "created_at"]:
            if field in event:
                value = event[field]
                if isinstance(value, str):
                    try:
                        datetime.fromisoformat(value.replace('Z', '+00:00'))
                    except ValueError:
                        warnings.append(f"Field {field} is not ISO-8601 format")
        
        # Check URI schemes for refs
        for field in ["screenshot_ref", "dom_snapshot_ref", "observation_ref"]:
            if field in event:
                value = event.get(field)
                if value and not (value.startswith("s3://") or value.startswith("file://") or value.startswith("ref:")):
                    warnings.append(f"Field {field} should use ref scheme")
        
        return len(warnings) == 0, warnings
    
    def check_required_fields(self, event: dict) -> tuple[bool, list[str]]:
        """Check required fields are present."""
        missing = []
        
        for field in self.REQUIRED_BASE_FIELDS:
            if field not in event:
                missing.append(f"Missing required field: {field}")
        
        return len(missing) == 0, missing


# Singleton
_validator: EventValidator | None = None


def get_event_validator() -> EventValidator:
    global _validator
    if _validator is None:
        _validator = EventValidator()
    return _validator


def validate_event(event: dict) -> ValidationResult:
    """Convenience function."""
    return get_event_validator().validate_event(event)
```

---

## بخش ۴: Keyboard Shortcuts (تکمیلی)

> **نکته:** Keyboard Shortcuts در فاز 15 (UI Integration) تعریف شدند. اینجا چک‌لیست تکمیل آورده شده.

### چک‌لیست Keyboard Shortcuts

- [ ] `Space` → Pause/Resume
- [ ] `Escape` → Stop task
- [ ] `Ctrl+Enter` → Send chat message
- [ ] `Ctrl+Shift+V` → Voice input toggle
- [ ] `F11` → Fullscreen toggle
- [ ] `Ctrl+H` → Show help/shortcuts

---

## ✅ چک‌لیست تکمیل فاز

### Alert Rules
- [ ] `config/prometheus/alerts.yml`
- [ ] `config/alertmanager/config.yml`

### Grafana Dashboards
- [ ] `config/grafana/dashboards/aria-overview.json`
- [ ] `config/grafana/dashboards/aria-performance.json`
- [ ] `config/grafana/dashboards/aria-learning.json`

### Event Validation
- [ ] `src/aria/core/events/validator.py`

### تست
- [ ] `tests/unit/events/test_validator.py`

---

## 📤 خروجی‌های فاز

1. **Alert Rules** — 9 alert rules در Prometheus
2. **Grafana Dashboards** — 3 داشبورد production
3. **Event Validation** — PII و size checking
4. **Keyboard Shortcuts** — تکمیل شده در UI

---

## 🔗 لینک فاز بعدی

[فاز ۳۳: CI & Governance Enforcement →](phase-33-ci-governance-enforcement.md)

---

## Reality Findings (Phase 0 Sync - 2026-02-21)

- Event validation در لایه runtime کامل‌تر شده و فقط در مانیتورینگ dashboard متوقف نشده است.
- مستندات alert/metric باید envelope governance را هم منعکس کند، چون reject مسیر consume/publish روی reliability اثر مستقیم دارد.

## What changed in Phase 0

- Runtime event validator و contract updates:
  - `src/aria/core/events/validator.py`
  - `src/aria/core/events/envelope_contract.py`
- Kafka producer/consumer enforcement:
  - `src/aria/adapters/kafka/event_bus.py`
  - `src/aria/adapters/kafka/consumer.py`
- Release evidence outputs (برای observability completion gate):
  - `outputs/master_pipeline_evidence/manifest.json`
  - `outputs/master_pipeline_evidence/report_validation.json`
- CI check:
  - `scripts/ci/check_report_evidence.py`
