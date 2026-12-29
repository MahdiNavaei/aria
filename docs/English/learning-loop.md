---
title: "Learning Loop Design"
version: v2
date: "2026-02-02"
---

# Learning Loop Design

**Version:** v1 (2026-01-31)

## 1) هدف

هدف Learning در این پروژه این نیست که "مدل" را فاین‌تیون کند؛ هدف این است که از اجرای واقعی سیستم، **دارایی‌های قابل استفاده مجدد** تولید شود تا:

- نرخ موفقیت بالا برود
- نیاز به دخالت انسانی کم شود
- زمان انجام کار کم شود
- سیستم در برابر تغییر UI مقاوم‌تر شود

**خروجی Learning = artifactهای versioned:** ui_ref_update، selector (اختیاری)، skill، policy.

## 2) منابع داده (Learning Signals)

### 2.1 Execution Trace (از Hand)

- **hand.execution** (success/failure, error codes, latency, tool_id)
- **hand.observation** (page_signature, blockers, snapshot refs)

این‌ها baseline داده برای "چی کار کردیم و چی شد" هستند.

### 2.2 Human Corrections (HITL)

**human.action** شامل: semantic_label، coordinates/text، screenshot_ref.

این قوی‌ترین signal برای: ساخت/بهبود UIRef؛ ساخت policyهای blocker؛ استخراج skill demo (اگر چند step انسانی ثبت شود).

### 2.3 Vision Proposals (Eye)

**eye.perception** شامل proposalها: bbox، semantic_label، confidence.

برای: ساخت locatorهای vision در UIRef؛ کاهش reliance روی human.

## 3) واحدهای یادگیری (What we learn)

### 3.1 جدول Trigger و خروجی (خلاصهٔ قابل ارجاع)

| نوع Artifact | Trigger (شرط تولید) | خروجی | Promotion به validated (نمونه) |
|--------------|----------------------|--------|----------------------------------|
| **ui_ref_update** | hand.execution.error.code = element_not_found و بلافاصله بعد human.action یا eye.perception با همان semantic_label/screenshot_ref | locator جدید (vision_bbox یا dom) به UIRef موجود اضافه می‌شود | locator جدید در ۳ اجرای بعدی روی همان domain/page_signature موفق باشد |
| **selector** | آمار شکست/موفقیت locatorها در یک domain از آستانه عبور کند (مثلاً failure rate &gt; ۲۰٪) | learning.artifact(type=selector): ranking، decay، domain scope | بهبود step success rate در همان domain در ۵ run بعدی |
| **skill** | N بار (پیشنهاد MVP: N≥۳) اجرای موفق یک sequence مشابه capabilityها روی یک domain/form_type | learning.artifact(type=skill): steps[]، ui_ref usage، parameters | success rate روی golden traces &gt; ۸۰٪ و کاهش human_intervention_rate |
| **policy** | blocker=captcha → require_human؛ repeated timeout روی step → increase timeout یا switch؛ high-risk → confirmation_required؛ repeated element_not_found در domain X → enable vision fallback earlier | learning.artifact(type=policy): conditions، actions (require_human/require_vision/prefer_skill/abort) | false positive پایین؛ عدم safety regression در تست |

### 3.2 UIRef Learning (UI Anchors)

**هدف:** وقتی DOM locator شکست خورد یا UI تغییر کرد، سیستم بتواند عنصر را دوباره پیدا کند.

- **Trigger:** hand.execution.error.code = element_not_found و سپس human.action یا eye.perception مرتبط (همان execution_id یا step).
- **Output:** learning.artifact(type=ui_ref_update) شامل اضافه شدن locator جدید: vision_bbox (از human یا eye)، dom locator جدید (اگر بعداً استخراج شد).
- **Validation heuristic (نمونه):** اگر locator جدید در 3 اجرای بعدی روی همان domain/page_signature موفق بود → promotion به validated.

### 3.3 Selector Pack Learning (optional)

**هدف:** بهینه‌سازی resolve در Hand (مثلاً locator ordering).

- **Trigger:** آمار شکست/موفقیت locatorها در یک domain بالا/پایین می‌رود (رجوع به جدول §3.1).
- **Output:** learning.artifact(type=selector) با metadata: ranking، decay rules، domain scope.

### 3.4 Skill Induction (Macro from success traces)

**هدف:** وقتی یک flow چندبار با موفقیت تکرار شد، به یک Skill تبدیل شود تا Brain از plan جزئی بی‌نیاز شود.

- **Trigger:** N بار (پیشنهاد MVP: N≥۳) اجرای موفق یک sequence مشابه روی یک domain/form_type (جدول §3.1).
- **Skill extraction inputs:** sequence از stepها (capabilities)، ui_ref usage، minimal parameters (قابل template شدن).
- **Output:** learning.artifact(type=skill)، scope: domain-specific (مثل greenhouse/lever) یا pattern-specific (simple_form).
- **Validation heuristic:** success rate روی golden traces > 80% و human interventions کاهش یابد.

