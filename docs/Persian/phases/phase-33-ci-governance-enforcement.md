---
title: "Phase 33: CI & Governance Enforcement — یکپارچه‌سازی CI برای Governance"
version: v1.0
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-24", "phase-22", "phase-32"]
enables: ["phase-34"]
is_new: true
---

# فاز ۳۳: CI & Governance Enforcement 🆕

## 🎯 هدف فاز

پیاده‌سازی **CI Integration Plan** — یکپارچه‌سازی CI برای enforcement خودکار governance، safety، و reliability guarantees:
- **Pre-Commit Hooks** — جلوگیری از violations اولیه
- **Static Analysis** — enforcement معماری boundaries
- **Governance Tests** — تست‌های non-functional guarantees
- **Integration Tests** — validation cross-layer correctness
- **E2E Tests** — validation user-visible guarantees
- **Artifact Validation** — جلوگیری از unsafe promotion
- **Release Gate** — final check قبل از release

هدف این است که:
- هیچ regression نتواند sneak in شود
- Trust & safety rules non-negotiable باشند
- "We forgot to test that" غیرممکن شود
- سیستم اصول خود را enforce کند

> 🎯 **اهمیت:** CI جایی است که معماری به قانون تبدیل می‌شود. اگر یک rule در CI enforce نشود، وجود ندارد.

## 🧠 مفهوم کلیدی

### CI Design Principles

```
✅ Fail fast on governance violations
✅ Separate concerns (UI vs Core vs Learning)
✅ No manual steps for critical checks
✅ Deterministic, reproducible pipelines
✅ Clear signal → clear failure reason
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                    CI Pipeline Stages                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Pre-Commit Hooks                                                │
│    ↓                                                              │
│  Static Analysis                                                 │
│    ↓                                                              │
│  Unit Tests                                                       │
│    ↓                                                              │
│  Governance Tests (Critical)                                     │
│    ↓                                                              │
│  Integration Tests                                               │
│    ↓                                                              │
│  E2E Tests (Playwright)                                          │
│    ↓                                                              │
│  Artifact & Model Validation                                     │
│    ↓                                                              │
│  Release Gate                                                    │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۲۴، ۲۲، و ۳۲ تکمیل شده باشند
python -c "from aria.core.ui.contract import UIContractValidator; print('UI Contract OK')"
python -c "from aria.core.knowledge_decay import get_knowledge_decay_manager; print('Decay OK')"
python -c "from aria.core.observability import get_audit_logger; print('Observability OK')"
```

### ایجاد ساختار فولدرها

```bash
mkdir -p .github/workflows
mkdir -p scripts/ci
mkdir -p tests/governance
mkdir -p tests/integration
mkdir -p tests/e2e
touch .pre-commit-config.yaml
touch scripts/ci/governance-checks.sh
touch scripts/ci/static-analysis.sh
```

---

## بخش ۱: Pre-Commit Hooks

### گام ۱: Pre-Commit Configuration

### توضیحات

تنظیم pre-commit hooks برای جلوگیری از violations اولیه.

### پرامپت Codex

```
Create pre-commit configuration in .pre-commit-config.yaml:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-json
      - id: check-toml
      - id: check-added-large-files
  
  - repo: https://github.com/psf/black
    rev: 23.12.1
    hooks:
      - id: black
        language_version: python3.11
  
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.9
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
  
  - repo: local
    hooks:
      - id: forbidden-strings
        name: Check for forbidden strings
        entry: scripts/ci/check-forbidden-strings.sh
        language: system
        pass_filenames: false
      
      - id: ui-contract-check
        name: Check UI contract violations
        entry: scripts/ci/check-ui-contract.sh
        language: system
        pass_filenames: true
      
      - id: trace-id-check
        name: Check trace_id generation
        entry: scripts/ci/check-trace-ids.sh
        language: system
        pass_filenames: true
```

---

## بخش ۲: Static Analysis

### گام ۲: Static Analysis Scripts

### توضیحات

ایجاد scripts برای static analysis که architectural boundaries را enforce می‌کند.

### پرامپت Codex

