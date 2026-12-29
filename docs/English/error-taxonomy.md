---
title: "Error Taxonomy — طبقه‌بندی خطاها"
version: v1
date: "2026-02-02"
---

# Error Taxonomy

این سند **همهٔ error codes** سیستم را با معنی، دسته‌بندی، recoverable بودن، و action پیشنهادی تعریف می‌کند.

**مرجع:** [tool-adapter-contract.md](tool-adapter-contract.md) — error handling contract

---

## 1) ساختار Error

هر error باید این فیلدها را داشته باشد:

```json
{
  "code": "UI_NOT_FOUND",
  "message": "Could not locate element: apply_button",
  "category": "ui",
  "recoverable": true,
  "details": {
    "ui_ref_id": "uiref_apply_button",
    "tried_locators": ["css", "xpath"],
    "screenshot_ref": "shot_sha256_abc123"
  }
}
```

---

## 2) Error Categories (دسته‌بندی)

| Category | Description | نمونه |
|----------|-------------|-------|
| **ui** | مشکلات مربوط به UI/DOM | element نیست، stale، intercepted |
| **network** | مشکلات شبکه/اتصال | timeout، connection refused |
| **blocker** | blockerهای محیطی | captcha، login wall، consent |
| **validation** | ورودی/خروجی نامعتبر | invalid params، parse failed |
| **safety** | مسائل امنیتی/سیاستی | blocked by policy، domain denied |
| **resource** | مشکلات منابع | out of memory، model unavailable |
| **internal** | خطاهای داخلی سیستم | unexpected exception |

---

## 3) Error Codes Reference

### 3.1 UI Errors (دستهٔ ui)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `UI_NOT_FOUND` | Could not locate element: {semantic_label} | ✅ | retry → vision → human |
| `UI_NOT_VISIBLE` | Element found but not visible: {selector} | ✅ | scroll → retry |
| `UI_NOT_INTERACTABLE` | Element not interactable: {selector} | ✅ | wait → retry |
| `UI_STALE_ELEMENT` | Element reference is stale (DOM changed) | ✅ | re-resolve → retry |
| `UI_INTERCEPTED` | Click intercepted by another element | ✅ | scroll/close overlay → retry |
| `UI_MULTIPLE_MATCHES` | Multiple elements match selector | ⚠️ | vision for disambiguation |
| `UI_FRAME_NOT_FOUND` | Could not locate iframe: {frame_id} | ✅ | wait → retry |
| `UI_WRONG_STATE` | Element in wrong state (e.g., disabled) | ✅ | wait for state change |

**Details required:**
```json
{
  "ui_ref_id": "string",
  "tried_locators": ["css", "xpath", "vision"],
  "screenshot_ref": "string",
  "dom_snapshot_ref": "string"
}
```

### 3.2 Network Errors (دستهٔ network)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `NAVIGATION_FAILED` | Failed to navigate to: {url} | ✅ | retry (max 3) |
| `NAVIGATION_TIMEOUT` | Navigation timeout after {ms}ms | ✅ | retry with longer timeout |
| `CONNECTION_REFUSED` | Connection refused: {host} | ⚠️ | check site status → abort |
| `SSL_ERROR` | SSL certificate error for: {host} | ❌ | abort (security) |
| `DNS_ERROR` | Could not resolve host: {host} | ⚠️ | check URL → abort |
| `NETWORK_OFFLINE` | No network connection | ❌ | wait for connection |

**Details required:**
```json
{
  "url": "string",
  "status_code": "number|null",
  "timeout_ms": "number"
}
```

### 3.3 Timeout Errors (دستهٔ network)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `TIMEOUT_NAVIGATION` | Page load timeout: {url} | ✅ | retry |
| `TIMEOUT_ELEMENT_WAIT` | Timeout waiting for element: {selector} | ✅ | vision fallback |
| `TIMEOUT_NETWORK_IDLE` | Timeout waiting for network idle | ✅ | proceed with caution |
| `TIMEOUT_ACTION` | Action timeout: {action} | ✅ | retry |
| `TIMEOUT_MODEL` | Model inference timeout | ✅ | retry or switch model |

