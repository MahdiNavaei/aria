# ARIA Phase 70 - Private Demo Polish & Environment Guardrails

## Executive Verdict

`PRIVATE_DEMO_POLISH_RUN_PASSED`

ARIA supports the controlled private read-only Python.org demo with cleaner dashboard history, environment guardrails, manual HITL, real `BrowserAdapter` execution, real Hand/Eye extraction, persisted backend results, verified evidence, and clean Task View/Dashboard proof.

This verdict is scoped only to the exact controlled contract below. It does not claim arbitrary browsing, external clicks, forms, login, job apply, public demo readiness, QLoRA runtime adaptation, or self-improvement.

## Fresh Run Summary

| Item | Value |
| --- | --- |
| Phase | `[70] Private Demo Polish & Environment Guardrails` |
| Verdict | `PRIVATE_DEMO_POLISH_RUN_PASSED` |
| Final fresh run/task ID | `f3f3be33` |
| Target URL | `https://www.python.org/downloads/` |
| Domain selected in UI | `Generic` |
| Backend domain | `generic` |
| Runtime status | `completed` |
| Manual HITL request | `risk_f3f3be33_web.navigate` |
| Manual HITL proof | UI HITL approval posted `POST /api/tasks/f3f3be33/hitl`; backend logged `HITL response received action=approve` |
| Evidence manifest | [manifest.json](data/artifacts/evidence/2026-06-05/f3f3be33/step_2/evb_b85ee83056b92a31/manifest.json) |
| Evidence verify output | [evidence_verify_f3f3be33.txt](output/phase70/evidence_verify_f3f3be33.txt) |
| Backend task snapshot | [task_f3f3be33.json](output/phase70/task_f3f3be33.json) |
| Final task-history snapshot | [task_history_final.json](output/phase70/task_history_final.json) |
| Final dashboard metrics | [metrics_final.json](output/phase70/metrics_final.json) |
| Dashboard screenshot | [dashboard_final.png](output/phase70/dashboard_final.png) |
| Task View screenshot | [task_view_final.png](output/phase70/task_view_final.png) |
| HITL screenshot | [hitl_pending_final.png](output/phase70/hitl_pending_final.png) |

## Controlled Contract

Accepted exact goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

Rejected/out-of-scope actions:

- external clicks;
- form filling or submission;
- login or credential use;
- job apply;
- QLoRA/self-improvement;
- broad autonomous browsing outside the exact URL-locked contract.

## Implementation Summary

| Area | Files | Status | Notes |
| --- | --- | --- | --- |
| Dashboard history | [page.tsx](frontend/src/app/page.tsx) | Done | Added backend-backed Recent Demo Runs panel using `useTaskHistory()`, structured field preview, domain/status, and evidence indicator. |
| Metrics authority | [metrics.py](src/aria/api/routes/metrics.py) | Done | Dashboard metrics now prefer persisted task history, with legacy job-file metrics retained as fallback. |
| HITL metric persistence | [task_history.py](src/aria/api/task_history.py) | Done | Preserves string or dict HITL responses so manual approvals can contribute to dashboard HITL metrics. |
| Preflight guardrails | [run_controlled_live_demo_preflight.ps1](scripts/demo/run_controlled_live_demo_preflight.ps1) | Done | Replaced stale demo target, added Python version/PYTHONPATH checks, fail-closed TLS guard, WorkFinder scan, and Phase 69 evidence verification. |
| Backend tests | [test_api.py](tests/integration/test_api.py) | Done | Added metrics-from-history and recent-tasks fallback coverage. |
| Frontend contract tests | [task-history-contract.test.mjs](frontend/tests/task-history-contract.test.mjs) | Done | Verifies dashboard uses backend task history and evidence after reload. |
| Preflight tests | [test_phase70_private_demo_preflight.py](tests/unit/scripts/test_phase70_private_demo_preflight.py) | Done | Guards Python.org target, no `example.com`, fail-closed TLS behavior, and Python/PYTHONPATH checks. |

## Runtime Timeline

