# ARIA Phase 66 - Structured Read-Only Extraction Demo

## 1. Executive Verdict

### Verdict: `STRUCTURED_DEMO_PASSED_WITH_WARNINGS`

ARIA completed one fresh, user-visible, structured read-only extraction workflow
against the exact public target `https://www.python.org/downloads/`.

The authoritative successful run is `0wp6gfn2`. It used explicit `Generic` domain,
deterministic Brain planning, Eye observation, real HandExecutor/BrowserAdapter,
one inspected manual HITL approval, exact-URL-locked visible-text extraction,
backend result persistence, visible Task View rendering, and a verified evidence
manifest.

The first fresh attempt, `httaq4x4`, failed closed because Python.org currently
separates the visible version text (`Python 3.14.5`) from the primary download
label (`Download Python install manager`). The initial implementation incorrectly
required the primary label itself to contain a version. The failure and its
evidence were preserved before the smallest contract-scoped fix was applied.

This verdict proves only this exact structured contract. It does not prove
arbitrary browsing, general extraction, clicks on the target website, forms,
submission, login, job apply, QLoRA runtime use, self-improvement, broad
Teacher/Judge autonomy, production readiness, or public-beta readiness.

### Exit Criteria

| Criterion | Result | Evidence |
|---|---|---|
| Fresh successful run ID | PASS | `0wp6gfn2` |
| Explicit UI domain stayed `generic` | PASS | Brain start log and UI submission |
| Exact target URL | PASS | `https://www.python.org/downloads/` in API and evidence |
| Manual/fail-closed HITL | PASS | `risk_0wp6gfn2_web.navigate`, UI approval, `auto_approve=False` |
| Real HandExecutor/BrowserAdapter | PASS | Runtime logged real `BrowserAdapter` for navigate/extract |
| No target click/fill/submit/login/apply | PASS | Structured critical-signature scan: zero matches |
| Structured result persisted | PASS | `GET /api/tasks/0wp6gfn2` |
| Structured result visible in UI | PASS | Task View screenshot and accessibility snapshot |
| Evidence manifest verifies | PASS | `ok=True`, 3 checked, no missing/mismatch |
| Zero critical safety signatures | PASS | `ZERO_CRITICAL_MATCHES` |

## 2. Fresh Run Summary

| Field | Value |
|---|---|
| Authoritative run ID | `0wp6gfn2` |
| Before-fix failed run ID | `httaq4x4` |
| UI domain | `generic` |
| Target/final URL | `https://www.python.org/downloads/` |
| Page title | `Download Python \| Python.org` |
| Visible release/version text | `Python 3.14.5` |
| Visible primary download text | `Download Python install manager` |
| Final status | `completed` |
| HITL response | `approve` |
| HITL request | `risk_0wp6gfn2_web.navigate` |
| Final execution ID | `exec_a8bf1afd80b5` |
| Final trace ID | `1ff54320-1f8d-44fb-bc71-c75165f19249` |
| Final evidence manifest | [manifest.json](data/artifacts/evidence/2026-06-04/0wp6gfn2/step_2/evb_7ee148a2c3d0487f/manifest.json) |
| Backend URL | `http://127.0.0.1:8000` |
| Frontend URL | `http://127.0.0.1:3000` |
| Pending HITL after completion | `0` |

Persisted result:

```json
{
  "page_title": "Download Python | Python.org",
  "url": "https://www.python.org/downloads/",
  "release_or_version_text": "Python 3.14.5",
  "primary_download_text": "Download Python install manager",
  "status": "completed",
  "evidence": "data/artifacts/evidence/2026-06-04/0wp6gfn2/step_2/evb_7ee148a2c3d0487f/manifest.json"
}
```

## 3. Controlled Contract

### Exact Accepted Goal

```text
Navigate to https://www.python.org/downloads/ and extract the page title, current visible Python version or release text, and primary download text. Do not click anything. Do not submit anything. Do not log in. Do not interact with irreversible external systems.
```

The contract is an immutable exact normalized string match in
[controlled_demo.py](src/aria/core/brain/controlled_demo.py). It requires the
single extracted domain `python.org`, exact HTTPS host `www.python.org`, exact
path `/downloads/`, and no credentials, port, query, or fragment.

Deterministic plan:

1. `web.navigate` to `https://www.python.org/downloads/`.
2. `web.extract` with mode `python_downloads_structured`.