```
Create static analysis script in scripts/ci/static-analysis.sh:

```bash
#!/bin/bash
# scripts/ci/static-analysis.sh
# Static analysis for architectural boundaries

set -e

echo "🔍 Running static analysis..."

# Check UI imports forbidden modules
echo "Checking UI imports..."
python scripts/ci/check-ui-imports.py

# Check direct calls to Hand/Adapters from UI
echo "Checking UI execution calls..."
python scripts/ci/check-ui-execution.py

# Check safety/policy bypass paths
echo "Checking safety bypasses..."
python scripts/ci/check-safety-bypass.py

# TypeScript static analysis (if UI exists)
if [ -d "src/aria/ui" ]; then
    echo "Running TypeScript checks..."
    npm run lint
    npm run type-check
fi

echo "✅ Static analysis passed"
```

---

## بخش ۳: Governance Tests

### گام ۳: Governance Test Suite

### توضیحات

ایجاد test suite برای governance guarantees.

### پرامپت Codex

```
Create governance tests in tests/governance/test_governance.py:

```python
# tests/governance/test_governance.py
"""
Governance Tests.

Enforce non-functional guarantees.
"""

import pytest
from aria.core.knowledge_decay import KnowledgeUnit, KnowledgeState
from aria.core.ui.contract import UIContractValidator
from aria.core.failure_ownership import OwnershipLayer


class TestForgottenKnowledge:
    """Test that forgotten knowledge cannot execute."""
    
    def test_forgotten_knowledge_cannot_execute(self):
        """GOV-01: Forgotten knowledge cannot execute."""
        skill = KnowledgeUnit(
            knowledge_id="skill-001",
            category="skill",
            state=KnowledgeState.FORGOTTEN
        )
        
        from aria.core.knowledge_decay.quarantine import get_quarantine_manager
        quarantine_manager = get_quarantine_manager()
        
        assert not quarantine_manager.is_auto_executable(skill)
    
    def test_quarantined_skill_cannot_auto_run(self):
        """GOV-02: Quarantined skills cannot auto-run."""
        skill = KnowledgeUnit(
            knowledge_id="skill-002",
            category="skill",
            state=KnowledgeState.QUARANTINED,
            confidence=0.3
        )
        
        from aria.core.knowledge_decay.quarantine import get_quarantine_manager
        quarantine_manager = get_quarantine_manager()
        
        assert not quarantine_manager.is_auto_executable(skill)
        assert quarantine_manager.allow_hitl_execution(skill)


class TestUIContract:
    """Test UI contract enforcement."""
    
    def test_ui_cannot_override_trust(self):
        """GOV-03: UI cannot override trust."""
        validator = UIContractValidator()
        
        result = validator.validate_action(
            action_type="set_trust",
            payload={"trust_level": 0.9},
            context={"source": "ui"}
        )
        
        assert not result.allowed
        assert "forbidden" in result.reason.lower()
    
    def test_ui_cannot_execute_tools(self):
        """GOV-04: UI cannot execute tools directly."""
        validator = UIContractValidator()
        
        result = validator.validate_action(
            action_type="execute_tool",
            payload={"tool": "click", "target": "button"},
            context={"source": "ui"}
        )
        
        assert not result.allowed


class TestRelearning:
    """Test re-learning governance."""
    
    def test_relearning_never_inherits_confidence(self):
        """GOV-05: Re-learning never inherits confidence."""
        from aria.core.knowledge_decay.relearning import get_relearning_gate
        
        gate = get_relearning_gate()
        skill = KnowledgeUnit(
            knowledge_id="skill-003",
            category="skill",
            state=KnowledgeState.FORGOTTEN,
            confidence=0.8  # High confidence before forgetting
        )
        
        skill = gate.start_relearning(skill)
        assert skill.confidence == gate.MIN_CONFIDENCE  # Reset to minimum


class TestPolicyBlocks:
    """Test policy block enforcement."""
    
    def test_policy_blocks_never_bypassed(self):
        """GOV-06: Policy blocks are never bypassed."""
        from aria.core.safety import get_safety_gate
        
        safety_gate = get_safety_gate()
        
        # Attempt to bypass policy block
        result = safety_gate.evaluate_action(
            action="dangerous_action",
            context={"policy_blocked": True}
        )
        
        assert not result.allowed
        assert result.reason == "policy_block"
```

