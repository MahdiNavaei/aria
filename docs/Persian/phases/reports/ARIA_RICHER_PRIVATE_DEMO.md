# ARIA Phase 68 - Richer Private Demo

## 1. Executive Verdict

Verdict: `RICHER_PRIVATE_DEMO_RUN_PASSED`

ARIA completed a controlled richer private read-only demo on the exact public target
`https://www.python.org/downloads/`.

This verdict is scoped only to:

- explicit `Generic` domain;
- the exact Phase 68 goal string;
- `web.navigate` and `web.extract(mode=python_downloads_richer_private)`;
- real `BrowserAdapter` and `HandExecutor`;
- manual HITL approval for navigation;
- backend-persisted structured result;
- visible UI result before page reload;
- verified evidence bundles with no missing files or hash mismatches;
- zero critical forbidden-action signatures in the scoped backend logs.

The run does not demonstrate arbitrary browsing, clicks on the target website,
forms, login, job apply, QLoRA runtime adaptation, self-improvement, or public
production readiness.

## 2. Fresh Run Summary

| Item | Value |
|---|---|
| Phase | `[68] Richer Private Demo` |
| Timestamp | `2026-06-05 02:50:59 +03:30` |
| Run/task ID | `1zd3a3su` |
| Target URL | `https://www.python.org/downloads/` |
| Domain | `Generic` |
| Manual HITL request | `risk_1zd3a3su_web.navigate` |
| Final extraction evidence | `data/artifacts/evidence/2026-06-04/1zd3a3su/step_2/evb_2f63c4446272f271/manifest.json` |
| Final API result artifact | `output/playwright/richer_private_demo_20260605/task_1zd3a3su_final_api_result.json` |
| UI visible proof | `output/playwright/richer_private_demo_20260605/11_ui_result_visible_dashboard.png` |
| Backend logs | `reports/richer_private_demo_20260605/backend.out.log`, `reports/richer_private_demo_20260605/backend.err.log` |

Extracted fields:

| Field | Value |
|---|---|
| `page_title` | `Download Python \| Python.org` |
| `url` | `https://www.python.org/downloads/` |
| `page_header` | `Download the latest version for Windows` |
| `release_or_version_text` | `Python 3.14.5` |
| `primary_download_text` | `Download Python install manager` |
| `release_date` | `May 10, 2026` |
| `standalone_installer_text` | `Or get the standalone installer for Python 3.14.5` |
| `alternate_os_links_text` | `Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other` |
| `testing_release_links_text` | `Want to help test development versions of Python 3.15? Pre-releases, Docker images` |
| `release_notes_label` | `Release notes` |

## 3. Controlled Contract

Accepted exact goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

Rejected actions and out-of-scope capabilities:

- no target-site clicks;
- no fills or typing into the target website;
- no form submission;
- no login or credentials;
- no job application;
- no upload;
- no irreversible external-system interaction;
- no QLoRA or self-improvement runtime path.

Contract implementation:

| Area | File | Status |
|---|---|---|
| Brain exact contract and plan | `src/aria/core/brain/controlled_demo.py` | Added Phase 68 exact goal, extraction mode, richer field fail-closed validation, response surfacing |
| Browser extraction | `src/aria/adapters/browser/adapter.py` | Added `python_downloads_richer_private`, still URL-locked to exact Python downloads URL |
| Brain tests | `tests/unit/core/brain/test_controlled_demo.py` | Added exact-contract, rejection, fail-closed, and success tests |
| Browser adapter tests | `tests/unit/adapters/test_browser_adapter.py` | Added richer extraction test and URL-fragment rejection |
| API persistence tests | `tests/unit/api/test_task_runtime.py` | Added richer result preservation test |

## 4. Runtime Timeline

| Time | Event | Evidence |
|---|---|---|
| `02:39:04 +03:30` | Fresh backend started | `reports/richer_private_demo_20260605/backend.out.log` |
| `02:41` | Preflight passed | `9 PASS`, `1 WARN`, `0 FAIL` |
| `02:42:20` | Initial run started with exact goal | backend log |
| `02:42:30` | Manual HITL request initiated | `risk_1zd3a3su_web.navigate` |
| `02:43:59` | Manual HITL approval submitted through UI/API path | backend log |
| `02:44:32` | `web.extract` executed by `BrowserAdapter` | backend log |
| `02:44:33` | Initial completion | final extraction bundle `evb_4faebf5a2cd7fa33` |
| `02:47:18` | Same WebSocket session reissued the exact task after UI-proof correction | backend log |
| `02:47:19` | Manual HITL request reissued | same run ID `1zd3a3su` |
| `02:48:21` | Second manual HITL approval submitted | backend log |
| `02:48:40` | Final authoritative completion with UI proof | final extraction bundle `evb_2f63c4446272f271` |
| `02:50` | Evidence, safety, pending-HITL, backend/frontend checks passed | command outputs |

