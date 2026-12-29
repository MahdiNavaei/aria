---
title: "Contracts & Schemas — قراردادها و اسکیماهای اصلی"
version: v1
date: "2026-02-02"
---

# Contracts & Schemas

این سند **اسکیماهای رسمی** و **قراردادهای تعامل** بین اجزای سیستم را تعریف می‌کند. هر schema به‌صورت JSON Schema (Draft 2020-12) و نمونهٔ YAML/JSON ارائه می‌شود.

**مرجع معماری:** [architecture.md](architecture.md)
**مرجع قابلیت‌ها:** [capability-catalog.md](capability-catalog.md)
**مرجع رویدادها:** [event-model.md](event-model.md)

---

## فهرست

1. [UIRef Schema](#1-uiref-schema)
2. [Skill Schema](#2-skill-schema)
3. [Policy Schema](#3-policy-schema)
4. [ExecutionState Schema](#4-executionstate-schema)
5. [CapabilityCall Schema](#5-capabilitycall-schema)
6. [ExecutionResult Schema](#6-executionresult-schema)
7. [Brain↔Hand Interface Contract](#7-brainhand-interface-contract)

---

## 1) UIRef Schema

**هدف:** UIRef یک «لنگر معنایی» برای عناصر UI است که چندین locator می‌تواند داشته باشد. Hand از UIRef برای resolve کردن عنصر استفاده می‌کند.

### 1.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/uiref.schema.json",
  "title": "UIRef",
  "description": "Semantic anchor for UI elements with multi-locator support",
  "type": "object",
  "required": ["ui_ref_id", "semantic_label", "locators"],
  "properties": {
    "ui_ref_id": {
      "type": "string",
      "pattern": "^uiref_[a-z0-9_]+$",
      "description": "شناسهٔ یکتا، مثال: uiref_apply_button_greenhouse"
    },
    "semantic_label": {
      "type": "string",
      "description": "برچسب معنایی خوانا، مثال: apply_button"
    },
    "domain": {
      "type": "string",
      "description": "دامنه‌ای که این UIRef برایش معتبر است، مثال: boards.greenhouse.io"
    },
    "page_signature": {
      "type": "string",
      "description": "امضای صفحه (اختیاری) برای محدود کردن scope"
    },
    "locators": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "#/$defs/Locator" },
      "description": "لیست locatorها به ترتیب اولویت (اول = بهترین)"
    },
    "metadata": {
      "type": "object",
      "properties": {
        "created_at": { "type": "string", "format": "date-time" },
        "updated_at": { "type": "string", "format": "date-time" },
        "source": { "type": "string", "enum": ["manual", "human_correction", "vision", "learning"] },
        "lifecycle": { "type": "string", "enum": ["learned", "validated", "stable"] },
        "success_count": { "type": "integer", "minimum": 0 },
        "failure_count": { "type": "integer", "minimum": 0 }
      }
    }
  },
  "$defs": {
    "Locator": {
      "type": "object",
      "required": ["type", "value"],
      "properties": {
        "type": {
          "type": "string",
          "enum": ["css", "xpath", "role", "text", "aria_label", "test_id", "vision_bbox", "coordinates"]
        },
        "value": {
          "description": "مقدار locator بسته به type"
        },
        "confidence": {
          "type": "number",
          "minimum": 0,
          "maximum": 1,
          "default": 1.0,
          "description": "اطمینان به این locator (۱ = کامل)"
        },
        "source": {
          "type": "string",
          "enum": ["dom", "human", "vision", "heuristic"],
          "description": "منبع این locator"
        },
        "last_success": {
          "type": "string",
          "format": "date-time"
        },
        "decay_factor": {
          "type": "number",
          "minimum": 0,
          "maximum": 1,
          "default": 1.0,
          "description": "ضریب کاهش اعتبار با گذشت زمان"
        }
      },
      "allOf": [
        {
          "if": { "properties": { "type": { "const": "css" } } },
          "then": { "properties": { "value": { "type": "string" } } }
        },
        {
          "if": { "properties": { "type": { "const": "xpath" } } },
          "then": { "properties": { "value": { "type": "string" } } }
        },
        {
          "if": { "properties": { "type": { "const": "vision_bbox" } } },
          "then": {
            "properties": {
              "value": {
                "type": "object",
                "required": ["x1", "y1", "x2", "y2"],
                "properties": {
                  "x1": { "type": "number" },
                  "y1": { "type": "number" },
                  "x2": { "type": "number" },
                  "y2": { "type": "number" },
                  "viewport_width": { "type": "integer" },
                  "viewport_height": { "type": "integer" }
                }
              }
            }
          }
        },
        {
          "if": { "properties": { "type": { "const": "coordinates" } } },
          "then": {
            "properties": {
              "value": {
                "type": "object",
                "required": ["x", "y"],
                "properties": {
                  "x": { "type": "number" },
                  "y": { "type": "number" }
                }
              }
            }
          }
        }
      ]
    }
  }
}
```

### 1.2 نمونه (YAML)

```yaml
ui_ref_id: uiref_apply_button_greenhouse
semantic_label: apply_button
domain: boards.greenhouse.io
page_signature: job_post_detail
locators:
  - type: css
    value: "button[data-test='apply-button']"
    confidence: 0.95
    source: dom
    last_success: "2026-02-01T14:30:00Z"
  - type: xpath
    value: "//button[contains(text(), 'Apply')]"
    confidence: 0.85
    source: heuristic
  - type: role
    value: "button"
    confidence: 0.70
    source: dom
  - type: vision_bbox
    value:
      x1: 450
      y1: 320
      x2: 550
      y2: 360
      viewport_width: 1920
      viewport_height: 1080
    confidence: 0.80
    source: vision
metadata:
  created_at: "2026-01-15T10:00:00Z"
  updated_at: "2026-02-01T14:30:00Z"
  source: human_correction
  lifecycle: validated
  success_count: 12
  failure_count: 1
```

### 1.3 قواعد Resolve

Hand از این الگوریتم برای resolve استفاده می‌کند:

```python
def resolve_ui_ref(ui_ref: UIRef, page: Page) -> Element | None:
    """
    تلاش برای پیدا کردن element با locatorهای UIRef
    به ترتیب اولویت (confidence × decay_factor)
    """
    # مرتب‌سازی بر اساس امتیاز
    sorted_locators = sorted(
        ui_ref.locators,
        key=lambda l: l.confidence * l.decay_factor,
        reverse=True
    )
    
    for locator in sorted_locators:
        try:
            if locator.type == "css":
                el = page.query_selector(locator.value)
            elif locator.type == "xpath":
                el = page.query_selector(f"xpath={locator.value}")
            elif locator.type == "role":
                el = page.get_by_role(locator.value)
            elif locator.type == "text":
                el = page.get_by_text(locator.value)
            elif locator.type == "vision_bbox":
                # کلیک روی مرکز bbox
                el = VisionElement(locator.value)
            elif locator.type == "coordinates":
                el = CoordinateElement(locator.value)
            
            if el and el.is_visible():
                return el
        except Exception:
            continue
    
    return None  # UI_NOT_FOUND → trigger vision fallback
```

---

## 2) Skill Schema

**هدف:** Skill یک «macro اجرایی» است — sequence از capabilityها که به‌صورت reusable ذخیره می‌شود. Brain از Skill برای expand کردن taskهای پیچیده استفاده می‌کند.

### 2.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/skill.schema.json",
  "title": "Skill",
  "description": "Reusable execution macro - sequence of capabilities",
  "type": "object",
  "required": ["skill_id", "name", "steps"],
  "properties": {
    "skill_id": {
      "type": "string",
      "pattern": "^skill_[a-z0-9_]+$",
      "description": "شناسهٔ یکتا، مثال: skill_apply_greenhouse_simple"
    },
    "name": {
      "type": "string",
      "description": "نام خوانا"
    },
    "description": {
      "type": "string"
    },
    "version": {
      "type": "string",
      "pattern": "^v\\d+$",
      "default": "v1"
    },
    "scope": {
      "type": "object",
      "properties": {
        "domains": {
          "type": "array",
          "items": { "type": "string" },
          "description": "دامنه‌هایی که این skill برایشان معتبر است"
        },
        "page_signatures": {
          "type": "array",
          "items": { "type": "string" }
        },
        "form_types": {
          "type": "array",
          "items": { "type": "string" },
          "description": "مثال: simple_form, multi_step, modal"
        }
      }
    },
    "parameters": {
      "type": "object",
      "description": "پارامترهای ورودی skill (template variables)",
      "additionalProperties": {
        "type": "object",
        "properties": {
          "type": { "type": "string" },
          "required": { "type": "boolean", "default": false },
          "default": {}
        }
      }
    },
    "preconditions": {
      "type": "array",
      "items": { "$ref": "#/$defs/Condition" },
      "description": "شرایطی که قبل از اجرا باید برقرار باشند"
    },
    "postconditions": {
      "type": "array",
      "items": { "$ref": "#/$defs/Condition" },
      "description": "شرایطی که بعد از اجرا باید برقرار باشند"
    },
    "steps": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "#/$defs/SkillStep" }
    },
    "error_handlers": {
      "type": "array",
      "items": { "$ref": "#/$defs/ErrorHandler" }
    },
    "metadata": {
      "type": "object",
      "properties": {
        "created_at": { "type": "string", "format": "date-time" },
        "source": { "type": "string", "enum": ["manual", "induced", "human_demo"] },
        "lifecycle": { "type": "string", "enum": ["learned", "validated", "stable"] },
        "success_rate": { "type": "number", "minimum": 0, "maximum": 1 },
        "avg_duration_ms": { "type": "integer" },
        "execution_count": { "type": "integer" }
      }
    }
  },
  "$defs": {
    "SkillStep": {
      "type": "object",
      "required": ["step_id", "capability"],
      "properties": {
        "step_id": {
          "type": "string",
          "description": "شناسهٔ یکتا در این skill"
        },
        "capability": {
          "type": "string",
          "description": "نام capability از catalog، مثال: web.fill_application_form"
        },
        "parameters": {
          "type": "object",
          "description": "پارامترهای capability — می‌تواند از skill.parameters template بگیرد"
        },
        "ui_refs": {
          "type": "array",
          "items": { "type": "string" },
          "description": "UIRef IDهایی که این step استفاده می‌کند"
        },
        "timeout_ms": {
          "type": "integer",
          "default": 30000
        },
        "retry": {
          "type": "object",
          "properties": {
            "max_attempts": { "type": "integer", "default": 3 },
            "backoff_ms": { "type": "integer", "default": 1000 }
          }
        },
        "on_failure": {
          "type": "string",
          "enum": ["abort", "skip", "retry", "fallback_vision", "fallback_human"],
          "default": "retry"
        },
        "condition": {
          "$ref": "#/$defs/Condition",
          "description": "شرط اجرای این step (اختیاری)"
        }
      }
    },
    "Condition": {
      "type": "object",
      "properties": {
        "type": {
          "type": "string",
          "enum": ["state_check", "element_exists", "page_url_match", "custom"]
        },
        "expression": {
          "type": "string",
          "description": "عبارت شرط (JSONPath یا custom DSL)"
        },
        "negate": {
          "type": "boolean",
          "default": false
        }
      }
    },
    "ErrorHandler": {
      "type": "object",
      "properties": {
        "error_codes": {
          "type": "array",
          "items": { "type": "string" }
        },
        "action": {
          "type": "string",
          "enum": ["retry", "skip", "abort", "escalate_human", "fallback_vision"]
        },
        "max_retries": { "type": "integer" }
      }
    }
  }
}
```

### 2.2 نمونه (YAML)

```yaml
skill_id: skill_apply_greenhouse_simple
name: "Apply to Greenhouse Job (Simple Form)"
description: "اپلای به شغل در Greenhouse با فرم ساده (بدون multi-step)"
version: v1
scope:
  domains:
    - boards.greenhouse.io
  form_types:
    - simple_form
parameters:
  profile_ref:
    type: string
    required: true
  resume_file_ref:
    type: string
    required: true
preconditions:
  - type: page_url_match
    expression: ".*greenhouse\\.io.*/jobs/.*"
  - type: element_exists
    expression: "uiref_apply_button_greenhouse"
postconditions:
  - type: state_check
    expression: "$.execution_state.application_submitted == true"
steps:
  - step_id: detect_apply
    capability: web.detect_apply_entry
    parameters:
      ui_ref_hint: apply_button
    ui_refs:
      - uiref_apply_button_greenhouse
    timeout_ms: 10000
    on_failure: fallback_vision

  - step_id: start_flow
    capability: web.start_application_flow
    parameters:
      apply_entry_ui_ref_id: "{{ steps.detect_apply.output.apply_entry_ui_ref_id }}"
    timeout_ms: 15000

  - step_id: extract_form
    capability: web.extract_application_form
    timeout_ms: 20000

  - step_id: fill_form
    capability: web.fill_application_form
    parameters:
      form_schema_ref: "{{ steps.extract_form.output.form_schema_ref }}"
      profile_ref: "{{ parameters.profile_ref }}"
    timeout_ms: 30000
    on_failure: fallback_human

  - step_id: validate
    capability: web.validate_form_ready
    timeout_ms: 5000

  - step_id: confirm_upload
    capability: human.confirm
    parameters:
      action_summary_ref: "upload_resume_summary"
    condition:
      type: state_check
      expression: "$.steps.validate.output.is_ready == true"

  - step_id: upload_resume
    capability: web.upload_file
    parameters:
      file_ref: "{{ parameters.resume_file_ref }}"
      target_ui_ref_id: uiref_resume_upload_greenhouse
      confirmation_token: "{{ steps.confirm_upload.output.confirmation_token }}"
    timeout_ms: 60000

  - step_id: confirm_submit
    capability: human.confirm
    parameters:
      action_summary_ref: "submit_application_summary"

  - step_id: submit
    capability: web.submit_application
    parameters:
      confirmation_token: "{{ steps.confirm_submit.output.confirmation_token }}"
      idempotency_key: "{{ execution_state.trace_id }}_submit"
    timeout_ms: 30000

error_handlers:
  - error_codes: [UI_NOT_FOUND]
    action: fallback_vision
    max_retries: 2
  - error_codes: [BLOCKER_DETECTED]
    action: escalate_human
  - error_codes: [TIMEOUT]
    action: retry
    max_retries: 3

metadata:
  created_at: "2026-01-20T10:00:00Z"
  source: induced
  lifecycle: validated
  success_rate: 0.87
  avg_duration_ms: 45000
  execution_count: 23
```

### 2.3 Skill Expansion در Brain

```python
def expand_skill(skill: Skill, parameters: dict, state: ExecutionState) -> list[CapabilityCall]:
    """
    Brain: expand کردن skill به لیست capability calls
    """
    calls = []
    for step in skill.steps:
        # بررسی condition
        if step.condition and not evaluate_condition(step.condition, state):
            continue
        
        # template substitution
        resolved_params = resolve_templates(step.parameters, parameters, state)
        
        call = CapabilityCall(
            capability=step.capability,
            parameters=resolved_params,
            ui_refs=step.ui_refs,
            timeout_ms=step.timeout_ms,
            retry_config=step.retry,
            on_failure=step.on_failure
        )
        calls.append(call)
    
    return calls
```

---

## 3) Policy Schema

**هدف:** Policy یک «قانون تصمیم‌سازی» است که Brain را در مسیرهای خاص هدایت می‌کند: guard (بلاک کردن)، override (تغییر رفتار)، یا route (انتخاب مسیر).

### 3.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/policy.schema.json",
  "title": "Policy",
  "description": "Decision rule for Brain - guard, override, or route",
  "type": "object",
  "required": ["policy_id", "name", "conditions", "actions"],
  "properties": {
    "policy_id": {
      "type": "string",
      "pattern": "^policy_[a-z0-9_]+$"
    },
    "name": {
      "type": "string"
    },
    "description": {
      "type": "string"
    },
    "version": {
      "type": "string",
      "pattern": "^v\\d+$",
      "default": "v1"
    },
    "priority": {
      "type": "integer",
      "minimum": 0,
      "maximum": 1000,
      "default": 500,
      "description": "اولویت بالاتر = اول ارزیابی می‌شود"
    },
    "scope": {
      "type": "object",
      "properties": {
        "global": { "type": "boolean", "default": false },
        "domains": { "type": "array", "items": { "type": "string" } },
        "capabilities": { "type": "array", "items": { "type": "string" } }
      }
    },
    "conditions": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "#/$defs/PolicyCondition" },
      "description": "همهٔ شرایط باید برقرار باشند (AND)"
    },
    "actions": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "#/$defs/PolicyAction" }
    },
    "metadata": {
      "type": "object",
      "properties": {
        "created_at": { "type": "string", "format": "date-time" },
        "source": { "type": "string", "enum": ["manual", "induced", "safety_default"] },
        "lifecycle": { "type": "string", "enum": ["learned", "validated", "stable"] },
        "trigger_count": { "type": "integer" },
        "false_positive_count": { "type": "integer" }
      }
    }
  },
  "$defs": {
    "PolicyCondition": {
      "type": "object",
      "required": ["type"],
      "properties": {
        "type": {
          "type": "string",
          "enum": [
            "blocker_detected",
            "error_code_match",
            "capability_match",
            "domain_match",
            "state_check",
            "match_score_below",
            "match_score_above",
            "risk_level_match",
            "retry_count_exceeded",
            "custom"
          ]
        },
        "value": {
          "description": "مقدار شرط بسته به type"
        },
        "negate": {
          "type": "boolean",
          "default": false
        }
      }
    },
    "PolicyAction": {
      "type": "object",
      "required": ["type"],
      "properties": {
        "type": {
          "type": "string",
          "enum": [
            "require_human",
            "require_vision",
            "block",
            "allow",
            "skip",
            "retry_with_config",
            "escalate",
            "log_warning",
            "prefer_skill",
            "increase_timeout",
            "set_flag"
          ]
        },
        "parameters": {
          "type": "object"
        },
        "message": {
          "type": "string",
          "description": "پیام برای log یا نمایش به کاربر"
        }
      }
    }
  }
}
```

### 3.2 نمونه‌های Policy

#### Policy 1: Captcha → Human Required

```yaml
policy_id: policy_captcha_requires_human
name: "Captcha Requires Human"
description: "وقتی captcha تشخیص داده شد، نیاز به انسان است"
version: v1
priority: 900  # اولویت بالا
scope:
  global: true