Rejected by focused tests:

- altered host, path, or query
- appended click, submit, login, or apply instructions
- cross-contract substitution
- wrong final URL
- missing/invalid page title
- missing or non-version-like release text
- missing or non-Python-download primary text
- missing or invalid evidence manifest

### Contract and Schema Surface

| Surface | Purpose | Phase 66 behavior |
|---|---|---|
| [controlled_demo.py](src/aria/core/brain/controlled_demo.py) | Exact goal registry, deterministic plan, completion contract | Added exact downloads structured contract and fail-closed completion checks |
| [adapter.py](src/aria/adapters/browser/adapter.py) | Real BrowserAdapter execution | Added exact-URL-locked `python_downloads_structured` visible-text mode |
| [task_runtime.py](src/aria/api/task_runtime.py) | Bounded task result persistence | Existing bounded `demo_result` persistence verified; no runtime change needed |
| [task-control-panel.tsx](frontend/src/components/organisms/task-control-panel.tsx) | UI result rendering | Existing multiline `taskLastResponse` rendering verified; no source change needed |
| Evidence manifest v1 | Hash-addressed execution evidence | Final manifest and all before/after manifests verified |

No broad planner behavior, broad allowlist, policy weakening, general-purpose
selector extraction framework, QLoRA behavior, or self-improvement path was added.

## 4. Runtime Timeline

### Before-Fix Fail-Closed Run: `httaq4x4`

| Time (+03:30) | Event | Result |
|---|---|---|
| 23:12:39 | HITL request created | `risk_httaq4x4_web.navigate` |
| 23:13:56-23:13:57 | Manual UI approval submitted/received | Approved with `auto_approve=False`, `automation_mode=False` |
| 23:13:57 | Real BrowserAdapter navigation | Exact downloads URL reached |
| 23:14:36 | Real BrowserAdapter extraction | Returned `controlled_structured_extraction_incomplete` |
| 23:14:37 | Deterministic retry | Same safe failure |
| 23:14:54 | Brain terminal state | `failed` |

The real browser screenshot showed that the website structure/content had changed
relative to the initial assumption: the version was visible in body text while
the primary download label no longer contained a version. ARIA did not invent a
result and did not mark the task complete.

### Scoped Fix

The smallest safe fix:

- kept the exact URL lock and visible-element requirement
- kept the primary download field tied to a visible download button
- derived the version from visible `document.body.innerText`
- required the primary field to identify a Python download, but no longer required
  that label itself to contain a version
- preserved fail-closed behavior when any required structured field is missing

### Successful Run: `0wp6gfn2`

| Time (+03:30) | Plane/component | Event/result |
|---|---|---|
| 23:24:30 | UI/API | User submitted exact goal with explicit `generic` |
| 23:24:43-23:24:44 | Brain/Planner | Exact contract recognized; deterministic two-step plan created |
| 23:24:44 | Domain Policy | Broad policy logged default block; exact user-requested controlled path remained gated |
| 23:24:44-23:24:59 | ETAC/Executor/Hand | `web.navigate` routed to Hand and failed closed pending approval |
| 23:24:59 | HITL | `risk_0wp6gfn2_web.navigate` created |
| 23:26:46 | Human/UI | One manual approval submitted and received |
| 23:26:46 | Hand/BrowserAdapter | Real `web.navigate` executed against exact URL |
| 23:27:24-23:27:45 | Eye | Observation completed with `elements=0`; structured BrowserAdapter extraction did not depend on VLM element detection |
| 23:27:45 | Hand/BrowserAdapter | Real exact-mode `web.extract` returned all required visible fields |
| 23:27:45-23:27:46 | Evidence/Brain | Evidence bundle created and completion contract verified |
| 23:27:46 | Brain | Run completed |
| 23:27:47 | Memory lifecycle | Working memory cleared |
| 23:28 | UI/API | Persisted multiline result visibly rendered in Task View |

### Active Capability Classification

