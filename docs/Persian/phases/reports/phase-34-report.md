# گزارش فاز ۳۴: Golden Traces & Regression Testing

> تاریخ: 2026-02-08  
> وضعیت: تکمیل شده (Production-ready)

---

## ✅ کارهای انجام‌شده

### 1) Golden Trace Package
- پکیج جدید اضافه شد:
  - `src/aria/testing/golden/__init__.py`
  - `src/aria/testing/golden/trace.py`
  - `src/aria/testing/golden/repository.py`
  - `src/aria/testing/golden/runner.py`
  - `src/aria/testing/golden/report.py`
  - `src/aria/testing/golden/cli.py`
- schemaها:
  - `GoldenTrace`
  - `TraceStep`
  - `ExpectedOutcome`
  - `RegressionReport`
  - `TraceResult`
  - `OutcomeResult`

### 2) Repository + Promotion Pipeline
- `GoldenTraceRepository` برای load/save/filter پیاده‌سازی شد.
- `promote_from_execution` از `TraceStore` پیاده‌سازی شد تا trace موفق به golden trace تبدیل شود.
- پشتیبانی از `ARIA_GOLDEN_TRACES_PATH` برای override مسیر repository اضافه شد.

### 3) Runner + Outcome Verification
- `GoldenTraceRunner` اضافه شد با قابلیت:
  - اجرای همه traceها
  - اجرای domain-specific
  - اجرای trace تکی
  - تشخیص regression با replay divergence
- خروجی‌ها:
  - گزارش markdown
  - فرمت CI JSON برای gate خودکار

### 4) CLI عملیاتی
- CLI کامل پیاده‌سازی شد:
  - `run-all`
  - `check-regressions`
- اجرای واقعی:
  - `python -m aria.testing.golden.cli run-all --ci ...`
  - `python -m aria.testing.golden.cli check-regressions ...`

### 5) نمونه Golden Traces
- فایل‌های نمونه ایجاد شدند:
  - `golden_traces/job_apply/linkedin_easy_apply.yaml`
  - `golden_traces/cursor/open_file.yaml`
  - `golden_traces/desktop/excel_write.yaml`

### 6) CI Integration
- workflow جدید اضافه شد:
  - `.github/workflows/golden-traces.yml`
- خروجی artifact گزارش golden trace به CI اضافه شد.

### 7) تست‌های واحد اختصاصی فاز ۳۴
- تست‌های جدید اضافه شدند:
  - `tests/unit/testing/test_golden_traces.py`
- پوشش:
  - YAML roundtrip
  - repository load/filter/promote
  - runner success/regression paths
  - report formats
  - CLI success/failure behavior

---

## 🔌 وضعیت اتصال به UI

- این فاز runtime feature کاربرمحور در UI ندارد و یک لایه test/regression زیرساختی است.
- بنابراین تغییر UI لازم نبود.
- برای اطمینان، `frontend` lint/build اجرا و پاس شد.

---

## 🧪 تست‌ها و اعتبارسنجی

### تست‌های اختصاصی Golden Traces
```bash
.venv\Scripts\python.exe -m pytest tests/unit/testing/test_golden_traces.py -v
```
- نتیجه: `8 passed`

### اجرای governance + golden با هم
```bash
.venv\Scripts\python.exe -m pytest tests/governance tests/unit/testing/test_golden_traces.py -q
```
- نتیجه: `14 passed`

### اجرای واقعی CLI golden traces
```bash
.venv\Scripts\python.exe -m aria.testing.golden.cli run-all --ci --output reports/golden-traces.md --json-output reports/golden-traces-ci.json
.venv\Scripts\python.exe -m aria.testing.golden.cli check-regressions --input reports/golden-traces-ci.json
```
- نتیجه:
  - `passed=3 failed=0 regressions=0`
  - `No regressions detected.`

### رگرسیون کامل پروژه
```bash
.venv\Scripts\python.exe -m pytest tests/unit -v
.venv\Scripts\python.exe -m pytest tests/integration -v
.venv\Scripts\python.exe -m pytest tests/e2e -v
```
- نتیجه:
  - `638 passed` (unit)
  - `114 passed, 1 skipped` (integration)
  - `11 skipped` (e2e; نیازمند `ARIA_RUN_E2E=1`)

### Frontend
```bash
cd frontend
npm run lint
npm run build
```
- نتیجه: هر دو پاس

---

## 🔬 R&D (Open Source / Best Practice)

- Replay & deterministic testing patterns:
  - https://martinfowler.com/articles/nonDeterminism.html
- Snapshot/Regression tooling ideas:
  - https://github.com/approvals/ApprovalTests.Python
  - https://github.com/ESSS/pytest-regressions
- GitHub artifact/report publishing:
  - https://docs.github.com/actions/using-workflows/storing-workflow-data-as-artifacts

### اعمال R&D در کد
- علاوه بر markdown report، خروجی CI JSON اضافه شد تا gate اتوماتیک regression ساده و deterministic باشد.
- runner به‌صورت domain-filterable و teacher-approved filterable طراحی شد تا migration به test suites بزرگ‌تر ساده باشد.
- compatibility check نسخه‌ها در schema اضافه شد تا trace drift کنترل شود.

---

## 📊 وضعیت نهایی
- [x] GoldenTrace schema کامل
- [x] Repository + promotion from execution
- [x] Runner + replay-aware regression detection
- [x] CI-friendly reporting (Markdown + JSON)
- [x] CLI commands کامل
- [x] Golden traces sample files
- [x] GitHub Actions workflow
- [x] تست کامل و تایید عدم آسیب به UI