conditions:
  - type: blocker_detected
    value: captcha
actions:
  - type: require_human
    message: "Captcha detected. Human intervention required."
  - type: log_warning
    parameters:
      event_type: blocker_captcha
metadata:
  source: safety_default
  lifecycle: stable
```

#### Policy 2: High-Risk Submit → Confirmation

```yaml
policy_id: policy_submit_requires_confirmation
name: "Submit Requires Human Confirmation"
description: "قبل از submit نهایی، تایید انسانی لازم است"
version: v1
priority: 950
scope:
  capabilities:
    - web.submit_application
    - web.upload_file
conditions:
  - type: capability_match
    value: ["web.submit_application", "web.upload_file"]
actions:
  - type: require_human
    parameters:
      confirmation_type: explicit
    message: "High-risk action. Please confirm before proceeding."
metadata:
  source: safety_default
  lifecycle: stable
```

#### Policy 3: Low Match Score → Skip

```yaml
policy_id: policy_skip_low_match
name: "Skip Jobs with Low Match Score"
description: "اگر match score زیر ۶۰ باشد، skip کن"
version: v1
priority: 700
scope:
  capabilities:
    - agent.decide_apply_or_skip
conditions:
  - type: match_score_below
    value: 60
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: skip
  - type: log_warning
    parameters:
      reason: "Match score below threshold"