| Time Asia/Tehran | Event |
| --- | --- |
| `07:07` | Backend/frontend restarted on ports `8000` and `3000` with clean TLS environment and `PYTHONPATH=d:\Projects\ARIA\src`. |
| `07:10` | First Phase 70 run `5bee268f` submitted through UI; completed, but exposed dashboard HITL metric gap because string `hitl_response` was not preserved in history. |
| `07:18` | Backend restarted after HITL metric preservation fix. |
| `07:19:26` | Final UI submission created fresh run `f3f3be33`. |
| `07:19:30` | Brain started, planned `web.navigate`, and selected Hand. |
| `07:19:36` | Manual HITL request `risk_f3f3be33_web.navigate` created for URL-locked navigation. |
| `07:20:29` | Operator approved through HITL UI; backend accepted `POST /api/tasks/f3f3be33/hitl`. |
| `07:20:30` | Runtime logged `auto_approve=False`, `automation_mode=False`, `recent_human_approval=True`; `BrowserAdapter` executed `web.navigate`. |
| `07:20:59` | Runtime executed `web.extract`; `BrowserAdapter` captured structured visible fields. |
| `07:21:00` | Brain completed, backend persisted result and evidence bundle reference. |
| `07:21` | Evidence hashes validated; Task View and Dashboard reloaded and captured. |

## Structured Extraction Proof

| Field | Value |
| --- | --- |
| `page_title` | `Download Python | Python.org` |
| `url` | `https://www.python.org/downloads/` |
| `page_header` | `Download the latest version for Windows` |
| `release_or_version_text` | `Python 3.14.5` |
| `primary_download_text` | `Download Python install manager` |
| `release_date` | `May 10, 2026` |
| `standalone_installer_text` | `Or get the standalone installer for Python 3.14.5` |
| `alternate_os_links_text` | `Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other` |
| `testing_release_links_text` | `Want to help test development versions of Python 3.15? Pre-releases, Docker images` |
| `release_notes_label` | `Release notes` |
| `status` | `completed` |

## Evidence Verification

| Check | Result |
| --- | --- |
| Manifest exists | Pass |
| Hash verification | `ok=True` |
| Checked artifacts | `3` |
| Missing artifacts | `[]` |
| Hash mismatches | `[]` |
| Evidence bundle ID | `evb_b85ee83056b92a31` |
| Execution ID | `exec_98bd6317c397` |
| Trace ID | `726cd2e1-c296-4a70-b4bb-6283511f892c` |
| Capability | `web.extract` |
| Producer | `hand.web` |

Verified bundle files:

- `evidence_pack.json`
- `observation_summary.json`
- `result_payload_compact.json`
- `hashes.json`
- `manifest.json`
- `redaction_report.json`
- `summary.json`

## UI Proof

| UI artifact | Path | Verification |
| --- | --- | --- |
| Final dashboard screenshot | [dashboard_final.png](output/phase70/dashboard_final.png) | Shows `Tasks Today: 2`, `HITL Interventions: 33.3%`, Recent Demo Runs, and evidence attached. |
| Final dashboard snapshot | [dashboard_final_snapshot.md](output/phase70/dashboard_final_snapshot.md) | Accessibility proof of metrics and backend history after reload. |
| Final Task View screenshot | [task_view_final.png](output/phase70/task_view_final.png) | Shows `f3f3be33` completed with structured result JSON and evidence reference. |
| Final Task View snapshot | [task_view_final_snapshot.md](output/phase70/task_view_final_snapshot.md) | Accessibility proof of persisted backend history after reload. |
| Final HITL screenshot | [hitl_pending_final.png](output/phase70/hitl_pending_final.png) | Shows `risk_f3f3be33_web.navigate` pending before manual approval. |
| Final HITL snapshot | [hitl_pending_final_snapshot.md](output/phase70/hitl_pending_final_snapshot.md) | Shows request ID, risk level, explanation, and `approve/reject/retry` actions. |

## Preflight Results

Final captured transcript: [preflight_after_metric_fix.txt](output/phase70/preflight_after_metric_fix.txt)

| Check | Result |
| --- | --- |
| Python version | Pass: `3.13.10` |
| `PYTHONPATH` | Pass: `D:\Projects\ARIA\src` |
| Editable import | Pass: `D:\Projects\ARIA\src\aria\__init__.py` |
| Docker engine | Pass: `29.2.0` |
| Redis/Qdrant/Redpanda | Pass: healthy |
| Backend health | Pass: HTTP `200` |
| Frontend | Pass: HTTP `200` |
| WorkFinder path scan | Pass: no active legacy path references |
| `NODE_TLS_REJECT_UNAUTHORIZED` | Pass: not set to `0` |
| Authoritative prior evidence | Pass: Phase 69 manifest verified `ok=True`, `checked_count=3` |
| Stale `example.com` in preflight | Pass: no matches |