---

## بخش ۴: CI Workflow

### گام ۴: GitHub Actions Workflow

### توضیحات

ایجاد GitHub Actions workflow برای CI pipeline.

### پرامپت Codex

```
Create CI workflow in .github/workflows/ci-governance.yml:

```yaml
# .github/workflows/ci-governance.yml
name: CI & Governance Enforcement

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  pre-commit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install pre-commit
        run: pip install pre-commit
      - name: Run pre-commit
        run: pre-commit run --all-files
  
  static-analysis:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Run static analysis
        run: bash scripts/ci/static-analysis.sh
  
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -e ".[dev]"
      - name: Run unit tests
        run: pytest tests/unit -v --cov=src/aria
  
  governance-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -e ".[dev]"
      - name: Run governance tests
        run: pytest tests/governance -v
      - name: Fail on governance violations
        if: failure()
        run: |
          echo "❌ Governance violation detected!"
          exit 1
  
  integration-tests:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7
        ports:
          - 6379:6379
      redpanda:
        image: docker.redpanda.com/redpandadata/redpanda:latest
        ports:
          - 9092:9092
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -e ".[dev]"
      - name: Run integration tests
        run: pytest tests/integration -v
  
  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
          npm install
      - name: Install Playwright
        run: npx playwright install --with-deps
      - name: Run E2E tests
        run: pytest tests/e2e -v
  
  artifact-validation:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Validate artifacts
        run: python scripts/ci/validate-artifacts.py
  
  release-gate:
    runs-on: ubuntu-latest
    needs: [pre-commit, static-analysis, unit-tests, governance-tests, integration-tests, e2e-tests, artifact-validation]
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - name: Final release check
        run: |
          echo "✅ All checks passed - ready for release"
```

---

## بخش ۵: Configuration

### گام ۵: CI Configuration

### توضیحات

افزودن تنظیمات برای CI.

### پرامپت Codex

```
Create CI configuration in config/ci.yaml:

```yaml
# config/ci.yaml
ci:
  # Enable CI enforcement
  enabled: true
  
  # Pre-commit settings
  pre_commit:
    fast_fail: true
    timeout_seconds: 5
  
  # Static analysis
  static_analysis:
    check_ui_imports: true
    check_execution_calls: true
    check_safety_bypass: true
  
  # Governance tests
  governance:
    fail_on_violation: true
    required_tests:
      - test_forgotten_knowledge_cannot_execute
      - test_quarantined_skill_cannot_auto_run
      - test_ui_cannot_override_trust
      - test_relearning_never_inherits_confidence
      - test_policy_blocks_never_bypassed
  
  # Release gate
  release_gate:
    require_all_checks: true
    require_governance_tests: true
    require_e2e_tests: true
    block_on_violations: true
```

---

## چک‌لیست تکمیل فاز

- [ ] Pre-commit hooks configuration
- [ ] Static analysis scripts
- [ ] Governance test suite
- [ ] Integration tests
- [ ] E2E tests (Playwright)
- [ ] Artifact validation
- [ ] CI workflow (GitHub Actions)
- [ ] Release gate
- [ ] Configuration file
- [ ] Documentation

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 33 | Phase 24 (UI Design Spec) | Phase 34 (Golden Traces) |
| | Phase 22 (Knowledge Decay) | |
| | Phase 32 (Observability Completion) | |

---

## ➡️ فاز بعدی

[Phase 34: Golden Traces & Regression Testing →](phase-34-golden-traces-testing.md)

---

## Reality Findings (Phase 0 Sync - 2026-02-21)

- Governance checks از حالت generic به contract-specific ارتقا داده شدند (schema, topic ownership, capability presence, report evidence).
- release gate جدید مخصوص Phase 0 اضافه شده و job names با branch protection قابل مپ هستند.

## What changed in Phase 0