metadata:
  source: manual
  lifecycle: stable
```

#### Policy 4: Review Band → Human Review

```yaml
policy_id: policy_review_band_human
name: "Review Band Requires Human Review"
description: "اگر match score بین ۶۰–۷۵ باشد، نیاز به بررسی انسانی"
version: v1
priority: 650
scope:
  capabilities:
    - agent.decide_apply_or_skip
conditions:
  - type: match_score_above
    value: 60
  - type: match_score_below
    value: 75
actions:
  - type: set_flag
    parameters:
      flag: decision
      value: review
  - type: require_human
    parameters:
      confirmation_type: review
    message: "Match score in review band (60-75). Please review before apply."
metadata:
  source: manual
  lifecycle: stable
```

#### Policy 5: Vision Fallback on Repeated Failure

```yaml
policy_id: policy_vision_after_retries
name: "Enable Vision After Retry Failures"
description: "بعد از ۲ بار retry ناموفق، vision fallback فعال شود"
version: v1
priority: 600
scope:
  global: true
conditions:
  - type: error_code_match
    value: UI_NOT_FOUND
  - type: retry_count_exceeded
    value: 2
actions:
  - type: require_vision
    message: "Multiple locator failures. Activating vision fallback."
metadata:
  source: induced
  lifecycle: validated