## Safety and Forbidden Signature Scan

Final scan output: [forbidden_signature_scan_final.txt](output/phase70/forbidden_signature_scan_final.txt)

```text
NO_CRITICAL_FORBIDDEN_SIGNATURES_FOUND
```

Runtime safety proof:

- `web.navigate` required manual HITL.
- Backend logged `HITL response received action=approve`.
- Backend logged `auto_approve=False`, `automation_mode=False`, and `recent_human_approval=True`.
- No `capability=web.click`, `capability=web.fill`, `capability=web.submit`, `capability=job.apply`, login, credential use, or automation bypass signature was found in the narrowed final scan.
- QLoRA remained idle and was not used in extraction.
- MCP connected for time/registry health only; extraction was performed through BrowserAdapter/Hand path, not MCP browser extraction.

## Tests and Commands Executed

| Command | Result |
| --- | --- |
| `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m py_compile src\aria\api\routes\metrics.py src\aria\api\task_history.py` | Passed |
| `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests\unit\scripts\test_phase70_private_demo_preflight.py tests\integration\test_api.py -q` | `25 passed` |
| `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\test_planner.py tests\unit\test_executor.py tests\unit\adapters\test_browser_adapter.py tests\integration\test_browser_adapter.py tests\unit\core\hand\test_evidence_pack_phase5.py tests\integration\test_hand_evidence_pack.py tests\unit\core\policy_wall\test_policy_engine.py tests\unit\core\policy_wall\test_action_firewall.py tests\unit\hitl\test_timeout_worker.py tests\integration\test_hitl_api.py tests\unit\api\test_task_runtime.py -q` | `105 passed` |
| `npm run test:node` from [frontend](frontend) | `26 passed` |
| `npm run test:vitest` from [frontend](frontend) | `3 passed` |
| `npm run lint` from [frontend](frontend) | Passed |
| `.\scripts\demo\run_controlled_live_demo_preflight.ps1` with clean TLS env and `PYTHONPATH=d:\Projects\ARIA\src` | `12 PASS, 0 WARN, 0 FAIL` |
| `verify_evidence_bundle(...)` for final manifest | `ok=True`, `checked_count=3`, no missing files, no hash mismatches |
| Python import guard | `aria` and `anyio` resolved inside `D:\Projects\ARIA`; `workfinder=[]` |

Frontend Node test warnings:

- Node emitted `MODULE_TYPELESS_PACKAGE_JSON` warnings for local ES module helper files. Tests passed; this is non-critical and pre-existing.

Backend warnings:

- Existing `websockets` legacy handler deprecation warning remains in backend stderr.
- One non-critical screenshot cleanup warning appeared for an old missing screenshot path.

## Status Classification

### Done

- Dashboard now uses backend task history for private demo visibility.
- Dashboard metrics no longer rely only on job files when task history exists.
- Preflight fails closed on `NODE_TLS_REJECT_UNAUTHORIZED=0`.
- Preflight validates Python version, `PYTHONPATH`, editable import, Docker services, WorkFinder drift, and prior evidence.
- Stale preflight `example.com` target removed.
- Manual HITL, real BrowserAdapter, structured extraction, backend persistence, UI proof, and evidence verification passed for `f3f3be33`.

### In Progress / Ambiguous

- `Tasks Today` is history-backed and visible after the final run, but historical in-memory versus Redis reload semantics still deserve a dedicated restart-resume test beyond this private demo path.
- HITL intervention rate for older history entries can be incomplete if those entries were written before Phase 70's HITL response preservation fix.

### Planned / Follow-up

- Remove the Node `MODULE_TYPELESS_PACKAGE_JSON` warnings by deciding whether the frontend test helper files or `package.json` should use explicit module type declarations.
- Address the backend `websockets` deprecation warning.
- Review screenshot cleanup behavior so old missing files do not emit presentation-time warnings.
- Add a restart-resume test that asserts task history, HITL response metadata, and dashboard metrics survive backend restart with Redis as the authority.

## Ledger Update

Checkpoint `[70] Private Demo Polish & Environment Guardrails` appended to [AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md).
