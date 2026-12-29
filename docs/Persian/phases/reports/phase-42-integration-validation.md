# اعتبارسنجی فاز ۴۲ (Integration-Only)

تاریخ: 2026-02-14

## سیاست اجرا
- این فاز فقط integration بود.
- هیچ سناریوی E2E اجرا نشد (طبق دستور کاربر).

## اعتبارسنجی ساختاری
- matrix کامل:
  - `config/repo_integration_matrix.yaml`
- پوشش اجباری matrix:
  - `tests/unit/phase42/test_repo_coverage_matrix.py`

نتیجه:
- همه repoهای clone شده در `vendor/` و `.research/` دارای mapping معتبر هستند.
- هیچ repo بدون `mode/target_paths/tests` باقی نماند.

## تست‌های اجراشده

دستور اجرا:
```powershell
.\.venv\Scripts\python -m pytest `
  tests/unit/phase42/test_repo_coverage_matrix.py `
  tests/unit/core/test_hand_executor.py `
  tests/unit/mcp/test_manager.py `
  tests/unit/adapters/test_desktop_adapter.py `
  tests/unit/adapters/test_browser_adapter.py `
  tests/unit/api/test_tools_and_evals_routes.py `
  tests/unit/core/test_research_patterns.py `
  tests/unit/core/test_vendor_runtime.py `
  tests/unit/test_planner.py -q
```

خروجی:
- `50 passed`
- خطای تست: `0`

## تغییرات کلیدی تاییدشده
- Contract تکمیل‌شده ExecutionResult:
  - `src/aria/core/schemas/execution.py`
  - `src/aria/core/hand/executor.py`
- resolver backend در مسیر Hand:
  - `src/aria/core/hand/hand.py`
- wiring backend-aware در browser/desktop:
  - `src/aria/adapters/browser/adapter.py`
  - `src/aria/adapters/desktop/adapter.py`
- prewarm/probe واقعی vendor runtime:
  - `src/aria/core/tools/vendor_runtime.py`
  - `src/aria/api/routes/tools.py`
  - `src/aria/api/main.py`
- مصرف اجرایی patternهای `.research` در planner:
  - `src/aria/core/learning/research_patterns.py`
  - `src/aria/core/brain/nodes/planner.py`
- ممیزی ۱۰۰٪ repo coverage:
  - `config/repo_integration_matrix.yaml`
  - `tests/unit/phase42/test_repo_coverage_matrix.py`

## موارد deferred شفاف
- `vendor/browser-use-web-ui`
  - استفاده: dev diagnostics
  - دلیل deferred: intentionally خارج از runtime chain
  - وضعیت در matrix: `deferred_with_reason`
