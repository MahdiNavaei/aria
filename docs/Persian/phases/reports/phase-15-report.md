# گزارش تکمیل فاز ۱۵: Trust Envelope + RBAC

> **تاریخ:** 2026-02-06  
> **وضعیت:** تکمیل شد  
> **بازبینی نهایی:** 2026-02-06

---

## خلاصه فاز

در این فاز دو سیستم کلیدی پیاده‌سازی شدند:

1. **Trust Envelope** -- سیستم خودتنظیم اعتماد با سه سطح (HIGH/MEDIUM/LOW) که اجرا و یادگیری را محدود می‌کند
2. **RBAC** -- کنترل دسترسی مبتنی بر نقش برای AI Agent با context، نقش، سیاست و audit

---

## کارهای انجام‌شده

### 1) Trust Envelope Core
- `envelope.py` -- `TrustLevel` (HIGH/MEDIUM/LOW)، `TrustState`، `TrustEnvelope`
  - `evaluate()` -- محاسبه سطح trust از composite score
  - `record_success()` / `record_failure()` -- ثبت نتایج اجرا
  - `enter_domain()` -- تنظیم familiarity محیط
  - Confidence decay بر اساس زمان
  - Cooldown برای جلوگیری از خروج سریع از LOW
  - Signal collector registration
  - Level change callbacks و event emission

### 2) Signal Collectors
- `signals.py` -- `TrustSignal`، `SignalType`، `collect_signals()`
  - جمع‌آوری سیگنال‌های environment، skill، execution
  - `pattern_matches()` برای URL matching
  - طراحی lightweight بدون وابستگی سنگین

### 3) Constraints
- `constraints.py` -- `ExecutionConstraints`، `LearningConstraints`
  - `ActionCategory`: READ_ONLY, REVERSIBLE, IRREVERSIBLE, FINANCIAL, DESTRUCTIVE
  - HIGH: اجرای کامل، یادگیری فعال
  - MEDIUM: تایید برای irreversible، یادگیری با validation
  - LOW: فقط read-only، no learning، dry_run_mode
  - `is_allowed()`, `should_ask_human()`, `is_capability_blocked()`

### 4) Trust Integration
- `integration.py` -- `TrustGate`، `TrustAwareExecution`
  - `TrustGate.check_execution()` -- بررسی اجازه قبل از اجرا
  - `TrustGate.check_learning()` -- بررسی اجازه یادگیری
  - `TrustAwareExecution` -- async context manager

### 5) RBAC System
- `rbac/context.py` -- `TaskContext` با lifecycle
  - `DataSourceTrust`: AUTHENTICATED_USER, USER_DOCUMENT, EXTERNAL_API, UNTRUSTED
  - `PermissionScope`: TASK, SESSION, CONVERSATION, TIME_BOUNDED
  - Expiry/revoke خودکار
  - `ContextManager` singleton
- `rbac/roles.py` -- نقش‌ها و مجوزها
  - `AgentRole`: OBSERVER, ASSISTANT, EXECUTOR, ADMIN
  - `RolePermissions` با wildcard matching
  - مجوزهای از پیش تعریف‌شده برای هر نقش
- `rbac/policy.py` -- موتور سیاست
  - `PolicyEngine` ترکیب role + trust + source + rules
  - `PolicyDecision`: ALLOW, DENY, REQUIRE_CONFIRMATION, ESCALATE
  - 7 مرحله ارزیابی (context validity, always deny, role, trust, source, confirmation, allow)
  - `_infer_role()` بر اساس task type و trust level
- `rbac/audit.py` -- لاگ بررسی
  - `AuditEntry` برای هر تصمیم
  - `AccessAuditLog` ring buffer با query

### 6) Config Files
- `config/trust.yaml` -- آستانه‌ها، نرخ‌های decay، cooldown
- `config/rbac.yaml` -- نقش پیش‌فرض، تنظیمات context، quotas

---

## تست‌ها