### 3.5 Policy Induction (Rules from failure patterns)

**هدف:** تبدیل failureها/ریسک‌ها به guardrails پایدار.

- **Trigger patterns:** blocker=captcha → require_human؛ repeated timeout on a step → increase timeout or switch strategy؛ high-risk actions → confirmation_required؛ repeated element_not_found on domain X → enable vision fallback earlier (جدول §3.1).
- **Output:** learning.artifact(type=policy) با: conditions (based on blocker/error/domain/capability)، actions (require_human/require_vision/prefer_skill/abort).
- **Validation heuristic:** false positive پایین (موردی که بی‌دلیل سیستم را متوقف کند)؛ safety regression ندهد.

## 4) ارتباط Learning با Orchestration (Closed Loop)

### 4.1 Runtime Loop (Brain)

در runtime: Brain قبل از اجرای step: policy evaluate، skill match. Brain در failure: retries، eye fallback، human handoff.

### 4.2 Learning Loop (Async via Kafka)

Learning Engine یک **Kafka Consumer** است که events را از topics زیر consume می‌کند:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Learning Engine (Kafka Consumer)                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Consumes:                                                          │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ hand.execution.v1    ─► failure patterns, success sequences │   │
│  │ hand.observation.v1  ─► blockers, page signatures            │   │
│  │ human.action.v1      ─► semantic labels, coordinates ⭐      │   │
│  │ eye.perception.v1    ─► vision proposals                     │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  Produces:                                                          │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ learning.artifact.v1 ─► ui_ref_update, skill, policy        │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  Consumer Group: learning                                           │
│  Retention: human.action → 90 days (for learning)                  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Pattern:**
1. Learning Engine subscribes to topics with `group_id="learning"`
2. On each event, correlates with recent events (same `session_id`/`execution_id`)
3. Detects patterns (e.g., failure → human_action)
4. Produces `learning.artifact.v1` with generated artifact
5. Brain loads new artifacts in next execution

**جزئیات Kafka config:** [data-infrastructure.md](data-infrastructure.md)

## 5) Matching & Retrieval

### 5.1 UIRef Retrieval

کلیدهای match: domain، page_signature (اگر موجود)، semantic_label.

### 5.2 Skill Matching

کلیدهای match: domain، page_signature/form_type، required fields (resume upload? cover letter?).

### 5.3 Policy Evaluation

کلیدهای match: global policies قبل از domain policies؛ priority برای conflict resolution.

## 6) Promotion & Governance (Quality Control)

### 6.1 Promotion stages

learned → validated → stable

### 6.2 Approval model

برای GitHub و demo: promotion به stable بهتر است دستی (PR review) باشد؛ learned/validated می‌تواند اتومات باشد اما باید audit log داشته باشد.

## 7) Metrics (برای اینکه "Senior-grade" دیده شود)

### 7.1 Core KPIs

task_success_rate، avg_time_to_completion، human_intervention_rate، vision_trigger_rate، retries_per_task.

### 7.2 Learning KPIs

ui_ref_fix_rate (چند failure با ui_ref_update حل شد)، skill_reuse_rate، policy_trigger_precision (تقریبی: false positive proxy).

## 8) Failure Modes & Safeguards

این بخش **محافظت‌ها** و **جلوگیری از یادگیری اشتباه** را تعریف می‌کند.

### 8.1 Anti-Poison: جلوگیری از آلودگی Learning

| Threat | Description | Safeguard |
|--------|-------------|-----------|
| **Single Bad Click** | یک human click اشتباهی باعث ساخت UIRef غلط شود | **Require N confirmations** — یک signal کافی نیست؛ حداقل ۲-۳ تأیید لازم |
| **Adversarial Site** | سایت عمداً UI را تغییر دهد برای خراب کردن learning | **Domain reputation** — سایت‌های جدید در quarantine؛ learning فقط از trusted domains |
| **Feedback Loop Poisoning** | artifact اشتباه → failure → artifact اشتباه‌تر | **Regression detection** — اگر success rate بعد از artifact جدید کاهش یافت → rollback |
| **Model Hallucination** | Eye یک element را اشتباه detect کند | **Confidence threshold** — فقط proposals با confidence > 0.8 قابل قبول |
| **Spam Learning** | خیلی زیاد artifact تولید شود بدون کیفیت | **Rate limiting** — حداکثر N artifact در روز؛ dedupe |

### 8.2 Validation Safeguards

#### 8.2.1 قبل از ذخیره (Pre-Storage)