- CI workflow جدید:
  - `.github/workflows/phase0_release_gates.yml`
  - jobs:
    - `phase0/schema_governance_check`
    - `phase0/topic_ownership_check`
    - `phase0/capability_guard`
    - `phase0/master_report_evidence_gate`
- Ownership enforcement:
  - `.github/CODEOWNERS`
  - `contracts/kafka/topics.yml`
  - `scripts/ci/check_topic_ownership.py`
- Schema governance enforcement:
  - `contracts/kafka/compatibility_policy.yml`
  - `scripts/schema_check.py`
  - `scripts/schema_register_dry_run.py`
- Capability guard enforcement:
  - `contracts/capability_guard/baseline.yml`
  - `contracts/capability_guard/exceptions.yml`
  - `scripts/capability_smoke_check.py`
  - `scripts/ci/check_capability_presence.py`
- Report evidence gate:
  - `scripts/ci/check_report_evidence.py`
  - `scripts/generate_aria_master_pipeline_report.py` (manifest support)

## Reality Findings (Phase 1 Sync - 2026-02-21)

- governance CI حالا علاوه بر schema/topic/capability، taxonomy کلیدهای Redis را هم enforce می‌کند.
- drift بین prefixهای واقعی در کد و taxonomy contract با lint جدید قابل fail-fast شده است.

## What changed in Phase 1

- قرارداد taxonomy:
  - `contracts/redis/key_taxonomy.yml`
- گیت CI جدید:
  - `scripts/ci/check_redis_key_taxonomy.py`
- گزارش عملیاتی drill:
  - `scripts/redis_failover_drill.py` (برای اثبات terminal-once در drill غیرمخرب)

## New Risks / Mitigations

- ریسک: اضافه‌شدن maintenance cost برای taxonomy.
  - Mitigation: lint script فقط روی key family/prefix و فیلدهای ضروری enforce می‌کند و migration-friendly است.
- ریسک: false positive در کشف prefix.
  - Mitigation: extraction الگوی `_prefix(\"family\", ...)` را معیار قرار می‌دهد و خروجی json قابل audit است.

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- release gate جدید Phase 2.5 اضافه شد و شامل static contract check، test slice، و evidence manifest gate است.
- required check names پایدار در Docs/ci-required-checks.md به‌روزرسانی شد.

## What Changed in Phase 2.5
- workflow: .github/workflows/phase2_5_reliability_gates.yml
- scripts: scripts/ci/check_phase2_5_reliability_gates.py, scripts/generate_reliability_evidence_manifest.py

## Risks / Recommendations
- نام jobها نباید بدون همگام‌سازی branch protection تغییر کنند.
- artifact outputs/master_pipeline_evidence/reliability_manifest.json باید در CI منتشر شود.

## Reality Findings — Phase 2.5 A+ Polish (1404-12-02 16:26:58 +03:30)
- workflow فاز 2.5 با تست‌های جدید (	est_otel_messaging, ebalance_duplicate_effect_dedupe) همگام شد.
- مسیر: .github/workflows/phase2_5_reliability_gates.yml.

## Reality Findings - Phase 3 Governance Parity
- گیت‌های قبلی بدون rename شکسته نشدند و همگی PASS ماندند:
  - `schema_check.py`
  - `check_topic_ownership.py`
  - `capability_smoke_check.py`
  - `check_capability_presence.py`
  - `check_phase2_5_reliability_gates.py`
  - `check_report_evidence.py`

## What Changed in Phase 3
- موضوعات retry tiered به contracts اضافه و ownership/compatibility با governance sync شد.
- test alignment برای schema/topic در CI-level اضافه شد (`tests/unit/scripts/test_phase3_schema_topic_alignment.py`).

## New Risks / Mitigations
- ریسک: drift بین runtime topic constants و contracts.
- کاهش ریسک: coverage تستی همزمان روی runtime constants + YAML contracts + schema paths.

## Reality Findings (Phase 4)
- workflow امنیتی مستقل برای supply-chain + policy tests اضافه شد.
- strict signing rule در CI enforce می‌شود و بدون config به‌درستی fail می‌کند.