| فایل | تعداد | موضوع |
|------|-------|-------|
| `test_trust_envelope.py` | 14 | TrustState، evaluate، record_success/failure، callbacks |
| `test_trust_constraints.py` | 11 | ExecutionConstraints، LearningConstraints |
| `test_rbac.py` | 18 | TaskContext، RolePermissions، PolicyEngine، AuditLog |

### اجرای E2E تمام فازها
```
.venv\Scripts\python -W error::DeprecationWarning -m pytest [all test files] -v
```
**نتیجه:** 120 passed, 1 skipped -- صفر خطا، صفر هشدار

---

## باگ‌های شناسایی و رفع‌شده

### باگ: evaluate() سیگنال‌های پیش‌فرض مقادیر دستی را بازنویسی می‌کرد
**مشکل:** وقتی `record_success()` مقدار execution_confidence را افزایش می‌داد، `evaluate()` آن را با 0.5 پیش‌فرض بازنویسی می‌کرد.  
**رفع:** `evaluate()` فقط وقتی signal collectors ثبت شده باشند، مقادیر را از آن‌ها می‌خواند. بدون collector، مقادیر دستی حفظ می‌شوند.

---

## فایل‌های ایجاد‌شده

```
src/aria/core/trust/__init__.py
src/aria/core/trust/envelope.py
src/aria/core/trust/signals.py
src/aria/core/trust/constraints.py
src/aria/core/trust/integration.py
src/aria/core/trust/rbac/__init__.py
src/aria/core/trust/rbac/context.py
src/aria/core/trust/rbac/roles.py
src/aria/core/trust/rbac/policy.py
src/aria/core/trust/rbac/audit.py
config/trust.yaml
config/rbac.yaml
tests/unit/core/test_trust_envelope.py
tests/unit/core/test_trust_constraints.py
tests/unit/core/test_rbac.py
```

---

## چک‌لیست

### Trust Envelope
- [x] TrustLevel enum (HIGH, MEDIUM, LOW)
- [x] TrustEnvelope با state management
- [x] TrustState با confidence scores
- [x] evaluate() محاسبه trust level
- [x] record_success() و record_failure()
- [x] Confidence decay بر اساس زمان
- [x] ExecutionConstraints برای هر سطح
- [x] LearningConstraints برای هر سطح
- [x] Signal collectors
- [x] TrustGate برای چک قبل از اجرا
- [x] TrustAwareExecution context manager
- [x] Events برای level changes

### RBAC
- [x] TaskContext با lifetime و scope
- [x] ContextManager
- [x] AgentRole enum (OBSERVER, ASSISTANT, EXECUTOR, ADMIN)
- [x] RolePermissions با wildcard matching
- [x] PolicyEngine با 7 مرحله ارزیابی
- [x] DataSourceTrust
- [x] AccessAuditLog
- [x] Auto-revoke در task completion
- [x] config/trust.yaml و config/rbac.yaml

### تست‌ها
- [x] 43 تست فاز 15 pass
- [x] 120 تست E2E (فاز 12-15) pass
- [x] صفر هشدار (با `-W error::DeprecationWarning`)

### R&D Audit Fixes (2026-02-07)

| Fix | Severity | Details |
|-----|----------|---------|
| **Brain+TrustGate integration** | CRITICAL | Executor now calls `TrustGate.check_execution()` before every step. Blocks or requests HITL based on trust level. |
| **Signal collectors real implementations** | HIGH | All 3 stubs replaced: environment queries SemanticMemory, skill queries ArtifactStore, execution queries session history |
| **RBACGate class** | HIGH | New class combining TrustGate + PolicyEngine + AuditLog for comprehensive access control |
| **adjust_confidence()** | MEDIUM | New method on TrustEnvelope for manual per-dimension confidence adjustment |
| **TrustLevel enum clash** | MEDIUM | calibration.py `TrustLevel` renamed to `CalibrationLevel` to avoid collision |
| **Config loading** | MEDIUM | TrustEnvelope now reads thresholds from `config/trust.yaml` |

**R&D Notes:** Based on HTC (Holistic Trajectory Calibration, Salesforce 2025) and D2 SDK (MIT) decorator patterns.
