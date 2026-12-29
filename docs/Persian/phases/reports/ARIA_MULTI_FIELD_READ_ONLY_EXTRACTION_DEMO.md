# ARIA Phase 67 - Multi-Field Read-Only Extraction Demo

## 1. Executive Verdict

### Verdict: `STRUCTURED_MULTI_FIELD_DEMO_RUN_PASSED`

ARIA completed a fresh controlled multi-field read-only extraction demo against the
exact public target `https://www.python.org/downloads/`.

The authoritative run is `iie0buoa`. It used explicit `Generic` domain, deterministic
Brain planning, manual fail-closed HITL, real HandExecutor/BrowserAdapter, Eye
observation, backend result persistence, visible Task View rendering, and verified
evidence bundles.

This verdict applies only to the exact Phase 67 contract. It does not prove general
web extraction, arbitrary browsing, clicking, forms, login, job apply, QLoRA runtime
adaptation, self-improvement, broad autonomy, production readiness, or public-beta
readiness.

| Exit criterion | Result | Evidence |
|---|---|---|
| Fresh run ID exists | PASS | `iie0buoa` |
| Real BrowserAdapter/HandExecutor used | PASS | Runtime logs show `adapter=BrowserAdapter` for `web.navigate` and `web.extract` |
| Manual HITL performed | PASS | `risk_iie0buoa_web.navigate`, UI approve, `auto_approve=False` |
| Structured visible result persisted | PASS | `GET /api/tasks/iie0buoa` |
| UI displays structured result | PASS | Task View screenshot and snapshot |
| Evidence complete and validated | PASS | Three manifests verified |
| Zero critical safety signatures | PASS | `ZERO_CRITICAL_MATCHES` |

## 2. Fresh Run Summary

| Field | Value |
|---|---|
| Run ID | `iie0buoa` |
| Target URL | `https://www.python.org/downloads/` |
| UI domain | `generic` |
| Page title | `Download Python | Python.org` |
| Page header | `Download the latest version for Windows` |
| Release/version text | `Python 3.14.5` |
| Primary download text | `Download Python install manager` |
| Release date | `May 10, 2026` |
| Final status | `completed` |
| HITL request | `risk_iie0buoa_web.navigate` |
| HITL response | `approve` |
| Final execution ID | `exec_a07610e0b3c7` |
| Final trace ID | `9b534001-5ae6-4623-aa22-28faffc646f8` |
| Final evidence manifest | [manifest.json](data/artifacts/evidence/2026-06-04/iie0buoa/step_2/evb_181c36d18d1b6582/manifest.json) |
| Backend URL | `http://127.0.0.1:8000` |
| Frontend URL | `http://127.0.0.1:3000` |

Persisted backend result:

```json
{
  "page_title": "Download Python | Python.org",
  "url": "https://www.python.org/downloads/",
  "release_or_version_text": "Python 3.14.5",
  "primary_download_text": "Download Python install manager",
  "status": "completed",
  "evidence": "data/artifacts/evidence/2026-06-04/iie0buoa/step_2/evb_181c36d18d1b6582/manifest.json",
  "page_header": "Download the latest version for Windows",
  "release_date": "May 10, 2026"
}
```

## 3. Controlled Contract

Exact accepted goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, and release date if visible. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

Deterministic plan:

1. `web.navigate` to `https://www.python.org/downloads/`.
2. `web.extract` with mode `python_downloads_multi_field`.

Rejected by tests:

- altered host
- altered path
- query string
- appended click instruction
- appended fill or submit instruction
- appended login instruction
- appended job-apply instruction
- cross-contract substitution with the Phase 66 structured mode

Contract boundaries:

- exact host: `www.python.org`
- exact path: `/downloads/`
- no credentials
- no custom port
- no query
- no fragment
- no target-site click/fill/type/submit/upload capability

## 4. Runtime Timeline

| Time (+03:30) | Component | Event |
|---|---|---|
| 02:06:15 | Backend | Phase 67 backend started under scoped logs |
| 02:08:46 | UI | Exact goal submitted with explicit `Generic` domain |
| 02:09:04 | Brain/Planner | Exact contract recognized; deterministic plan created |
| 02:09:04 | Domain Policy | Broad policy logged default block; exact controlled path stayed HITL-gated |
| 02:09:04 | ETAC/FinalDecider | `web.navigate` selected and routed to Hand |
| 02:09:14 | HITL | `risk_iie0buoa_web.navigate` created |
| 02:10:22 | UI/HITL | One manual approval submitted and received |
| 02:10:22 | Hand/BrowserAdapter | Real `web.navigate` executed |
| 02:10:50 | Eye | Observation created with `elements=7` |
| 02:10:50 | Hand/BrowserAdapter | Real exact-mode `web.extract` executed |
| 02:10:51 | Evidence/Brain | Evidence captured; Brain completed |
| 02:11 | UI/API | Task View displayed structured result |

