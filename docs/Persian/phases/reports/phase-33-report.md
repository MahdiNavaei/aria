# گزارش فاز ۳۳: CI & Governance Enforcement

> تاریخ: 2026-02-08  
> وضعیت: تکمیل شده (Production-ready)

---

## ✅ کارهای انجام‌شده

### 1) Pre-Commit Hooks (با حفظ ساختار موجود پروژه)
- فایل ` .pre-commit-config.yaml ` تکمیل شد و hookهای governance اضافه شدند:
  - `forbidden-strings`
  - `ui-contract-check`
  - `trace-id-check`
- hookهای قبلی پروژه (ruff/mypy/detect-secrets/commitlint) حفظ شدند و حذف نشدند.

### 2) Static Analysis برای مرزبندی معماری
- فایل‌ها ایجاد شدند:
  - `scripts/ci/static-analysis.sh`
  - `scripts/ci/check-ui-imports.py`
  - `scripts/ci/check-ui-execution.py`
  - `scripts/ci/check-safety-bypass.py`
  - `scripts/ci/check-forbidden-strings.sh`
  - `scripts/ci/check_forbidden_strings.py`
  - `scripts/ci/check-trace-ids.sh`
  - `scripts/ci/check_trace_ids.py`
  - `scripts/ci/check_ui_contract.py`
  - `scripts/ci/validate-artifacts.py`
  - `scripts/ci/governance-checks.sh`
- چک‌ها شامل:
  - جلوگیری از import مستقیم UI به لایه‌های اجرای Hand/Adapters
  - جلوگیری از bypass مسیر safety/governance
  - اعتبارسنجی artifacts قبل از promotion
  - اجرای lint/type-check سمت frontend در static-analysis

### 3) Governance Test Suite
- تست‌های جدید اضافه شدند:
  - `tests/governance/test_governance.py`
- پوشش گارانتی‌های حیاتی:
  - دانش فراموش‌شده/قرنطینه auto-execute نشود
  - UI نتواند trust را override کند
  - UI نتواند tool execution مستقیم انجام دهد
  - relearning از confidence مینیمم شروع شود
  - policy block قابل bypass نباشد

### 4) GitHub Actions CI Workflow
- workflow جدید اضافه شد:
  - `.github/workflows/ci-governance.yml`
- stageها:
  - pre-commit
  - static-analysis
  - unit-tests
  - governance-tests
  - integration-tests
  - e2e-tests
  - artifact-validation
  - release-gate

### 5) CI Configuration
- فایل کانفیگ اضافه شد:
  - `config/ci.yaml`
- شامل تنظیمات fail-fast، تست‌های ضروری governance و شرایط release gate.

---

## 🔌 وضعیت اتصال به UI

- این فاز ماهیت زیرساختی/کیفی دارد (CI, Governance, Gatekeeping) و نیازمند UI feature جدید نیست.
- بررسی شد که UI جدید Next.js تحت تاثیر این تغییرات نشکسته و build/lint آن پاس است.

---

## 🧪 تست‌ها و اعتبارسنجی

### تست‌های مستقیم فاز ۳۳
```bash
.venv\Scripts\python.exe -m pytest tests/governance -v
```
- نتیجه: `6 passed`

### چک‌های static/governance جدید
```bash
.venv\Scripts\python.exe scripts/ci/check-ui-imports.py
.venv\Scripts\python.exe scripts/ci/check-ui-execution.py
.venv\Scripts\python.exe scripts/ci/check-safety-bypass.py
.venv\Scripts\python.exe scripts/ci/validate-artifacts.py
```
- نتیجه: همه پاس (artifact در محیط فعلی موجود نبود و به‌صورت expected skip شد).

### رگرسیون کامل Backend
```bash
.venv\Scripts\python.exe -m pytest tests/unit -v
.venv\Scripts\python.exe -m pytest tests/integration -v
```
- نتیجه:
  - `638 passed` (unit)
  - `114 passed, 1 skipped` (integration)

### E2E
```bash
.venv\Scripts\python.exe -m pytest tests/e2e -v
```
- نتیجه: `11 skipped` (طبق تنظیمات پروژه: نیازمند `ARIA_RUN_E2E=1`)

### Frontend Safety Check
```bash
cd frontend
npm run lint
npm run build
```
- نتیجه: هر دو پاس

---

## 🔬 R&D (Open Source / Best Practice)

- Pre-commit framework:
  - https://pre-commit.com/
- GitHub Actions workflow practices:
  - https://docs.github.com/actions
- CI linting for workflows (`actionlint`) به عنوان گزینه تکمیلی:
  - https://github.com/rhysd/actionlint

### اعمال R&D در کد
- pipeline به stageهای جدا و deterministic تقسیم شد تا failure signal دقیق باشد.
- gateهای governance به‌صورت تست مستقل و fail-fast پیاده شدند.
- artifact validation به‌صورت مستقل قبل از release gate اضافه شد.

---

## 📊 وضعیت نهایی
- [x] Pre-commit governance hooks
- [x] Static analysis scripts
- [x] Governance test suite
- [x] CI workflow کامل
- [x] Release gate
- [x] CI config
- [x] تایید عدم شکست UI جدید