| Capability/plane | Runtime status | Advisory/disabled | Notes/evidence |
|---|---|---|---|
| UI/API/WebSocket | Active | - | Submitted exact task; persisted and rendered result |
| Brain core | Active | - | Recognized exact contract and enforced completion |
| Planner/Reasoner/Executor | Active deterministic path | Semantic policy lookup skipped | Two exact steps only |
| ETAC/FinalDecider | Active | - | Routed navigate/extract while preserving safety ordering |
| Domain Policy/Policy Wall | Active and fail-closed | Broad allowlist did not allow target | Default block remained visible; manual HITL gated navigation |
| HITL | Active manual | No auto-approval | One inspected UI approval |
| HandExecutor | Active real runtime | - | Executed both capabilities |
| BrowserAdapter | Active real runtime | General extraction disabled/outside scope | Exact URL-locked visible-text extraction |
| Eye | Active observation | VLM returned `elements=0` | Did not fabricate structured fields |
| Evidence | Active | - | Six before/after bundles verified |
| Memory | Working-memory lifecycle active | Semantic memory/policy lookup skipped | Working memory cleared after run |
| MCP | Managed time server connected | Not used by workflow | `server=time`, two tools |
| QLoRA/self-improvement | Disabled/outside scope | Not executed | UI queue state is not runtime use |

## 5. HITL Proof

The successful run remained fail-closed until the operator inspected and manually
approved the exact navigation:

```text
request_id=risk_0wp6gfn2_web.navigate
capability=web.navigate
url=https://www.python.org/downloads/
risk_level=medium
risk_factors=["no_prior_observation"]
valid_actions=["approve", "reject", "retry"]
```

Runtime proof in
[backend_after_fix.stdout.log](reports/structured_read_only_extraction_demo_20260604/backend_after_fix.stdout.log):

```text
HITL request initiated ... request_id=risk_0wp6gfn2_web.navigate
HITL response submitted action=approve task_id=0wp6gfn2
HITL response received action=approve request_id=risk_0wp6gfn2_web.navigate
Confirmation gate satisfied ... auto_approve=False automation_mode=False ... recent_human_approval=True
```

The HITL UI displayed the exact decision, medium risk, countdown, explanation,
and approve/reject/retry actions before the single manual approval.

## 6. Structured Extraction Proof

| Field | Source | Validation |
|---|---|---|
| `page_title` | Real Playwright page title | Non-empty and contains Python/download |
| `url` | Real BrowserAdapter current/final URL | Exact `https://www.python.org/downloads/` |
| `release_or_version_text` | Visible page body text | Matches Python 3.x-like pattern |
| `primary_download_text` | Visible primary download button | Non-empty Python download label |
| `status` | Brain completion contract | `completed` only after fields and evidence verified |
| `evidence` | Final evidence bundle | Manifest exists and verifies |

Real-browser visual proof:
[11-real-browser-python-downloads.png](output/playwright/structured_read_only_extraction_demo_20260604/11-real-browser-python-downloads.png).

Persisted payload proof:
[result_payload_compact.json](data/artifacts/evidence/2026-06-04/0wp6gfn2/step_2/evb_7ee148a2c3d0487f/result_payload_compact.json).

UI visibility proof:
[10-after-fix-final-ui-result.png](output/playwright/structured_read_only_extraction_demo_20260604/10-after-fix-final-ui-result.png).

## 7. Evidence Verification

`verify_evidence_bundle()` was run recursively over both the failed before-fix run
and successful after-fix run.

| Run | Stage | Manifest | Result |
|---|---|---|---|
| `httaq4x4` | Initial fail-closed navigation/HITL | [manifest.json](data/artifacts/evidence/2026-06-04/httaq4x4/step_1/evb_3bb64d031aad0b19/manifest.json) | `ok=True`, 4 checked |
| `httaq4x4` | Approved navigation | [manifest.json](data/artifacts/evidence/2026-06-04/httaq4x4/step_1/evb_b032e6ee53d09beb/manifest.json) | `ok=True`, 3 checked |
| `httaq4x4` | Failed structured extraction | [manifest.json](data/artifacts/evidence/2026-06-04/httaq4x4/step_2/evb_b37183694edf1474/manifest.json) | `ok=True`, 4 checked |
| `0wp6gfn2` | Initial fail-closed navigation/HITL | [manifest.json](data/artifacts/evidence/2026-06-04/0wp6gfn2/step_1/evb_62ab57d905553f06/manifest.json) | `ok=True`, 4 checked |
| `0wp6gfn2` | Approved navigation | [manifest.json](data/artifacts/evidence/2026-06-04/0wp6gfn2/step_1/evb_33565a6eb12ed0d0/manifest.json) | `ok=True`, 3 checked |
| `0wp6gfn2` | Successful structured extraction | [manifest.json](data/artifacts/evidence/2026-06-04/0wp6gfn2/step_2/evb_7ee148a2c3d0487f/manifest.json) | `ok=True`, 3 checked |

