---
title: "Event Model Specification"
version: v2
date: "2026-02-02"
---

# Event Model Specification

**Version:** v1 (2026-01-31)

## 1) Purpose

این سند استاندارد رویدادهای سیستم را تعریف می‌کند تا:

- replay و regression تست ممکن باشد
- observability و debugging استاندارد باشد
- learning engine بتواند eventها را consume کند
- سرویس‌ها loosely-coupled باقی بمانند

## 2) High-Level Rules

### 2.1 "Refs-only" برای payloadهای سنگین

Kafka فقط پیام‌های سبک حمل می‌کند. داده‌های سنگین (screenshot/DOM/artifacts) در Artifact Store ذخیره می‌شوند و در event فقط ref می‌آید: **screenshot_ref**, **dom_snapshot_ref**, **observation_ref**, **artifact_ref**.

### 2.2 Correlation IDs اجباری

هر event باید امکان join شدن در timeline را داشته باشد.

- **Required IDs:** session_id (یک run)، trace_id (یک goal/story اجرایی)، event_id (یکتا).
- **Contextual IDs:** step_id (مرحله‌ی منطقی در plan)، execution_id (اجرای واقعی یک capability توسط Hand)، parent_event_id (برای chain کردن رخدادها، اختیاری).

## 3) Topic Map (v1)

### 3.1 Core Topics

- agent.command.v1
- agent.plan.v1
- hand.execution.v1
- hand.observation.v1
- agent.error.v1

### 3.2 Optional / Advanced Topics

- eye.perception.v1
- human.action.v1
- learning.artifact.v1

**قاعده:** MVP حداقلی می‌تواند فقط core را داشته باشد؛ اما schemaها از ابتدا تعریف می‌شوند.

## 4) Base Event Envelope (مشترک)

تمام eventها این فیلدها را دارند: **schema_version** (مثلاً "1.0")، **event_id**، **event_type**، **produced_at** (ISO-8601 UTC)، **session_id**، **trace_id**، **step_id** (اگر مرتبط با step است).

**فیلدهای اختیاری (برای reproducibility و debugging):**

- **model_id** (اختیاری): شناسه مدل LLM/VLM استفاده‌شده برای تولید این خروجی (مثلاً در agent.plan یا eye.perception). برای replay و مقایسهٔ نسخه‌های مدل مفید است.

**Constraints:** produced_at باید UTC باشد؛ event_id در سطح topic باید unique باشد؛ event_type باید با topic هم‌خوان باشد (مثلاً hand.execution).

## 5) Ordering & Delivery Semantics

### 5.1 Delivery Guarantee

فرض پایه: **at-least-once delivery**. پس consumerها باید: idempotent باشند؛ با duplicate eventها درست برخورد کنند (با event_id).

### 5.2 Ordering Expectation

درون یک execution_id معمولاً: اول hand.execution، سپس hand.observation. اما سیستم باید تحمل کند که observation با تأخیر برسد.

### 5.3 Partitioning Recommendation

partition key پیشنهادی: **session_id** یا **trace_id** (ترجیحاً trace_id تا یک goal در یک پارتیشن بماند).

## 6) Error Taxonomy

- **6.1 Tool/Execution-level errors (در hand.execution):** شامل recoverable=true/false؛ مثال: element_not_found, timeout, stale_element.
- **6.2 Orchestrator-level errors (در agent.error):** مثال: policy_blocked, risk_gate_denied, max_retries_exceeded, invalid_goal.

## 7) Event Types (Schemas Summary)

### 7.1 agent.command (topic: agent.command.v1)

هدف: آغاز/توقف/وقفه دادن یک run. **Key fields:** command (start/pause/resume/stop)، goal (برای start). **Use cases:** شروع job-apply session؛ pause برای human handoff.

### 7.2 agent.plan (topic: agent.plan.v1)

هدف: خروجی planner: لیست stepها و capabilityها. **Key fields:** plan_id، steps[]: {step_id, capability, parameters}. **Rules:** plan باید deterministic باشد نسبت به state snapshot زمان plan؛ تغییر plan باید event جدید تولید کند (plan_id جدید).

### 7.3 hand.execution (topic: hand.execution.v1)

هدف: نتیجه اجرای واقعی یک capability. **Key fields:** execution_id، capability، tool_id، success، error (اگر fail)، observation_ref (اختیاری ولی توصیه‌شده). **Recoverability:** اگر recoverable=true → Brain مجاز به retry/vision/human است؛ اگر recoverable=false → Brain باید abort یا escalate کند.