### 3.4 Blocker Errors (دستهٔ blocker)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `BLOCKER_CAPTCHA` | CAPTCHA detected | ⚠️ | **require_human** |
| `BLOCKER_LOGIN_WALL` | Login required to proceed | ⚠️ | require_human (credentials) |
| `BLOCKER_CONSENT_POPUP` | Cookie/consent popup blocking | ✅ | auto-dismiss → retry |
| `BLOCKER_RATE_LIMIT` | Rate limited by site | ⚠️ | wait → retry later |
| `BLOCKER_GEO_BLOCKED` | Content blocked for region | ❌ | skip job |
| `BLOCKER_PAYWALL` | Paywall detected | ❌ | skip |
| `BLOCKER_MAINTENANCE` | Site under maintenance | ⚠️ | retry later |
| `BLOCKER_BOT_DETECTION` | Bot detection triggered | ⚠️ | require_human |

**Details required:**
```json
{
  "blocker_type": "captcha|login|consent|rate_limit|...",
  "screenshot_ref": "string",
  "suggested_action": "require_human|wait|skip"
}
```

### 3.5 Validation Errors (دستهٔ validation)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `INVALID_PARAMETERS` | Invalid parameters for capability: {capability} | ❌ | fix params in code |
| `INVALID_URL` | Invalid URL format: {url} | ❌ | fix input |
| `INVALID_SCHEMA` | Response doesn't match schema | ⚠️ | retry or log |
| `PARSE_FAILED` | Failed to parse: {content_type} | ⚠️ | retry with different method |
| `MISSING_REQUIRED_FIELD` | Missing required field: {field} | ❌ | fix input |
| `FILE_NOT_FOUND` | File not found: {path} | ❌ | check file path |
| `INVALID_FILE_TYPE` | Unsupported file type: {type} | ❌ | convert file |
| `FORM_VALIDATION_FAILED` | Form validation failed: {fields} | ⚠️ | fix fields → retry |

### 3.6 Safety Errors (دستهٔ safety)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `SAFETY_BLOCKED` | Action blocked by safety policy | ❌ | require_human with override |
| `DOMAIN_NOT_ALLOWED` | Domain not in allowlist: {domain} | ❌ | skip or request approval |
| `DOMAIN_DENIED` | Domain in denylist: {domain} | ❌ | skip (no override) |
| `HIGH_RISK_NO_CONFIRMATION` | High-risk action without confirmation | ❌ | get confirmation first |
| `IDEMPOTENCY_VIOLATION` | Duplicate action detected: {key} | ❌ | skip (already done) |
| `RATE_LIMIT_EXCEEDED` | Internal rate limit exceeded | ⚠️ | wait then retry |
| `PII_DETECTED` | PII detected in unsafe context | ❌ | mask or abort |

**Details required:**
```json
{
  "policy_id": "string",
  "reason": "string",
  "can_override": "boolean"
}
```

### 3.7 Resource Errors (دستهٔ resource)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `MODEL_UNAVAILABLE` | Model not available: {model_id} | ⚠️ | switch model or wait |
| `MODEL_LOAD_FAILED` | Failed to load model: {model_id} | ⚠️ | retry or fallback |
| `OUT_OF_MEMORY` | Out of memory | ⚠️ | unload models → retry |
| `OUT_OF_VRAM` | Out of GPU memory | ⚠️ | use CPU offload |
| `DISK_FULL` | Disk space exhausted | ❌ | cleanup required |
| `ADAPTER_NOT_AVAILABLE` | Tool adapter not available: {adapter} | ❌ | configure adapter |
| `BROWSER_CRASHED` | Browser process crashed | ⚠️ | restart browser → retry |

### 3.8 Internal Errors (دستهٔ internal)