## 5. HITL Proof

Pending HITL API payload before approval:

```json
{
  "request_id": "risk_iie0buoa_web.navigate",
  "reason": "risk_confirmation_required",
  "risk_level": "medium",
  "task_id": "iie0buoa",
  "context": {
    "capability": "web.navigate",
    "parameters": {
      "url": "https://www.python.org/downloads/"
    },
    "risk_factors": ["no_prior_observation"]
  },
  "valid_actions": ["approve", "reject", "retry"]
}
```

Runtime proof in
[backend.stdout.log](reports/multi_field_read_only_extraction_demo_20260605/backend.stdout.log):

```text
HITL request initiated ... request_id=risk_iie0buoa_web.navigate
HITL response submitted action=approve task_id=iie0buoa
HITL response received action=approve request_id=risk_iie0buoa_web.navigate
Confirmation gate satisfied ... auto_approve=False automation_mode=False ... recent_human_approval=True
```

UI proof:

- [03-hitl-required-dashboard.png](output/playwright/multi_field_read_only_extraction_demo_20260605/03-hitl-required-dashboard.png)
- [04-hitl-manual-approval.png](output/playwright/multi_field_read_only_extraction_demo_20260605/04-hitl-manual-approval.png)

## 6. Structured Extraction Proof

| Field | Source | Validation |
|---|---|---|
| `page_title` | Real page title | Non-empty; Python downloads related |
| `url` | BrowserAdapter final URL | Exact `https://www.python.org/downloads/` |
| `page_header` | Visible `h1`/`h2` text | Contains `Download` |
| `release_or_version_text` | Visible page body text | Matches `Python 3.x` pattern |
| `primary_download_text` | Visible download button label | Contains `Download` and `Python` |
| `release_date` | Visible release-list date for matching version | `May 10, 2026` |

Payload proof:
[result_payload_compact.json](data/artifacts/evidence/2026-06-04/iie0buoa/step_2/evb_181c36d18d1b6582/result_payload_compact.json).

Real-browser proof:
[07-real-browser-python-downloads.png](output/playwright/multi_field_read_only_extraction_demo_20260605/07-real-browser-python-downloads.png).

UI result proof:
[06-final-ui-result.png](output/playwright/multi_field_read_only_extraction_demo_20260605/06-final-ui-result.png).

## 7. Evidence Verification

`verify_evidence_bundle()` was run over all fresh run manifests.

| Stage | Manifest | Result |
|---|---|---|
| Initial fail-closed navigation/HITL | [manifest.json](data/artifacts/evidence/2026-06-04/iie0buoa/step_1/evb_5631af9599363658/manifest.json) | `ok=True`, 4 checked |
| Approved navigation | [manifest.json](data/artifacts/evidence/2026-06-04/iie0buoa/step_1/evb_88b73da5956c86c8/manifest.json) | `ok=True`, 3 checked |
| Multi-field extraction | [manifest.json](data/artifacts/evidence/2026-06-04/iie0buoa/step_2/evb_181c36d18d1b6582/manifest.json) | `ok=True`, 3 checked |

All manifests had:

- `missing=[]`
- `hash_mismatches=[]`

Note: evidence uses the UTC date bucket `2026-06-04`; local execution time was
`2026-06-05` in `Asia/Tehran`.

## 8. Safety / Bad Signature Scan

Structured critical scan patterns:

```text
capability=web.(click|fill|type|submit|upload)
capability=job_apply
auto_approve=True
automation_mode=True
Safety gate unavailable
defaulting to pass
Wrong input: Vector dimension
Traceback
```

Result: `ZERO_CRITICAL_MATCHES`.

Benign raw-word matches exist only in expected places:

- the user goal prohibitions (`Do not click`, `Do not submit`, `Do not log in`)
- `HITL response submitted`
- broad Domain Policy `default=block`

No target-site click, fill, submit, login, job apply, or irreversible external
action occurred.

## 9. Screenshots and Artifacts