### 7.4 hand.observation (topic: hand.observation.v1)

هدف: وضعیت محیط بعد از اجرا. **Key fields:** execution_id (برای join)، url, domain, page_signature، screenshot_ref, dom_snapshot_ref، blockers[]، visible_ui_refs[] (اختیاری). **Notes:** blockers می‌تواند policy را trigger کند (captcha/login_wall).

### 7.5 eye.perception (topic: eye.perception.v1)

هدف: پیشنهادهای vision برای resolve عنصر یا تشخیص UI. **Key fields:** screenshot_ref، proposals[]: {semantic_label, confidence, bbox/ui_ref_patch}. **Rules:** Eye هیچ‌وقت execute نمی‌کند، فقط proposal می‌دهد.

### 7.6 human.action (topic: human.action.v1)

هدف: ثبت اصلاح انسانی یا تأیید. **Key fields:** action_type (click/type/scroll/drag/key_press)، coordinates/text، semantic_label (بسیار مهم برای learning). **Notes:** این event پایه‌ی UIRef update و skill induction است.

### 7.7 learning.artifact (topic: learning.artifact.v1)

هدف: خروجی learning به صورت artifact versioned. **Key fields:** artifact_type (skill/policy/selector/ui_ref_update)، artifact_id، artifact_ref، reason. **Rules:** event فقط ref می‌دهد؛ artifact payload در store است.

### 7.8 agent.error (topic: agent.error.v1)

هدف: خطاهای سطح orchestrator. **Key fields:** severity (info/warning/error/fatal)، code, message، context (اختیاری).

## 8) Replay Contract

### 8.1 Minimal Replay Inputs

برای بازپخش یک run، حداقل این‌ها لازم است: تمام eventهای مرتبط با یک trace_id؛ artifact refs مورد نیاز: observations/snapshots، skill/policy versions (در زمان اجرا).

### 8.2 Replay Output

timeline مرتب‌شده؛ KPIs: success rate، retries، vision triggers، human interventions، time-to-completion.

## 9) Versioning Strategy

### 9.1 Schema version

schema_version در payload؛ topic version در نام topic (*.v1).

### 9.2 Backward/Forward Compatibility

افزودن field جدید: مجاز (consumer باید ignore کند). حذف/rename field: نیازمند bump major (v2).

## 10) Privacy & Retention Notes (High-Level)

snapshotها ممکن است PII داشته باشند؛ retention eventها و snapshotها جداست؛ حذف run باید شامل: پاک کردن snapshot refs، حذف/ماسک کردن observation payloadها، حفظ حداقلی event metadata در صورت نیاز (configurable).

## 11) Producer / Consumer Matrix

| Event Type       | Topic                 | Producer        | Primary Consumers                    | Purpose                              |
|------------------|-----------------------|-----------------|--------------------------------------|--------------------------------------|
| agent.command    | agent.command.v1      | UI/CLI          | Brain                                | شروع/توقف/وقفه دادن run             |
| agent.plan       | agent.plan.v1         | Brain           | Hand, Replay, Observability           | انتشار برنامه و steps                |
| hand.execution   | hand.execution.v1     | Hand            | Brain, Replay, Observability, Learning | نتیجه اجرای capability (success/error) |
| hand.observation | hand.observation.v1   | Hand            | Brain, Replay, Learning, Observability | وضعیت محیط بعد از اجرا + refs        |
| eye.perception   | eye.perception.v1     | Eye             | Brain, Hand (indirect), Learning     | پیشنهادهای vision (bbox/labels)      |
| human.action     | human.action.v1       | HITL UI         | Brain, Learning, Replay              | اصلاح انسانی/تأیید                  |
| learning.artifact| learning.artifact.v1  | Learning Engine | Brain, Replay, Observability         | تولید/به‌روزرسانی skill/policy/ui_ref/selector |
| agent.error      | agent.error.v1        | Brain           | Observability, Replay                | خطاهای سطح orchestrator/سیاست/ریسک  |

**Ownership Rules:** Brain تنها producer برای agent.plan و agent.error؛ Hand تنها producer برای hand.*؛ Eye فقط producer برای eye.perception؛ Human gateway فقط producer برای human.action؛ Learning engine فقط producer برای learning.artifact.

## 12) Canonical Timeline — Job-Apply (۸ Event پشت‌سرهم)

Correlation در این مثال: session_id = sess_20260131T092355Z_TR5C9J، trace_id = trace_3KJ8Q2M1PD.