| Code | Message Template | Recoverable | Brain Action |
|------|------------------|-------------|--------------|
| `INTERNAL_ERROR` | Unexpected internal error | ❌ | log and abort |
| `ASSERTION_FAILED` | Internal assertion failed: {condition} | ❌ | log and abort |
| `STATE_CORRUPTION` | Execution state corrupted | ❌ | abort and restart |
| `EVENT_PUBLISH_FAILED` | Failed to publish event | ⚠️ | retry publish |
| `ARTIFACT_SAVE_FAILED` | Failed to save artifact | ⚠️ | retry save |
| `UNKNOWN_CAPABILITY` | Unknown capability: {capability} | ❌ | fix code |

---

## 4) Recoverable vs Non-Recoverable

### 4.1 Recoverable (Brain می‌تواند retry کند)

```
✅ Recoverable:
   ├── retry (با backoff)
   ├── vision fallback
   ├── human fallback
   └── switch strategy
```

**Examples:** UI_NOT_FOUND, TIMEOUT, STALE_ELEMENT

### 4.2 Non-Recoverable (باید abort شود)

```
❌ Non-Recoverable:
   ├── log error
   ├── emit agent.error event
   └── abort or escalate to human
```

**Examples:** INVALID_PARAMETERS, DOMAIN_DENIED, SAFETY_BLOCKED

### 4.3 Conditional (⚠️)

بستگی به context دارد:
- `BLOCKER_CAPTCHA`: recoverable اگر human available باشد
- `MODEL_UNAVAILABLE`: recoverable اگر fallback model داری

---

## 5) Error Handling Flow

```python
async def handle_execution_error(error: ExecutionError, context: ExecutionContext) -> ErrorAction:
    """
    تصمیم‌گیری بر اساس error
    """
    if not error.recoverable:
        return ErrorAction.ABORT
    
    # Check retry count
    if context.retry_count >= context.max_retries:
        if error.category == "ui":
            return ErrorAction.VISION_FALLBACK
        else:
            return ErrorAction.HUMAN_FALLBACK
    
    # Apply backoff
    backoff = calculate_backoff(context.retry_count)
    await asyncio.sleep(backoff)
    
    return ErrorAction.RETRY
```

---

## 6) Error Codes by Component

### 6.1 Hand Errors

| Component | Common Errors |
|-----------|---------------|
| **Browser Adapter** | UI_*, NAVIGATION_*, TIMEOUT_*, BROWSER_CRASHED |
| **Desktop Adapter** | UI_*, WINDOW_NOT_FOUND, PERMISSION_DENIED |
| **Eye (Vision)** | MODEL_*, PARSE_FAILED, TIMEOUT_MODEL |

### 6.2 Brain Errors

| Component | Common Errors |
|-----------|---------------|
| **Planner** | MODEL_*, INVALID_SCHEMA, STATE_CORRUPTION |
| **Policy Engine** | SAFETY_BLOCKED, HIGH_RISK_NO_CONFIRMATION |
| **Skill Executor** | UNKNOWN_CAPABILITY, MISSING_REQUIRED_FIELD |

### 6.3 ML/Matching Errors

| Component | Common Errors |
|-----------|---------------|
| **Profile Parser** | PARSE_FAILED, INVALID_FILE_TYPE |
| **JD Extractor** | PARSE_FAILED, UI_NOT_FOUND |
| **Matcher** | MODEL_*, TIMEOUT_MODEL |

---

## 7) Logging & Observability

### 7.1 Error Log Format

```json
{
  "timestamp": "2026-02-02T10:30:45.123Z",
  "level": "ERROR",
  "error": {
    "code": "UI_NOT_FOUND",
    "message": "Could not locate element: apply_button",
    "category": "ui",
    "recoverable": true
  },
  "context": {
    "trace_id": "trace_xyz",
    "step_id": "step_5",
    "capability": "web.detect_apply_entry",
    "execution_id": "exec_123"
  },
  "details": {
    "ui_ref_id": "uiref_apply_button",
    "tried_locators": ["css", "xpath"]
  },
  "action_taken": "vision_fallback"
}
```