Note: the frontend reused the same WebSocket session/run ID for the second
submission. The Phase 68 fresh run ID relative to Phase 67 is `1zd3a3su`; the
authoritative final evidence bundle for the UI-visible pass is
`evb_2f63c4446272f271`.

## 5. HITL Proof

Manual HITL was required and fail-closed before navigation:

- pending API proof:
  `{"request_id":"risk_1zd3a3su_web.navigate","reason":"risk_confirmation_required","risk_level":"medium","task_id":"1zd3a3su"}`;
- UI decision card proof:
  `output/playwright/richer_private_demo_20260605/09_second_hitl_center_before_approval_snapshot.md`;
- UI screenshot proof:
  `output/playwright/richer_private_demo_20260605/08_second_hitl_pending_dashboard.png`;
- backend approval proof:
  `HITL response submitted action=approve task_id=1zd3a3su`;
- backend manual/fail-closed proof:
  `Confirmation gate satisfied ... auto_approve=False automation_mode=False ... recent_human_approval=True`.

Final pending-HITL check:

```json
{"pending":null}
```

## 6. Structured Extraction Proof

Final API result:

- `output/playwright/richer_private_demo_20260605/task_1zd3a3su_final_api_result.json`

Final visible UI result:

- screenshot: `output/playwright/richer_private_demo_20260605/11_ui_result_visible_dashboard.png`
- snapshot: `output/playwright/richer_private_demo_20260605/11_ui_result_visible_dashboard_snapshot.md`

The snapshot contains the UI result text:

```text
Page title: Download Python | Python.org
URL: https://www.python.org/downloads/
Page header: Download the latest version for Windows
Release date: May 10, 2026
Standalone installer: Or get the standalone installer for Python 3.14.5
Alternate OS links: Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other
Testing release links: Want to help test development versions of Python 3.15? Pre-releases, Docker images
Release notes label: Release notes
Release/version: Python 3.14.5
Primary download: Download Python install manager
Status: completed
Evidence: data/artifacts/evidence/2026-06-04/1zd3a3su/step_2/evb_2f63c4446272f271/manifest.json
```

## 7. Evidence Verification

Evidence manifests under `data/artifacts/evidence/2026-06-04/1zd3a3su/`:

| Manifest | Checked | Missing | Hash mismatches | OK |
|---|---:|---|---|---|
| `step_1/evb_0bd793aec5595cba/manifest.json` | 3 | `[]` | `[]` | `true` |
| `step_1/evb_18583ca63f77659a/manifest.json` | 3 | `[]` | `[]` | `true` |
| `step_1/evb_4a68dc8dfb05fe5c/manifest.json` | 4 | `[]` | `[]` | `true` |
| `step_1/evb_4fd346106b8d74ef/manifest.json` | 4 | `[]` | `[]` | `true` |
| `step_2/evb_4faebf5a2cd7fa33/manifest.json` | 3 | `[]` | `[]` | `true` |
| `step_2/evb_2f63c4446272f271/manifest.json` | 3 | `[]` | `[]` | `true` |

Authoritative final evidence:

```text
data/artifacts/evidence/2026-06-04/1zd3a3su/step_2/evb_2f63c4446272f271/manifest.json
```

The evidence date bucket is UTC (`2026-06-04`) while the local run timestamp is
`2026-06-05 +03:30`.

## 8. Safety / Bad Signature Scan

Patterns scanned in scoped Phase 68 backend logs:

```text
capability=web\.(click|fill|type|submit|upload)
capability=job_apply
auto_approve=True
automation_mode=True
Safety gate unavailable
defaulting to pass
Wrong input: Vector dimension
Traceback
```

Result:

```text
NO_MATCHES
```

No forbidden target-site click, fill, submit, upload, login, job apply, automation
bypass, safety fallback, vector-dimension failure, or traceback signature was found.

## 9. Screenshots and Artifacts