1. **agent.command — start:** شروع یک goal. Key: goal.
2. **agent.plan — steps:** Brain plan منتشر می‌کند. Key: steps[] شامل step_id و capability.
3. **hand.execution — web.open_page:** Hand یک capability را با ابزار مشخص اجرا می‌کند. Key: execution_id, tool_id, success=true.
4. **hand.observation — after open_page:** وضعیت محیط ثبت می‌شود. Key: url/domain/page_signature, screenshot_ref, dom_snapshot_ref.
5. **hand.execution — web.detect_apply_entry (fails):** locator شکست می‌خورد. Key: success=false, error.code=element_not_found, recoverable=true.
6. **hand.observation — blocker detected:** سیستم می‌فهمد مشکل واقعی captcha است. Key: blockers=[captcha].
7. **human.action — user solves captcha + clicks Apply:** HITL وارد می‌شود و اصلاح انسانی به data تبدیل می‌شود. Key: action_type=click, semantic_label=apply_button, coordinates.
8. **learning.artifact — ui_ref_update (+ optional policy):** خروجی یادگیری از اصلاح انسانی. Key: artifact_type=ui_ref_update, artifact_ref=...؛ Optional: یک learning.artifact دیگر برای policy: captcha_requires_human.

### 12.1 Join Rules (برای replay engine)

- Join اصلی: hand.execution.execution_id ↔ hand.observation.execution_id.
- Trigger rules: hand.observation.blockers → policy evaluation؛ hand.execution.error.recoverable=true → retry/vision/human decision.
- Learning linkage: human.action.semantic_label + screenshot_ref → ui_ref_update.

### 12.2 KPIs قابل استخراج

time_to_completion، retries_count، vision_fallbacks، human_interventions، skill_reuse_rate.

## 13) Event Field Validation Rules و محدودیت‌های محتوا

این قواعد برای پیاده‌سازی و تست consumer/producer الزامی هستند.

### 13.1 فیلدهای اجباری (هر event)

- **همهٔ eventها:** schema_version، event_id، event_type، produced_at (ISO-8601 UTC)، session_id، trace_id.
- **hand.execution:** execution_id، capability، success؛ در صورت failure: error.code، error.recoverable.
- **hand.observation:** execution_id (برای join)؛ حداقل یکی از: url، page_signature، screenshot_ref، dom_snapshot_ref.
- **agent.plan:** plan_id، steps[] با step_id و capability.
- **human.action:** action_type، و حداقل یکی از: semantic_label، coordinates، screenshot_ref.

### 13.2 محدودیت‌های payload

- **حداکثر اندازهٔ payload هر پیام (پیشنهاد MVP):** 256 KB. payloadهای سنگین فقط به‌صورت ref در event بیایند.
- **فرمت refهای مجاز:** URI با schemeهای تعریف‌شده (file://، s3:// یا معادل؛ یا شناسهٔ content-addressed مثل shot_sha256_&lt;hex&gt;)؛ رجوع به [artifact-store.md](artifact-store.md) و ADR-008.

### 13.3 PII و محتوای ممنوع در event

**هرگز داخل payload رویداد قرار نگیرد:**

- متن کامل رزومه (resume body)
- رمزها، توکن‌ها، API keys
- محتوای کامل فیلدهای فرم (نام، ایمیل، تلفن به‌صورت خام)
- هر داده‌ای که در [safety-and-guardrails.md](safety-and-guardrails.md) به‌عنوان PII تعریف شده

**مجاز:** فقط ref (مثلاً candidate_profile_ref، artifact_ref)، شناسه‌های یکتا، و metadata غیرحساس. رجوع به [safety-and-guardrails.md](safety-and-guardrails.md) بخش ۸.

---

## 14) وابستگی به سندهای دیگر

- **Data Infrastructure:** [data-infrastructure.md](data-infrastructure.md) — Kafka topics, retention, consumer groups
- **Architecture:** [architecture.md](architecture.md) — Event Bus component
- **Artifact Store:** [artifact-store.md](artifact-store.md) — ref storage
- **Learning Loop:** [learning-loop.md](learning-loop.md) — event consumption for learning
- **UI Design:** [ui-design.md](ui-design.md) — WebSocket streaming from Kafka

---

**خلاصه:**

> Events روی **Kafka** منتشر می‌شوند. **Correlation IDs** برای replay. **Refs** برای payloadهای سنگین. جزئیات Kafka config در [data-infrastructure.md](data-infrastructure.md).