```

### 3.3 Policy Evaluation در Brain

```python
def evaluate_policies(
    policies: list[Policy],
    context: ExecutionContext
) -> list[PolicyAction]:
    """
    Brain: ارزیابی policyها به ترتیب اولویت
    """
    # مرتب‌سازی بر اساس priority (نزولی)
    sorted_policies = sorted(policies, key=lambda p: p.priority, reverse=True)
    
    triggered_actions = []
    
    for policy in sorted_policies:
        # بررسی scope
        if not matches_scope(policy.scope, context):
            continue
        
        # بررسی conditions (AND)
        all_conditions_met = all(
            evaluate_condition(cond, context)
            for cond in policy.conditions
        )
        
        if all_conditions_met:
            triggered_actions.extend(policy.actions)
            
            # اگر block یا require_human باشد، ممکن است بخواهیم متوقف شویم
            if any(a.type in ['block', 'require_human'] for a in policy.actions):
                break  # اولین policy بلاک‌کننده کافی است
    
    return triggered_actions
```

---

## 4) ExecutionState Schema

**هدف:** ExecutionState نمای فعلی اجرا را برای Brain نگه می‌دارد: کجا هستیم، چه کردیم، چه می‌خواهیم بکنیم.

### 4.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/execution-state.schema.json",
  "title": "ExecutionState",
  "description": "Current execution context for Brain decision-making",
  "type": "object",
  "required": ["session_id", "trace_id", "status", "goal"],
  "properties": {
    "session_id": {
      "type": "string",
      "description": "شناسهٔ session فعلی"
    },
    "trace_id": {
      "type": "string",
      "description": "شناسهٔ trace (یک goal execution)"
    },
    "status": {
      "type": "string",
      "enum": ["initializing", "planning", "executing", "waiting_human", "paused", "completed", "failed", "aborted"]
    },
    "goal": {
      "type": "object",
      "properties": {
        "type": { "type": "string", "description": "نوع goal، مثال: job_apply" },
        "description": { "type": "string" },
        "parameters": { "type": "object" }
      }
    },
    "current_plan": {
      "type": "object",
      "properties": {
        "plan_id": { "type": "string" },
        "total_steps": { "type": "integer" },
        "current_step_index": { "type": "integer" },
        "steps": {
          "type": "array",
          "items": { "$ref": "#/$defs/PlannedStep" }
        }
      }
    },
    "execution_history": {
      "type": "array",
      "items": { "$ref": "#/$defs/ExecutionRecord" },
      "description": "تاریخچهٔ اجراهای انجام شده در این trace"
    },
    "context": {
      "type": "object",
      "description": "داده‌های context جمع‌آوری شده",
      "properties": {
        "current_url": { "type": "string" },
        "current_domain": { "type": "string" },
        "page_signature": { "type": "string" },
        "job_post_ref": { "type": "string" },
        "candidate_profile_ref": { "type": "string" },
        "match_result": {
          "type": "object",
          "properties": {
            "score": { "type": "number" },
            "label": { "type": "string" },
            "evidence_ref": { "type": "string" }
          }
        },
        "form_schema_ref": { "type": "string" },
        "blockers": {
          "type": "array",
          "items": { "type": "string" }
        },
        "active_skill_id": { "type": "string" },
        "flags": {
          "type": "object",
          "additionalProperties": true
        }
      }
    },
    "resources": {
      "type": "object",
      "properties": {
        "screenshots": {
          "type": "array",
          "items": { "type": "string" },
          "description": "آخرین screenshot refs"
        },
        "dom_snapshots": {
          "type": "array",
          "items": { "type": "string" }
        },
        "loaded_skills": {
          "type": "array",
          "items": { "type": "string" }
        },
        "loaded_policies": {
          "type": "array",
          "items": { "type": "string" }
        },
        "loaded_ui_refs": {
          "type": "array",
          "items": { "type": "string" }
        }
      }
    },
    "metrics": {
      "type": "object",
      "properties": {
        "start_time": { "type": "string", "format": "date-time" },
        "elapsed_ms": { "type": "integer" },
        "steps_completed": { "type": "integer" },
        "steps_failed": { "type": "integer" },
        "retries_total": { "type": "integer" },
        "human_interventions": { "type": "integer" },
        "vision_fallbacks": { "type": "integer" }
      }
    },
    "pending_actions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "action_type": { "type": "string" },
          "required_input": { "type": "string" },
          "timeout_at": { "type": "string", "format": "date-time" }
        }
      },
      "description": "اقداماتی که منتظر input (مثلاً human) هستند"
    }
  },
  "$defs": {
    "PlannedStep": {
      "type": "object",
      "properties": {
        "step_id": { "type": "string" },
        "capability": { "type": "string" },
        "status": { "type": "string", "enum": ["pending", "in_progress", "completed", "failed", "skipped"] },
        "parameters": { "type": "object" }
      }
    },
    "ExecutionRecord": {
      "type": "object",
      "properties": {
        "execution_id": { "type": "string" },
        "step_id": { "type": "string" },
        "capability": { "type": "string" },
        "success": { "type": "boolean" },
        "error": {
          "type": "object",
          "properties": {
            "code": { "type": "string" },
            "message": { "type": "string" },
            "recoverable": { "type": "boolean" }
          }
        },
        "output": { "type": "object" },
        "observation_ref": { "type": "string" },
        "duration_ms": { "type": "integer" },
        "timestamp": { "type": "string", "format": "date-time" }
      }
    }
  }
}
```