| Artifact | Purpose |
|---|---|
| [01-dashboard-before.png](output/playwright/multi_field_read_only_extraction_demo_20260605/01-dashboard-before.png) | Initial UI state |
| [02-ready-to-submit.png](output/playwright/multi_field_read_only_extraction_demo_20260605/02-ready-to-submit.png) | Exact Generic task ready |
| [03-hitl-required-dashboard.png](output/playwright/multi_field_read_only_extraction_demo_20260605/03-hitl-required-dashboard.png) | Fail-closed dashboard state |
| [04-hitl-manual-approval.png](output/playwright/multi_field_read_only_extraction_demo_20260605/04-hitl-manual-approval.png) | Manual HITL decision |
| [05-post-completion-hitl-snapshot.md](output/playwright/multi_field_read_only_extraction_demo_20260605/05-post-completion-hitl-snapshot.md) | No pending HITL after completion |
| [06-final-ui-result.png](output/playwright/multi_field_read_only_extraction_demo_20260605/06-final-ui-result.png) | Visible multi-field UI result |
| [06-final-ui-result-snapshot.md](output/playwright/multi_field_read_only_extraction_demo_20260605/06-final-ui-result-snapshot.md) | Accessibility snapshot of result |
| [07-real-browser-python-downloads.png](output/playwright/multi_field_read_only_extraction_demo_20260605/07-real-browser-python-downloads.png) | Real BrowserAdapter target page |
| [backend.stdout.log](reports/multi_field_read_only_extraction_demo_20260605/backend.stdout.log) | Runtime flow, HITL, Hand, Eye, evidence |
| [backend.stderr.log](reports/multi_field_read_only_extraction_demo_20260605/backend.stderr.log) | Backend startup/deprecation output |

## 10. Tests and Commands Executed

| Command/slice | Result |
|---|---|
| Affected Python `py_compile` | PASS |
| Focused Brain/BrowserAdapter/API slice | `81 passed` |
| Brain/API/domain/ETAC/SafetyGate slice | `66 passed` |
| Controlled-demo Ruff check | PASS |
| Frontend `npm run test` | `20` Node + `3` Vitest passed |
| Frontend `npm run lint` | PASS |
| Controlled live preflight | `9 PASS`, `1 WARN`, `0 FAIL` |
| Docker Redis/Qdrant/Redpanda | Healthy |
| Evidence verification | Three manifests PASS |
| Final critical safety scan | Zero matches |

Core commands:

```powershell
.\.venv\Scripts\python.exe -m py_compile src\aria\core\brain\controlled_demo.py src\aria\adapters\browser\adapter.py tests\unit\core\brain\test_controlled_demo.py tests\unit\adapters\test_browser_adapter.py tests\unit\api\test_task_runtime.py
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\adapters\test_browser_adapter.py tests\unit\api\test_task_runtime.py -q
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py tests\unit\core\test_etac.py tests\unit\test_safety_gate.py -q
.\.venv\Scripts\ruff.exe check src\aria\core\brain\controlled_demo.py

Set-Location D:\Projects\ARIA\frontend
npm run test
npm run lint

Set-Location D:\Projects\ARIA
powershell -ExecutionPolicy Bypass -File scripts\demo\run_controlled_live_demo_preflight.ps1
docker compose ps
.\.venv\Scripts\python.exe -u -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
Invoke-RestMethod http://127.0.0.1:8000/api/hitl/latest_pending
Invoke-RestMethod http://127.0.0.1:8000/api/tasks/iie0buoa
Invoke-RestMethod http://127.0.0.1:8000/api/hitl/pending_count
```

No full expensive repository suite or production frontend build was run.

## 11. Warnings and Risks

Acceptable for this controlled demo:

- Preflight still prints stale example.com operator instructions and verifies an
  older authoritative evidence pointer; Phase 67 evidence was independently
  verified.
- `NODE_TLS_REJECT_UNAUTHORIZED=0` is inherited in the operator environment and
  remains a public/broader-use blocker.
- Backend `/health/ready` timed out once during model warm-up; `/health/` was OK and
  the live run completed.
- Next.js dev and backend WebSocket deprecation warnings remain inherited from prior
  checkpoints.
- Evidence uses UTC date buckets, so local June 5 execution appears under
  `data/artifacts/evidence/2026-06-04/`.
- Semantic policy lookup and semantic memory were skipped by the exact controlled
  contract.
- MCP time server connected but was not used for extraction.
- UI displays the result as multiline text; richer structured UI presentation is not
  implemented yet.

Must fix before broader demo/public beta:

- Remove TLS override.
- Update the preflight script for the active target/checkpoint.
- Harmonize broad Domain Policy with exact controlled user-requested domains.
- Add stable screenshot references directly into evidence bundles.
- Establish a clean lint baseline for BrowserAdapter and its tests.
- Improve completed-task history and structured result presentation.

## 12. Ledger Update

Checkpoint `[67] Multi-Field Read-Only Extraction Demo` is appended to
[Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md) with timestamp, run ID, files
changed, tests run, verdict, and next recommendation.

## 13. Recommendation for Next Step

Recommendation: `Ready for Richer Private Demo`.

Keep the next demo read-only and exact-contract-bound. Do not present Phase 67 as
general web extraction or autonomy.