### 7.2 Metrics to Track

| Metric | Description |
|--------|-------------|
| `error_count{code, category}` | تعداد هر error code |
| `error_recovery_rate{code}` | نرخ موفقیت recovery |
| `mttr_seconds{code}` | Mean Time To Recovery |

---

## 8) Error Code Index (الفبایی)

| Code | Category | Recoverable |
|------|----------|-------------|
| ADAPTER_NOT_AVAILABLE | resource | ❌ |
| ASSERTION_FAILED | internal | ❌ |
| BLOCKER_BOT_DETECTION | blocker | ⚠️ |
| BLOCKER_CAPTCHA | blocker | ⚠️ |
| BLOCKER_CONSENT_POPUP | blocker | ✅ |
| BLOCKER_GEO_BLOCKED | blocker | ❌ |
| BLOCKER_LOGIN_WALL | blocker | ⚠️ |
| BLOCKER_MAINTENANCE | blocker | ⚠️ |
| BLOCKER_PAYWALL | blocker | ❌ |
| BLOCKER_RATE_LIMIT | blocker | ⚠️ |
| BROWSER_CRASHED | resource | ⚠️ |
| CONNECTION_REFUSED | network | ⚠️ |
| DISK_FULL | resource | ❌ |
| DNS_ERROR | network | ⚠️ |
| DOMAIN_DENIED | safety | ❌ |
| DOMAIN_NOT_ALLOWED | safety | ❌ |
| EVENT_PUBLISH_FAILED | internal | ⚠️ |
| FILE_NOT_FOUND | validation | ❌ |
| FORM_VALIDATION_FAILED | validation | ⚠️ |
| HIGH_RISK_NO_CONFIRMATION | safety | ❌ |
| IDEMPOTENCY_VIOLATION | safety | ❌ |
| INTERNAL_ERROR | internal | ❌ |
| INVALID_FILE_TYPE | validation | ❌ |
| INVALID_PARAMETERS | validation | ❌ |
| INVALID_SCHEMA | validation | ⚠️ |
| INVALID_URL | validation | ❌ |
| MISSING_REQUIRED_FIELD | validation | ❌ |
| MODEL_LOAD_FAILED | resource | ⚠️ |
| MODEL_UNAVAILABLE | resource | ⚠️ |
| NAVIGATION_FAILED | network | ✅ |
| NAVIGATION_TIMEOUT | network | ✅ |
| NETWORK_OFFLINE | network | ❌ |
| OUT_OF_MEMORY | resource | ⚠️ |
| OUT_OF_VRAM | resource | ⚠️ |
| PARSE_FAILED | validation | ⚠️ |
| PII_DETECTED | safety | ❌ |
| RATE_LIMIT_EXCEEDED | safety | ⚠️ |
| SAFETY_BLOCKED | safety | ❌ |
| SSL_ERROR | network | ❌ |
| STATE_CORRUPTION | internal | ❌ |
| TIMEOUT_ACTION | network | ✅ |
| TIMEOUT_ELEMENT_WAIT | network | ✅ |
| TIMEOUT_MODEL | network | ✅ |
| TIMEOUT_NAVIGATION | network | ✅ |
| TIMEOUT_NETWORK_IDLE | network | ✅ |
| UI_FRAME_NOT_FOUND | ui | ✅ |
| UI_INTERCEPTED | ui | ✅ |
| UI_MULTIPLE_MATCHES | ui | ⚠️ |
| UI_NOT_FOUND | ui | ✅ |
| UI_NOT_INTERACTABLE | ui | ✅ |
| UI_NOT_VISIBLE | ui | ✅ |
| UI_STALE_ELEMENT | ui | ✅ |
| UI_WRONG_STATE | ui | ✅ |
| UNKNOWN_CAPABILITY | internal | ❌ |

---

**خلاصه:**

> هر error باید **code**, **category**, **recoverable** داشته باشد. Brain بر اساس این اطلاعات تصمیم می‌گیرد: **retry**, **fallback**, یا **abort**.