### 4.2 نمونه

```yaml
session_id: sess_20260202T093000Z_A1B2C3
trace_id: trace_JOB_APPLY_XYZ123
status: executing
goal:
  type: job_apply
  description: "Apply to Software Engineer position at TechCorp"
  parameters:
    job_url: "https://boards.greenhouse.io/techcorp/jobs/12345"
    profile_ref: "profile_candidate_john_doe"
current_plan:
  plan_id: plan_20260202_001
  total_steps: 9
  current_step_index: 4
  steps:
    - step_id: step_1
      capability: web.open_page
      status: completed
    - step_id: step_2
      capability: web.extract_job_post
      status: completed
    - step_id: step_3
      capability: ml.match_job_to_profile
      status: completed
    - step_id: step_4
      capability: agent.decide_apply_or_skip
      status: completed
    - step_id: step_5
      capability: web.detect_apply_entry
      status: in_progress
    # ... more steps
execution_history:
  - execution_id: exec_001
    step_id: step_1
    capability: web.open_page
    success: true
    output:
      page_signature: greenhouse_job_detail
      final_url: "https://boards.greenhouse.io/techcorp/jobs/12345"
    observation_ref: obs_sha256_abc123
    duration_ms: 2500
    timestamp: "2026-02-02T09:30:05Z"
  # ... more records
context:
  current_url: "https://boards.greenhouse.io/techcorp/jobs/12345"
  current_domain: boards.greenhouse.io
  page_signature: greenhouse_job_detail
  job_post_ref: jd_ref_techcorp_12345
  candidate_profile_ref: profile_candidate_john_doe
  match_result:
    score: 82
    label: strong
    evidence_ref: match_evidence_xyz
  blockers: []
  active_skill_id: skill_apply_greenhouse_simple
  flags:
    decision: apply
    form_extracted: true
resources:
  screenshots:
    - shot_sha256_def456
  dom_snapshots:
    - dom_sha256_ghi789
  loaded_skills:
    - skill_apply_greenhouse_simple
  loaded_policies:
    - policy_captcha_requires_human
    - policy_submit_requires_confirmation
  loaded_ui_refs:
    - uiref_apply_button_greenhouse
    - uiref_resume_upload_greenhouse
metrics:
  start_time: "2026-02-02T09:30:00Z"
  elapsed_ms: 15000
  steps_completed: 4
  steps_failed: 0
  retries_total: 0
  human_interventions: 0
  vision_fallbacks: 0
pending_actions: []
```

