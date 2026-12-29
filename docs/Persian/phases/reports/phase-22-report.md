# گزارش تکمیل فاز ۲۲: Knowledge Decay & Forgetting

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

پیاده‌سازی **Knowledge Decay & Forgetting** -- سیاست صریح فراموشی کنترل‌شده با:
- ۵ دسته knowledge قابل فراموشی
- ۳ نوع decay curve (linear, exponential, step)
- Quarantine برای knowledge با confidence پایین
- Forgetting با ۷ trigger مختلف
- Re-learning Gate با eligibility checks

---

## کارهای انجام‌شده

### 1) Schema
- KnowledgeCategory (5 دسته: episodic, skill, policy, ui_locator, user_context)
- KnowledgeState (5 حالت: active, decaying, quarantined, forgotten, relearning)
- DecaySignal (8 سیگنال)
- ForgettingTrigger (7 trigger)
- DECAY_RULES -- قوانین decay برای هر category

### 2) Decay Engine
- linear decay (skill, policy)
- exponential decay (episodic, user_context)
- step decay (ui_locator)
- Floor on threshold_forget
- Time-based decay check

### 3) Quarantine Manager
- check_quarantine بر اساس threshold
- quarantine با metadata logging
- is_auto_executable / allow_hitl_execution

### 4) Forgetting Engine
- ۷ trigger: confidence, quarantine_duration, model_deprecated, user_reset, explicit, storage, privacy
- forget با state transition و metadata

### 5) Re-learning Gate
- eligibility check (forgotten + explicit request + stable env + trust + fresh evidence)
- start_relearning با MIN_CONFIDENCE=0.2

### 6) KnowledgeDecayManager
- process_decay_signal (decay + auto-quarantine)
- process_forgetting_trigger
- process_relearning

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_knowledge_decay.py` | 18 | Decay (6), Quarantine (3), Forgetting (3), Relearning (3), Manager (3) |

### E2E
**نتیجه:** 251 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## فایل‌ها

```
src/aria/decay/__init__.py
src/aria/decay/schema.py
src/aria/decay/decay.py
src/aria/decay/quarantine.py
src/aria/decay/forgetting.py
src/aria/decay/relearning.py
config/knowledge_decay.yaml
tests/unit/core/test_knowledge_decay.py
```

> **یادداشت مسیر:** مسیر canonical ماژول این فاز `src/aria/decay/` است و ارجاع‌های legacy به `src/aria/core/knowledge_decay` منسوخ‌اند.

---

## چک‌لیست

- [x] Schema (5 categories, 5 states, 8 signals, 7 triggers)
- [x] Decay Engine (3 curves)
- [x] Quarantine Manager
- [x] Forgetting Engine (7 triggers)
- [x] Re-learning Gate
- [x] KnowledgeDecayManager
- [x] Config
- [x] 18 تست فاز 22 pass
- [x] 251 تست E2E (فاز 12-22) pass
- [x] صفر هشدار

### R&D Audit Fixes (2026-02-07)

| Fix | Details |
|-----|---------|
| **ForgettingPolicy** (NEW) | Schema model with category, triggers, action, reversible, audit_required, grace_period |
| **FORGETTING_POLICIES** | Default policies for all 5 KnowledgeCategory values |
| **POLICY_CONFLICT** signal | Added to DecaySignal enum |
| **6 ForgettingTrigger values** | Added: SUPERSEDED, POLICY_CONFLICT, RETENTION_EXPIRED, USER_REVOKE, ADMIN_PURGE, STALE_THRESHOLD |
| **Audit logging** | `_log_forgetting()` in ForgettingEngine writes to AuditLogger |
| **R&D: Forgetting Completeness** | `compute_forgetting_completeness()` targeting 92%+ (Federated Forgetting paper) |