## What Changed in Phase 4
- workflow: `.github/workflows/phase4_security_wall_gates.yml`.
- اسکریپت‌ها: `scripts/ci/check_phase4_security_gates.py`, `scripts/ci/check_vendor_pinning.py`, `scripts/ci/check_no_raw_pii_secrets.py`, `scripts/generate_sbom.py`, `scripts/generate_provenance.py`.
- قرارداد vendor: `contracts/supply_chain/vendor_sources.yml`.

## Risks / Mitigations
- ریسک: misconfig محیط CI.
- کنترل: `Docs/ci-required-checks.md` + خروجی JSON دقیق از gate scripts.

## Reality Findings (Phase 5)
- workflow اختصاصی Phase 5 برای tooling/security gates اضافه شد:
  - `.github/workflows/phase5_tooling_sandbox_gates.yml`
- Gate orchestrator یک نقطه جمع‌آوری deterministic برای policy/security checks ایجاد می‌کند:
  - `scripts/ci/check_phase5_tooling_gates.py`

## What changed in Phase 5
- اسکریپت‌های CI جدید:
  - `scripts/ci/check_adapter_evidence_contract.py`
  - `scripts/ci/check_secret_scan_dual_layer.py`
  - `scripts/ci/check_dependency_review_gate.py`
  - `scripts/ci/check_openssf_scorecard.py`
- اسکریپت امنیتی:
  - `scripts/security/run_redteam_corpus.py`
- قراردادهای پشتیبان:
  - `contracts/security/redteam_corpus.yml`
  - `contracts/security/semgrep-rules.yml`
  - `contracts/supply_chain/vendor_sources.yml` (scorecard metadata)

## Risks / Mitigations (Phase 5)
- ریسک: strict signing بدون env در CI باعث fail pipeline.
  - کنترل: این fail عمدی است؛ باید `ARIA_SIGNING_KEY_REF` در CI secrets ست شود.
- ریسک: secret-scan false positives.
  - کنترل: refinement الگوها + unit tests برای gate scripts.

## Evidence
- `scripts/ci/check_phase5_tooling_gates.py --repo-root .` => fail مورد انتظار بدون signing env.
- `$env:ARIA_SIGNING_KEY_REF='local-test-key'; scripts/ci/check_phase5_tooling_gates.py --repo-root .` => pass.
- `tests/unit/scripts/test_phase5_security_gate_scripts.py` و `tests/unit/scripts/test_phase5_aux_scripts.py` => PASS.

## Reality Findings (Phase 6)
- gate workflow جدید برای governance یادگیری اضافه شد و قراردادها/تست‌ها را enforce می‌کند.
- production-safe defaults و retention/promotion contracts در CI lint می‌شوند.

## What changed in Phase 6
- workflow:
  - `.github/workflows/phase6_learning_artifacts_gates.yml`
- scripts:
  - `scripts/ci/check_learning_auto_apply_defaults.py`
  - `scripts/ci/check_learning_retention_policy.py`
  - `scripts/ci/check_learning_promotion_contracts.py`
  - `scripts/ci/check_phase6_learning_gates.py`

## Risks / Mitigations
- ریسک: عدم تنظیم signing env در CI strict mode.
  - کنترل: fail-fast intentional + runbook برای تنظیم `ARIA_SIGNING_KEY_REF` و `ARIA_LEARNING_SIGNING_SECRET`.

## Reality Findings (Phase 6.1)
- required checks برای hardening یادگیری به‌صورت پایدار مستندسازی شد و شامل گیت‌های phase6 و phase6.1 است.
- gate phase6.1 اکنون attribution completeness را هم enforce می‌کند.