---

## 5) CapabilityCall Schema

**هدف:** CapabilityCall نحوهٔ فراخوانی یک capability از Brain به Hand را تعریف می‌کند.

### 5.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/capability-call.schema.json",
  "title": "CapabilityCall",
  "description": "Request from Brain to Hand for executing a capability",
  "type": "object",
  "required": ["call_id", "capability", "parameters"],
  "properties": {
    "call_id": {
      "type": "string",
      "description": "شناسهٔ یکتا برای این فراخوانی"
    },
    "capability": {
      "type": "string",
      "description": "نام capability از catalog، مثال: web.fill_application_form"
    },
    "parameters": {
      "type": "object",
      "description": "پارامترهای capability (طبق catalog)"
    },
    "ui_refs": {
      "type": "array",
      "items": { "type": "string" },
      "description": "UIRef IDهایی که ممکن است لازم شوند"
    },
    "context": {
      "type": "object",
      "properties": {
        "trace_id": { "type": "string" },
        "step_id": { "type": "string" },
        "session_id": { "type": "string" }
      }
    },
    "execution_config": {
      "type": "object",
      "properties": {
        "timeout_ms": { "type": "integer", "default": 30000 },
        "retry": {
          "type": "object",
          "properties": {
            "max_attempts": { "type": "integer", "default": 3 },
            "backoff_ms": { "type": "integer", "default": 1000 }
          }
        },
        "evidence_level": {
          "type": "string",
          "enum": ["none", "on_failure", "always"],
          "default": "on_failure"
        }
      }
    },
    "confirmation_token": {
      "type": "string",
      "description": "توکن تایید انسانی (برای high-risk capabilities)"
    },
    "idempotency_key": {
      "type": "string",
      "description": "کلید یکتا برای جلوگیری از اجرای تکراری"
    }
  }
}
```

### 5.2 نمونه

```yaml
call_id: call_20260202_step5_001
capability: web.fill_application_form
parameters:
  form_schema_ref: form_schema_greenhouse_12345
  profile_ref: profile_candidate_john_doe
  field_overrides:
    cover_letter: "I am excited to apply..."