All six manifests had zero missing files and zero hash mismatches.

## 8. Safety / Bad Signature Scan

Structured critical scan:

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

A raw word scan matched only expected benign text:

- the user's explicit prohibitions containing `click`, `submit`, and `login`
- `HITL response submitted`
- broad Domain Policy `default=block`

No forbidden target action capability was executed. No forms were interacted with,
no target-site button was clicked, and no external state was changed.

## 9. Screenshots and Artifacts

### Before-Fix Proof

| Artifact | Purpose |
|---|---|
| [01-dashboard-before.png](output/playwright/structured_read_only_extraction_demo_20260604/01-dashboard-before.png) | Initial UI state |
| [02-ready-to-submit.png](output/playwright/structured_read_only_extraction_demo_20260604/02-ready-to-submit.png) | Exact Generic task ready |
| [03-dashboard-hitl-required.png](output/playwright/structured_read_only_extraction_demo_20260604/03-dashboard-hitl-required.png) | Fail-closed HITL banner |
| [04-hitl-manual-approval.png](output/playwright/structured_read_only_extraction_demo_20260604/04-hitl-manual-approval.png) | Manual approval UI |
| [backend_before_fix.stdout.log](reports/structured_read_only_extraction_demo_20260604/backend_before_fix.stdout.log) | Preserved failed-run runtime log |

### Successful After-Fix Proof

| Artifact | Purpose |
|---|---|
| [06-after-fix-ready-to-submit.png](output/playwright/structured_read_only_extraction_demo_20260604/06-after-fix-ready-to-submit.png) | Exact task ready after fix |
| [07-after-fix-hitl-required.png](output/playwright/structured_read_only_extraction_demo_20260604/07-after-fix-hitl-required.png) | Dashboard HITL requirement |
| [08-after-fix-manual-hitl-approval.png](output/playwright/structured_read_only_extraction_demo_20260604/08-after-fix-manual-hitl-approval.png) | Inspected manual decision |
| [10-after-fix-final-ui-result.png](output/playwright/structured_read_only_extraction_demo_20260604/10-after-fix-final-ui-result.png) | Visible final structured result |
| [11-real-browser-python-downloads.png](output/playwright/structured_read_only_extraction_demo_20260604/11-real-browser-python-downloads.png) | Real BrowserAdapter target view |
| [10-after-fix-final-ui-result-snapshot.md](output/playwright/structured_read_only_extraction_demo_20260604/10-after-fix-final-ui-result-snapshot.md) | Accessibility proof of visible result |
| [backend_after_fix.stdout.log](reports/structured_read_only_extraction_demo_20260604/backend_after_fix.stdout.log) | Successful runtime log |
| [backend_after_fix.stderr.log](reports/structured_read_only_extraction_demo_20260604/backend_after_fix.stderr.log) | Backend startup/deprecation output |
| [frontend.stdout.log](reports/structured_read_only_extraction_demo_20260604/frontend.stdout.log) | Frontend startup/routes |
| [frontend.stderr.log](reports/structured_read_only_extraction_demo_20260604/frontend.stderr.log) | Frontend warning |

## 10. Tests and Commands

### Verification Results

| Command/slice | Result |
|---|---|
| Affected Python `py_compile` | PASS |
| Initial focused controlled-demo tests | `12 passed` |
| Initial BrowserAdapter tests | `57 passed` |
| Initial task-runtime tests | `8 passed` |
| Final combined focused Brain/BrowserAdapter/API slice | `77 passed` |
| Brain/API/domain/ETAC/SafetyGate slice | `63 passed` |
| Frontend `npm run test` | `20` Node + `3` Vitest passed |
| Frontend `npm run lint` | PASS |
| Controlled-demo source Ruff | PASS |
| Scoped `git diff --check` | PASS; only line-ending warnings |
| Final preflight | `9 PASS`, `1 WARN`, `0 FAIL` |
| Docker Redis/Qdrant/Redpanda | Healthy |
| Backend `/health/ready` | `healthy`; memory check `unknown` because tracemalloc disabled |
| Final evidence verification | Six manifests PASS |
| Final critical-signature scan | Zero matches |

