# گزارش تکمیل فاز ۲۱: Failure Ownership Model

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Failure Ownership Model** -- مدل صریح تعیین مالکیت خطاها با:
- ۷ لایه مالکیت (User, UI, Policy, Brain, Model, Execution, Infrastructure)
- Ownership Matrix با recovery strategy و user message template
- Resolver بر اساس category/source/context
- Recovery Handler برای هر strategy
- User Messaging با sanitization فنی

---

## کارهای انجام‌شده

### 1) Ownership Schema
- OwnershipLayer (7 لایه)
- RecoveryStrategy (7 استراتژی)
- OwnershipRecord با failure_id, owner, secondary_contributors, recovery info
- OWNERSHIP_MATRIX -- canonical matrix با examples/template/strategy

### 2) Ownership Resolver
- mapping FailureCategory -> OwnershipLayer
- mapping FailureSource -> OwnershipLayer (fallback)
- owner_override از context
- secondary contributors (ui_intent_invalid, model_instruction_unclear, policy_warning_ignored)
- user message generation

### 3) Recovery Handler
- ۷ handler: ask_correction, block_and_fix, no_recovery, replan, downgrade, retry, resume
- Integration با Trust Envelope (downgrade -> record_failure)
- Stubs برای Brain replan (آماده integration بعدی)

### 4) User Messaging
- Template-based messages از OWNERSHIP_MATRIX
- Sanitization: LLM->ARIA, API->system, exception->issue
- Non-technical, non-defensive

### 5) Config
- config/ownership.yaml
- مسیر canonical این فاز: `src/aria/ownership/` و `config/ownership.yaml`  
  (ارجاع‌های legacy به `src/aria/core/failure_ownership` و `config/failure_ownership.yaml` منسوخ هستند)

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_ownership.py` | 18 | Schema, Resolver (6 categories + override + secondary), Recovery (4 strategies), Messaging (4) |

### E2E
**نتیجه:** 233 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

### جدید
```
src/aria/ownership/__init__.py
src/aria/ownership/schema.py
src/aria/ownership/resolver.py
src/aria/ownership/recovery.py
src/aria/ownership/messaging.py
config/ownership.yaml
tests/unit/core/test_ownership.py
```

---

## چک‌لیست

- [x] Schema (OwnershipLayer, RecoveryStrategy, OwnershipRecord)
- [x] OWNERSHIP_MATRIX (7 layers)
- [x] Ownership Resolver
- [x] Recovery Handler (7 strategies)
- [x] User Messaging با sanitization
- [x] Integration با Phase 14 FailureRecord
- [x] Integration با Phase 15 Trust Envelope (downgrade)
- [x] Config
- [x] 18 تست فاز 21 pass
- [x] 233 تست E2E (فاز 12-21) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| **FailureOwnershipManager** (NEW) | Integration class wiring Classifier+Resolver+Recovery+Messenger with `process_failure()` |
| **AuditLogger integration** | Ownership assignments now logged to `data/audit/` via shared AuditLogger |
| **R&D: OpenDerisk pattern** | Ownership matrix validated against Ant Group's SRE multi-agent framework |