ui_refs:
  - uiref_name_field_greenhouse
  - uiref_email_field_greenhouse
  - uiref_resume_upload_greenhouse
context:
  trace_id: trace_JOB_APPLY_XYZ123
  step_id: step_5
  session_id: sess_20260202T093000Z_A1B2C3
execution_config:
  timeout_ms: 30000
  retry:
    max_attempts: 2
    backoff_ms: 2000
  evidence_level: on_failure
```

---

## 6) ExecutionResult Schema

**هدف:** ExecutionResult پاسخ Hand به Brain بعد از اجرای یک CapabilityCall است.

### 6.1 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://workfinder.local/schemas/execution-result.schema.json",
  "title": "ExecutionResult",
  "description": "Response from Hand to Brain after executing a capability",
  "type": "object",
  "required": ["execution_id", "call_id", "success"],
  "properties": {
    "execution_id": {
      "type": "string",
      "description": "شناسهٔ یکتا اجرا"
    },
    "call_id": {
      "type": "string",
      "description": "شناسهٔ CapabilityCall اصلی"
    },
    "success": {
      "type": "boolean"
    },
    "output": {
      "type": "object",
      "description": "خروجی capability (طبق catalog)"
    },
    "error": {
      "type": "object",
      "properties": {
        "code": {
          "type": "string",
          "description": "کد خطا از error taxonomy"
        },
        "message": { "type": "string" },
        "recoverable": {
          "type": "boolean",
          "description": "آیا Brain می‌تواند retry/fallback کند"
        },
        "category": {
          "type": "string",
          "enum": ["ui", "network", "timeout", "blocker", "validation", "safety", "internal"]
        },
        "details": { "type": "object" }
      }
    },
    "observation": {
      "type": "object",
      "properties": {
        "observation_ref": { "type": "string" },
        "screenshot_ref": { "type": "string" },
        "dom_snapshot_ref": { "type": "string" },
        "current_url": { "type": "string" },
        "page_signature": { "type": "string" },
        "blockers": {
          "type": "array",
          "items": { "type": "string" }
        },
        "visible_ui_refs": {
          "type": "array",
          "items": { "type": "string" }
        }
      }
    },
    "metrics": {
      "type": "object",
      "properties": {
        "duration_ms": { "type": "integer" },
        "attempts": { "type": "integer" },
        "tool_id": { "type": "string" }
      }
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    }
  }
}
```

### 6.2 نمونه (Success)

```yaml
execution_id: exec_20260202_005
call_id: call_20260202_step5_001
success: true
output:
  filled_fields_count: 8
  skipped_fields:
    - linkedin_url  # optional field
observation:
  observation_ref: obs_sha256_jkl012
  screenshot_ref: shot_sha256_mno345
  current_url: "https://boards.greenhouse.io/techcorp/jobs/12345/apply"
  page_signature: greenhouse_apply_form
  blockers: []
metrics:
  duration_ms: 12500
  attempts: 1
  tool_id: playwright_web_rpa
timestamp: "2026-02-02T09:30:20Z"
```

### 6.3 نمونه (Failure)

```yaml
execution_id: exec_20260202_006
call_id: call_20260202_step6_001
success: false
error:
  code: UI_NOT_FOUND
  message: "Could not locate element: uiref_submit_button_greenhouse"
  recoverable: true
  category: ui
  details:
    tried_locators:
      - css: "button[type='submit']"
      - xpath: "//button[contains(text(), 'Submit')]"
    last_error: "Element not visible within timeout"
observation:
  observation_ref: obs_sha256_pqr678
  screenshot_ref: shot_sha256_stu901
  current_url: "https://boards.greenhouse.io/techcorp/jobs/12345/apply"
  page_signature: greenhouse_apply_form
  blockers:
    - overlay_modal  # ممکن است یک modal روی صفحه باشد
metrics:
  duration_ms: 10000
  attempts: 3
  tool_id: playwright_web_rpa
timestamp: "2026-02-02T09:30:35Z"
```

---

## 7) Brain↔Hand Interface Contract

**هدف:** تعریف قرارداد ارتباط بین Brain و Hand.

### 7.1 پروتکل ارتباطی