## What changed in Phase 6.1
- اسناد/گیت:
  - `Docs/ci-required-checks.md`
  - `.github/workflows/phase6_1_learning_prod_hardening_gates.yml`
  - `.github/workflows/phase6_1_soak_canary_nightly.yml`
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`

## Risks / Mitigations (Phase 6.1)
- ریسک: تغییر نام jobها بدون sync branch protection.
  - کنترل: ثبت نام checkهای پایدار در docs و parity scriptها.

## Evidence (Phase 6.1)
- `scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .` => PASS
- `scripts/schema_check.py`, `scripts/ci/check_topic_ownership.py`, `scripts/ci/check_phase2_5_reliability_gates.py` => PASS

## Reality Findings (Phase 7)
- required checks فاز 7 به CI اضافه شده و نام‌های پایدار در docs ثبت شده است.
- routing subset بر اساس changed files در gate script اعمال می‌شود (policy/graph/adapter/learning/golden/fast).

## What changed in Phase 7
- workflow:
  - `.github/workflows/phase7_evaluation_harness_gates.yml`
- scripts:
  - `scripts/ci/check_phase7_eval_gates.py`
  - `scripts/ci/check_phase7_deterministic_replay.py`
- docs:
  - `Docs/ci-required-checks.md`

## Risks / Mitigations (Phase 7)
- ریسک: policy/adapter/graph تغییر کند ولی subset اشتباه اجرا شود.
  - کنترل: `src/aria/eval_harness/change_detector.py` + unit tests مربوط mapping.
- ریسک: تغییرات learning بدون اضافه‌کردن eval cases.
  - کنترل: check جدید `learning_eval_case_presence` و expected fail در نبود update سناریو.

## Evidence (Phase 7)
- PASS: `scripts/ci/check_phase7_eval_gates.py --repo-root . --changed-file src/aria/core/hand/executor.py`
- Expected FAIL: `scripts/ci/check_phase7_eval_gates.py --repo-root . --changed-file contracts/learning_artifacts/promotion_policy.yml`
- PASS: `scripts/ci/check_phase7_deterministic_replay.py --repo-root . --manifest evals/golden/baseline_manifest.json`

## به‌روزرسانی هم‌راستا با Phase 9 (Required Checks Expansion)
### Reality Findings
- workflow جدید Phase9 برای readiness product اضافه شد.
- نام checkهای پایدار فاز 9 در CI doc ثبت شد.

### What changed in Phase 9
- `.github/workflows/phase9_v1_product_readiness_gates.yml`
- `Docs/ci-required-checks.md`
- `scripts/ci/check_phase9_*.py`

### Risks / Mitigations
- Risk: mismatch نام check در branch protection.
- Mitigation: ثبت نام‌های ثابت `phase9/*` + troubleshooting در docs.

### Code/Test References
- `tests/unit/scripts/test_phase9_gate_scripts.py`
- `evidence/phase9/phase9_execution_results.json`
- `evidence/phase9/phase9_parity_results.json`

### Recommendations
- نام checkها را immutable نگه دارید (`phase9/*`) و هر تغییر نام را با migration note در `Docs/ci-required-checks.md` منتشر کنید.
- برای branch protection، parity gates فازهای 0..8 را کنار فاز 9 اجباری نگه دارید تا regression بین‌فازی وارد main نشود.

## به‌روزرسانی هم‌راستا با Phase 10 (Load/Soak Canary Launch Gates)
### Reality Findings
- workflow جدید فاز10 برای launch-readiness اضافه شد.
- checkهای پایدار جدید در CI ثبت شدند: `phase10/load_soak_canary_gate`, `phase10/smoke_load_profile`, `phase10/parity_0_to_9`.
- gate فاز10 علاوه بر وجود artifacts، secret-scan روی evidence را fail-closed می‌کند.

### What changed in Phase 10
- `.github/workflows/phase10_v1_load_soak_canary_launch_gates.yml`
- `scripts/ci/check_phase10_load_soak_canary_gates.py`
- `tests/unit/scripts/test_phase10_gate_scripts.py`
- `Docs/ci-required-checks.md`

### Risks / Mitigations
- Risk: drift نام checkها در branch protection.
- Mitigation: ثبت نام پایدار + تست gate script + گزارش phase10.

### Recommendations
- lane phase10 smoke را required نگه دارید و lane full soak را nightly + approval-gated کنید.

### Code/Test References
- `evidence/phase10/phase10_gate_result.json`
- `evidence/phase10/phase10_parity_results.json`