```python
def validate_ui_ref_update(update: UIRefUpdate) -> bool:
    """بررسی قبل از ذخیرهٔ UIRef update"""
    
    # 1. Confidence check
    if update.confidence < MIN_LEARNING_CONFIDENCE:
        return False
    
    # 2. Source diversity
    if update.source == "single_human_click":
        if not has_confirmation(update, min_confirmations=2):
            return False
    
    # 3. Domain trust
    if not is_trusted_domain(update.domain):
        return False
    
    # 4. Schema validation
    if not validate_schema(update, UIRefSchema):
        return False
    
    return True
```

#### 8.2.2 بعد از ذخیره (Post-Storage Promotion)

| Stage | Criteria | Auto/Manual |
|-------|----------|-------------|
| **learned** | Valid input + schema OK | Auto |
| **validated** | N successful uses (default: 3) | Auto |
| **stable** | Human review + regression test pass | **Manual (PR)** |

#### 8.2.3 Continuous Validation

```python
async def monitor_artifact_health(artifact_id: str):
    """مانیتور کردن سلامت artifact بعد از deploy"""
    
    metrics = await get_artifact_metrics(artifact_id, window="7d")
    
    # Success rate check
    if metrics.success_rate < ARTIFACT_MIN_SUCCESS_RATE:
        await alert(f"Artifact {artifact_id} success rate dropped to {metrics.success_rate}")
        await demote_artifact(artifact_id)
    
    # Regression check
    if metrics.success_rate < metrics.previous_success_rate - REGRESSION_THRESHOLD:
        await trigger_rollback(artifact_id)
```

### 8.3 Skill Induction Safeguards

| Risk | Safeguard |
|------|-----------|
| **Skill شامل step ناقص** | فقط از **complete successful traces** بساز |
| **Skill با side-effect خطرناک** | **high-risk capabilities (submit, upload) همیشه زیر policy gate** |
| **Over-generalization** | **Scope محدود به domain/form_type**؛ generalization فقط با human approval |
| **Stale Skill** | **Expiry date**؛ اگر ۳۰ روز استفاده نشد → mark as stale |

```python
def validate_skill_induction(traces: list[ExecutionTrace]) -> bool:
    """بررسی قبل از ساخت skill"""
    
    # 1. Minimum successful traces
    if len(traces) < MIN_TRACES_FOR_SKILL:
        return False
    
    # 2. All traces must be complete
    if not all(t.status == "completed" for t in traces):
        return False
    
    # 3. Same domain/form_type
    domains = set(t.domain for t in traces)
    if len(domains) > 1:
        return False
    
    # 4. High-risk steps must have confirmation
    for trace in traces:
        for step in trace.steps:
            if is_high_risk(step.capability) and not step.had_confirmation:
                return False
    
    return True
```

### 8.4 Policy Induction Safeguards

| Risk | Safeguard |
|------|-----------|
| **False positive policy** | سیستم را بی‌دلیل متوقف کند | **Test on historical data** قبل از deploy |
| **Conflicting policies** | دو policy متناقض | **Priority system** + **conflict detection** |
| **Over-blocking** | policy خیلی سختگیر شود | **Override mechanism** برای human |
| **Under-blocking** | policy خیلی نرم باشد | **Safety regression tests** |

```python
def validate_policy_induction(policy: Policy, historical_data: list) -> PolicyValidation:
    """بررسی policy قبل از deploy"""
    
    result = PolicyValidation()
    
    # 1. Backtest on historical data
    for execution in historical_data:
        would_trigger = evaluate_policy(policy, execution.context)
        actual_outcome = execution.outcome
        
        if would_trigger and actual_outcome == "success":
            result.false_positives += 1
        elif not would_trigger and actual_outcome == "failure":
            result.false_negatives += 1
    
    # 2. Calculate precision/recall
    result.precision = result.true_positives / (result.true_positives + result.false_positives)
    result.recall = result.true_positives / (result.true_positives + result.false_negatives)
    
    # 3. Threshold check
    result.approved = (
        result.precision >= POLICY_MIN_PRECISION and
        result.false_positive_rate <= POLICY_MAX_FALSE_POSITIVE_RATE
    )
    
    return result
```

### 8.5 Confidence Decay (جلوگیری از Drift)

```python
def decay_locator_confidence(locator: Locator, days_since_success: int) -> float:
    """کاهش confidence با گذشت زمان"""
    
    DECAY_RATE = 0.05  # 5% per week
    weeks = days_since_success / 7
    
    decayed = locator.confidence * (1 - DECAY_RATE) ** weeks
    return max(MIN_CONFIDENCE, decayed)
```

**Logic:**
- Locator که استفاده نشود → confidence کم می‌شود
- Locator با failure → confidence سریع‌تر کم می‌شود
- Locator با success → confidence reset به آخرین مقدار

