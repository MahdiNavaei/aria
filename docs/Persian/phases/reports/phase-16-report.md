# گزارش تکمیل فاز ۱۶: ETAC (Explicit Tool Activation Contract)

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی ETAC -- تنها نقطه انتخاب ابزار در ARIA که:
- **Deterministic** است (بدون LLM در تصمیم نهایی)
- **Auditable** است (هر تصمیم به صورت ToolActivationRecord ذخیره می‌شود)
- **Trust-aware** است (محدودیت‌های Trust Envelope فاز 15 را رعایت می‌کند)
- **Explainable** است (دلیل انتخاب/رد هر ابزار مشخص است)

---

## کارهای انجام‌شده

### 1) Intent Schema
- `intent.py` -- `IntentType` با 9 نوع (OBSERVE, INTERACT, NAVIGATE, INPUT, SUBMIT, WAIT, VERIFY, EXTRACT, GENERATE)
- `UIKnowledge` (KNOWN, PARTIAL, UNKNOWN)
- `Intent` model با helper methods: `requires_ui_interaction()`, `requires_ui_observation()`, `requires_generation()`
- `IntentBuilder` با factory methods: `observe()`, `interact()`, `input()`, `submit()`, `generate()`

### 2) Capabilities Registry
- `capabilities.py` -- `Tool` enum (EYE, HAND, CODER, MEMORY, BRAIN)
- `RoutingCapability` model با preconditions, postconditions, cost
- 9 capability از پیش تعریف‌شده (eye.screenshot, eye.analyze, eye.find_element, hand.click, hand.fill, hand.navigate, coder.generate_code, coder.generate_text, memory.retrieve_skill)
- Lookup functions: `get_capability()`, `get_capabilities_for_tool()`, `get_capabilities_by_type()`

### 3) Constraint Evaluators
- `constraints.py` -- `RejectionReason`, `ConstraintResult`
- `evaluate_constraints()` با 4 بررسی: Trust Level, Preconditions, UI Knowledge, Safety
- بررسی Trust: مقایسه سطح فعلی با minimum مورد نیاز capability
- بررسی Preconditions: element_located, generation_prompt_provided
- بررسی UI Knowledge: Hand interactions نیاز به UI knowledge دارند
- بررسی Safety: try/except برای safety gate اختیاری

### 4) Routing Engine
- `router.py` -- `ETACRouter` با `route(intent)` 
- `RoutingDecision` با selected_tool, alternatives, rejections
- Score calculation بر اساس UI knowledge, latency, intent-capability matching
- Intent -> CapabilityType mapping
- `get_router()` singleton

### 5) Activation Records
- `records.py` -- `ToolActivationRecord` برای audit trail
- `to_why_not_response(tool)` برای "Why NOT?" inspector (فاز 17)
- `ActivationRecordStore` با trace-based lookup
- Event emission برای routing decisions

### 6) Config
- `config/routing.yaml` -- tool priorities, score weights, timeout

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_etac.py` | 26 | Intent, IntentBuilder, Capabilities, Constraints, Router, Records |

### E2E تمام فازها
```
.venv\Scripts\python -W error::DeprecationWarning -m pytest [all test files] -v
```
**نتیجه:** 146 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌های ایجاد‌شده

```
src/aria/routing/__init__.py
src/aria/routing/intent.py
src/aria/routing/capabilities.py
src/aria/routing/constraints.py
src/aria/routing/records.py
src/aria/routing/router.py
config/routing.yaml
tests/unit/core/test_etac.py
```

---

## چک‌لیست

- [x] Intent schema با IntentType, UIKnowledge
- [x] IntentBuilder factory methods
- [x] Capability registry (9 capabilities)
- [x] ETACRouter با deterministic routing
- [x] Constraint evaluators (Trust, Precondition, UI, Safety)
- [x] RoutingDecision با selected/alternatives/rejections
- [x] ToolActivationRecord برای audit trail
- [x] ActivationRecordStore
- [x] to_why_not_response() برای فاز 17
- [x] Events emission
- [x] 26 تست فاز 16 pass
- [x] 146 تست E2E (فاز 12-16) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Severity | Details |
|-----|----------|---------|
| **Brain+ETAC integration** | CRITICAL | Executor now builds Intent from Step via `IntentBuilder.from_step()` and routes through ETACRouter. Graceful degradation if ETAC unavailable. |
| **memory.retrieve_uiref** | MEDIUM | Added missing capability to CapabilityRegistry (10th of 10 spec capabilities) |
| **routing.yaml loading** | MEDIUM | ETACRouter now reads config from `config/routing.yaml` |
| **IntentBuilder.from_step()** | MEDIUM | New static method mapping capability prefixes to IntentType for Brain integration |

**R&D Notes:** LangGraph routing best practices (2025) confirm deterministic routing is correct approach. Cycle guardrails via max_steps recommended.