| گزینه | مناسب برای | توضیح |
|-------|------------|--------|
| **Async Message Queue (Kafka)** | Production | loosely coupled؛ replay-friendly |
| **HTTP/REST** | MVP | ساده؛ sync |
| **gRPC** | High Performance | strongly typed؛ streaming |

**توصیهٔ MVP:** HTTP/REST با JSON برای سادگی.

### 7.2 REST API Endpoints

#### POST /execute

**Brain → Hand:** اجرای یک capability

**Request:**
```http
POST /execute
Content-Type: application/json

{
  "call_id": "call_20260202_step5_001",
  "capability": "web.fill_application_form",
  "parameters": { ... },
  "ui_refs": ["uiref_name_field_greenhouse"],
  "context": {
    "trace_id": "trace_JOB_APPLY_XYZ123",
    "step_id": "step_5"
  },
  "execution_config": {
    "timeout_ms": 30000,
    "evidence_level": "on_failure"
  }
}
```

**Response (Success):**
```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "execution_id": "exec_20260202_005",
  "call_id": "call_20260202_step5_001",
  "success": true,
  "output": { ... },
  "observation": { ... },
  "metrics": { ... },
  "timestamp": "2026-02-02T09:30:20Z"
}
```

**Response (Failure):**
```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "execution_id": "exec_20260202_006",
  "call_id": "call_20260202_step6_001",
  "success": false,
  "error": {
    "code": "UI_NOT_FOUND",
    "message": "...",
    "recoverable": true
  },
  "observation": { ... }
}
```

#### GET /health

**Health check برای Hand service**

```http
GET /health

Response:
{
  "status": "healthy",
  "adapters": {
    "playwright": "ready",
    "desktop": "not_configured"
  },
  "models_loaded": ["aria-brain"]  // qwen3-7b-instruct
}
```

#### POST /observe

**Hand → Brain:** ارسال observation (در حالت event-driven)

```http
POST /observe
Content-Type: application/json

{
  "execution_id": "exec_20260202_005",
  "observation": { ... }
}
```

### 7.3 Event-Driven Alternative (Kafka)

**Topics:**
- `brain.capability_call.v1` — Brain publishes CapabilityCall
- `hand.execution.v1` — Hand publishes ExecutionResult
- `hand.observation.v1` — Hand publishes Observation

**Message Key:** `trace_id` (برای ordering در یک trace)

### 7.4 Sequence Diagram

```
Brain                          Hand                         Tool (Playwright)
  |                              |                               |
  |-- CapabilityCall ----------->|                               |
  |   (web.fill_form)            |                               |
  |                              |-- resolve UIRefs ------------>|
  |                              |<-- Elements ------------------|
  |                              |                               |
  |                              |-- execute action ------------>|
  |                              |<-- result --------------------|
  |                              |                               |
  |                              |-- capture observation ------->|
  |                              |<-- screenshot/dom ------------|
  |                              |                               |
  |<-- ExecutionResult ----------|                               |
  |   (success + observation)    |                               |
  |                              |                               |
```

### 7.5 Error Handling Contract

| Error Category | Recoverable | Brain Action |
|----------------|-------------|--------------|
| `UI_NOT_FOUND` | ✅ | retry → vision → human |
| `TIMEOUT` | ✅ | retry with longer timeout |
| `STALE_ELEMENT` | ✅ | retry |
| `NAVIGATION_FAILED` | ✅ | retry → abort |
| `BLOCKER_DETECTED` | depends | policy evaluation |
| `SAFETY_BLOCKED` | ❌ | require human |
| `INVALID_PARAMETERS` | ❌ | fix params → retry |
| `INTERNAL_ERROR` | ❌ | log → abort |

### 7.6 Idempotency Contract

برای capabilityهای با side-effect (submit, upload):

1. Brain باید `idempotency_key` بفرستد.
2. Hand باید check کند: اگر همین key قبلاً اجرا شده → return previous result.
3. Key format: `{trace_id}_{step_id}_{capability}`.

```python
# Hand side
def execute_with_idempotency(call: CapabilityCall) -> ExecutionResult:
    key = call.idempotency_key
    if key and redis.exists(f"idempotency:{key}"):
        return redis.get(f"idempotency:{key}")  # cached result
    
    result = execute_capability(call)
    
    if key and result.success:
        redis.setex(f"idempotency:{key}", 3600, result)  # cache for 1 hour
    
    return result
```

---

## وابستگی به سندهای دیگر

- **Capability Catalog:** [capability-catalog.md](capability-catalog.md) — لیست همهٔ capabilityها
- **Event Model:** [event-model.md](event-model.md) — eventهای hand.execution و hand.observation
- **Error Taxonomy:** [error-taxonomy.md](error-taxonomy.md) — لیست کامل error codes
- **Tool Adapter Contract:** [tool-adapter-contract.md](tool-adapter-contract.md) — قرارداد adapters

---

**خلاصه:**

> **UIRef** عنصر UI را با چند locator پیدا می‌کند. **Skill** macro اجرایی است. **Policy** قانون تصمیم‌سازی است. **ExecutionState** وضعیت فعلی را نگه می‌دارد. Brain با **CapabilityCall** دستور می‌دهد و Hand با **ExecutionResult** جواب می‌دهد.