### 8.6 Rollback Mechanism

```yaml
# وقتی rollback لازم است
rollback_triggers:
  - success_rate_drop: 20%      # افت بیش از ۲۰٪
  - error_spike: 3x baseline    # ۳ برابر شدن error
  - human_intervention_increase: 50%  # افزایش نیاز به human

# چطور rollback کنیم
rollback_procedure:
  1. Identify problematic artifact (by correlation)
  2. Demote artifact to "learned" (remove from active use)
  3. Restore previous version (if exists)
  4. Alert maintainers
  5. Create investigation ticket
```

### 8.7 Audit Log

هر تغییر در artifact باید log شود:

```json
{
  "timestamp": "2026-02-02T10:30:00Z",
  "event": "artifact_created",
  "artifact_id": "uiref_apply_button_greenhouse",
  "artifact_type": "ui_ref",
  "version": "v4",
  "trigger": {
    "type": "human_correction",
    "execution_id": "exec_123",
    "human_action_ref": "ha_456"
  },
  "validation": {
    "confidence": 0.85,
    "confirmations": 2,
    "domain_trusted": true
  },
  "actor": "learning_engine",
  "promoted_to": "learned"
}
```

### 8.8 Human Override

حتی با همهٔ safeguards، human باید بتواند override کند:

```python
# Force use of specific artifact version
workfinder config set artifact.uiref_apply_button.version v3

# Disable learning for domain
workfinder config set learning.disabled_domains boards.example.com

# Force rollback
workfinder artifact rollback uiref_apply_button --to v2

# Approve promotion manually
workfinder artifact promote uiref_apply_button --to stable
```

---

## 9) Learning Pipeline Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                      Event Stream (Kafka)                         │
│   hand.execution | hand.observation | human.action | eye.perception│
└────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                     Learning Engine (Consumer)                     │
│                                                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │ UIRef        │  │ Skill        │  │ Policy       │             │
│  │ Inducer      │  │ Inducer      │  │ Inducer      │             │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘             │
│         │                 │                 │                      │
│         └────────────────┼─────────────────┘                      │
│                          │                                         │
│                          ▼                                         │
│              ┌───────────────────────┐                            │
│              │   Validation Layer    │                            │
│              │  (Anti-poison checks) │                            │
│              └───────────┬───────────┘                            │
│                          │                                         │
│                          ▼                                         │
│              ┌───────────────────────┐                            │
│              │   Artifact Store      │                            │
│              │   (learned stage)     │                            │
│              └───────────────────────┘                            │
└────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                    Promotion Pipeline (Async)                      │
│                                                                    │
│  learned ──► [N successes] ──► validated ──► [Human PR] ──► stable │
│                                                                    │
│  Regression Detection: If success_rate drops ──► Rollback          │
└────────────────────────────────────────────────────────────────────┘
```

---

## 10) Configuration

```yaml
# config/learning.yaml
learning:
  enabled: true
  
  # UIRef learning
  uiref:
    min_confidence: 0.8
    min_confirmations: 2
    decay_rate_per_week: 0.05
    promotion_threshold_successes: 3
  
  # Skill induction
  skill:
    enabled: false  # MVP: manual only
    min_traces: 3
    min_success_rate: 0.9
    auto_promote_to_validated: true
    auto_promote_to_stable: false  # Require PR
  
  # Policy induction
  policy:
    enabled: false  # MVP: manual only
    min_precision: 0.9
    max_false_positive_rate: 0.05
    backtest_window_days: 30
  
  # Safety
  safeguards:
    rate_limit_artifacts_per_day: 50
    require_domain_trust: true
    rollback_on_regression: true
    regression_threshold_pct: 20
  
  # Domains
  trusted_domains:
    - boards.greenhouse.io
    - jobs.lever.co
  quarantine_domains: []
```

---

## 11) وابستگی به سندهای دیگر

- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka topics و consumer groups
- **Event Model:** [event-model.md](event-model.md) — event schemas (human.action، learning.artifact)
- **Contracts & Schemas:** [contracts-and-schemas.md](contracts-and-schemas.md) — UIRef, Skill, Policy schemas
- **Artifact Store:** [artifact-store.md](artifact-store.md) — versioning و lifecycle
- **Outcome Tracking:** [outcome-tracking.md](outcome-tracking.md) — feedback برای calibration
- **Replay & Regression:** [replay-and-regression.md](replay-and-regression.md) — regression detection

---

**خلاصه:**

> Learning Engine یک **Kafka Consumer** است. از **execution traces** و **human corrections** (human.action.v1) artifact می‌سازد. **Safeguards:** minimum confirmations، confidence thresholds، regression detection، rollback. **Promotion:** learned → validated (auto) → stable (manual PR).