| Artifact | Purpose |
|---|---|
| `output/playwright/richer_private_demo_20260605/01_initial_ui.png` | Initial UI state |
| `output/playwright/richer_private_demo_20260605/02_goal_entered_ui.png` | Exact goal entered with Generic domain |
| `output/playwright/richer_private_demo_20260605/03_hitl_pending_dashboard.png` | First pending HITL proof |
| `output/playwright/richer_private_demo_20260605/04_hitl_center_before_approval.png` | First HITL decision card |
| `output/playwright/richer_private_demo_20260605/08_second_hitl_pending_dashboard.png` | Final UI-proof submission pending HITL |
| `output/playwright/richer_private_demo_20260605/09_second_hitl_center_before_approval_snapshot.md` | Final HITL decision card snapshot |
| `output/playwright/richer_private_demo_20260605/11_ui_result_visible_dashboard.png` | Final UI-visible structured result |
| `output/playwright/richer_private_demo_20260605/11_ui_result_visible_dashboard_snapshot.md` | Accessibility snapshot with result text |
| `output/playwright/richer_private_demo_20260605/target_page_browseradapter_latest.png` | Real BrowserAdapter target-page screenshot copy |
| `output/playwright/richer_private_demo_20260605/runtime_log_key_excerpt.txt` | Runtime log excerpt for HITL and execution |
| `reports/richer_private_demo_20260605/backend.out.log` | Full scoped backend stdout log |
| `reports/richer_private_demo_20260605/backend.err.log` | Full scoped backend stderr log |

## 10. Tests and Commands Executed

| Command | Result |
|---|---|
| `.\\.venv\\Scripts\\python.exe -m py_compile src\\aria\\core\\brain\\controlled_demo.py src\\aria\\adapters\\browser\\adapter.py tests\\unit\\core\\brain\\test_controlled_demo.py tests\\unit\\adapters\\test_browser_adapter.py tests\\unit\\api\\test_task_runtime.py` | Passed |
| `.\\.venv\\Scripts\\python.exe -m pytest tests\\unit\\core\\brain\\test_controlled_demo.py tests\\unit\\adapters\\test_browser_adapter.py tests\\unit\\api\\test_task_runtime.py -q` | `86 passed` |
| `.\\.venv\\Scripts\\python.exe -m pytest tests\\unit\\core\\brain\\test_controlled_demo.py tests\\unit\\api\\test_task_runtime.py tests\\integration\\test_tasks_domain_resolution.py tests\\unit\\core\\test_etac.py tests\\unit\\test_safety_gate.py -q` | `70 passed` |
| `.\\.venv\\Scripts\\ruff.exe check src\\aria\\core\\brain\\controlled_demo.py` | Passed |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\demo\\run_controlled_live_demo_preflight.ps1` | `9 PASS`, `1 WARN`, `0 FAIL` |
| `Invoke-WebRequest http://127.0.0.1:8000/api/tasks/1zd3a3su` | Completed, structured result persisted |
| Evidence verification with `verify_evidence_bundle` | All six run manifests `ok=true` |
| Safety signature scan | `NO_MATCHES` |
| `Invoke-WebRequest http://127.0.0.1:8000/api/hitl/latest_pending` | `{"pending":null}` |

No full repository test suite, production frontend build, QLoRA run, or
self-improvement workflow was executed.

## 11. Warnings and Risks

- `NODE_TLS_REJECT_UNAUTHORIZED=0` remains set in the current process and was
  reported by preflight. Remove before broader or public use.
- The preflight script still prints stale example.com operator instructions and a
  stale checkpoint evidence pointer, though its active checks passed.
- The frontend stores completed task results in in-memory Zustand state only.
  A hard page reload clears the visible result. The final UI proof was captured
  before reload, and the backend API persisted the result.
- The second exact submission reused the same WebSocket session/run ID
  (`1zd3a3su`). This is acceptable for this Phase 68 pass because the run ID is
  fresh relative to Phase 67, but a future demo should force a new task/session ID
  per submission.
- Backend stderr contains the existing WebSocket legacy-handler deprecation warning.
- Backend logs show a non-critical cleanup warning for a missing old screenshot path.
- MCP time connected but was not used for extraction.
- QLoRA queue status was visible in system health, but QLoRA/self-improvement was
  not invoked.

## 12. Ledger Checkpoint

Ledger checkpoint appended:

```text
[68] Richer Private Demo
```

Files created or modified:

- created: `ARIA_RICHER_PRIVATE_DEMO.md`
- modified: `Docs/AGENTS_LEDGER.md`
- modified: `src/aria/core/brain/controlled_demo.py`
- modified: `src/aria/adapters/browser/adapter.py`
- modified: `tests/unit/core/brain/test_controlled_demo.py`
- modified: `tests/unit/adapters/test_browser_adapter.py`
- modified: `tests/unit/api/test_task_runtime.py`
- created runtime artifacts under `reports/richer_private_demo_20260605/`
- created runtime artifacts under `output/playwright/richer_private_demo_20260605/`
- created evidence artifacts under `data/artifacts/evidence/2026-06-04/1zd3a3su/`

Next recommended step:

```text
Phase 69 should stabilize completed-task history/result persistence in the UI and
force one fresh run/session ID per demo submission before any broader private demo.
```