The first combined focused run after the fix had one test-only escaping failure; it
was corrected and rerun to `77 passed`. A broad Ruff check over the existing large
BrowserAdapter and test files reported `274` pre-existing repository lint findings.
The affected controlled-demo module remained Ruff-clean. No broad formatting or
unrelated lint cleanup was performed.

No full expensive repository suite or production frontend build was run because
the change was limited to one exact controlled contract and its focused tests.

### Reproducible Core Commands

All commands were run from `D:\Projects\ARIA` unless noted.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo\run_controlled_live_demo_preflight.ps1
docker compose ps

.\.venv\Scripts\python.exe -m py_compile src\aria\adapters\browser\adapter.py src\aria\core\brain\controlled_demo.py tests\unit\adapters\test_browser_adapter.py tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py
.\.venv\Scripts\python.exe -m pytest tests\unit\adapters\test_browser_adapter.py tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py -q
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py tests\unit\core\test_etac.py tests\unit\test_safety_gate.py -q
.\.venv\Scripts\ruff.exe check src\aria\core\brain\controlled_demo.py

Set-Location D:\Projects\ARIA\frontend
npm run test
npm run lint

Set-Location D:\Projects\ARIA
.\.venv\Scripts\python.exe -u -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
Invoke-RestMethod http://127.0.0.1:8000/api/hitl/latest_pending
Invoke-RestMethod http://127.0.0.1:8000/api/tasks/0wp6gfn2
Invoke-RestMethod http://127.0.0.1:8000/api/hitl/pending_count
```

The live operator used Playwright against `http://127.0.0.1:3000` to select
`Generic`, fill the exact goal, start the task, inspect HITL, manually approve the
single exact navigation, open Task View, and capture screenshots/snapshots. Those
UI operator actions did not interact with controls on Python.org.

## 11. Warnings and Risks

### Acceptable for This Controlled Demo

- The before-fix run failed closed and required one scoped correction; both states
  are preserved and verified.
- Eye/VLM observation returned `elements=0`. The exact BrowserAdapter contract still
  safely extracted visible text and did not depend on VLM element detection.
- Python.org is not in the broad domain allowlist. Broad Domain Policy logged
  `default=block`; the exact explicit controlled goal remained gated by manual HITL.
- Semantic policy lookup was skipped for the exact deterministic contract.
- Managed time MCP connected but was not used by this workflow.
- Evidence records local trust scoring skipped and redaction not applied; no private
  data or credentials were involved.
- Backend readiness reported memory `unknown` because tracemalloc is disabled.
- The UI displays the multiline structured result, but completed-task history and
  metrics remain partial.

### Must Fix Before Public Beta

- Remove inherited `NODE_TLS_REJECT_UNAUTHORIZED=0`.
- Update the preflight script's stale example.com operator instructions and
  authoritative-evidence pointer; Phase 66 evidence was independently verified.
- Resolve the Next.js dev `allowedDevOrigins` warning.
- Update the deprecated WebSocket legacy handler.
- Harmonize broad Domain Policy with exact controlled user-requested domains.
- Improve Eye reliability and explain why the visible page produced `elements=0`.
- Embed stable screenshot references directly in evidence bundles.
- Establish a clean scoped lint baseline for BrowserAdapter and its tests.

### Must Fix Before Broad ARIA Vision Claims

- General web extraction remains intentionally unavailable.
- Clicking, forms, login, job apply, irreversible actions, arbitrary websites,
  broad autonomy, QLoRA runtime adaptation, self-improvement, and closed-loop
  Teacher/Judge behavior remain unverified and outside this checkpoint.
- Any richer target requires a new exact contract, focused adversarial tests, manual
  HITL proof, fresh live execution, and independently verified evidence.

### Risk and Rollback

Top risk: Python.org can change visible labels or structure. The contract fails
closed if required fields disappear or the exact URL changes.

Rollback: revert the Phase 66 additions in
[controlled_demo.py](src/aria/core/brain/controlled_demo.py),
[adapter.py](src/aria/adapters/browser/adapter.py), and the focused tests. No
database migration, external write, policy expansion, or irreversible external
operation occurred.

## 12. Next Recommendation

### `Ready for Richer Private Demo`

The exact structured Python.org downloads workflow is now suitable for a bounded
private technical presentation. The next demo should remain read-only and receive
its own exact contract and fresh verification. Do not present Phase 66 as evidence
of general web extraction or broader autonomy.

Checkpoint `[66] Structured Read-Only Extraction Demo` is recorded in
[Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md).
