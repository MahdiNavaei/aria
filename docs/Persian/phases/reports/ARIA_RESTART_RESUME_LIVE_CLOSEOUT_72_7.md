# ARIA Phase 72.7 Live Restart-Resume Closeout

Timestamp: `2026-06-06T04:19:37.9601542+03:30`

Verdict: `PHASE72_LIVE_BASELINE_LOCKED`

## Executive Summary

Phase 72.7 registers the human-operator restart-resume run as the locked Phase 72 live baseline. This closeout is based only on offline inspection of the provided run artifacts; no live harness, backend restart, Redis restart, browser automation, or HITL approval was executed during this closeout.

The inspected artifacts show a completed read-only restart-resume task for the locked target `https://www.python.org/downloads/` under the `Generic` domain. The offline verifier reported `ok: true`, `errors: []`, and `warnings: []`. The evidence bundle manifest exists and hash validation succeeded for all manifest-listed artifacts.

Frontend/dashboard visibility is not claimed as live-proven in this closeout because the supplied context states the frontend was not reachable during preflight. Dashboard metrics are supported by the backend artifact [`dashboard_metrics.json`](output/phase72/restart_resume_regression_14050316_041020/dashboard_metrics.json), not by a verified browser screenshot.

## Controlled Contract

| Field | Value |
| --- | --- |
| Domain | `Generic` |
| Target URL | `https://www.python.org/downloads/` |
| Action type | Read-only extraction |
| Manual HITL | Required after resume |
| External mutation | Forbidden |
| QLoRA/self-improvement | Disabled / out of scope |
| Forbidden actions | click, fill, submit, login, apply, payment, bypass |
| Closeout mode | Offline evidence registration only |

## Run Baseline

| Item | Value |
| --- | --- |
| Task ID / Run ID | `eb9cd3c8-ab49-4dfb-acbd-4172664196a5` |
| Run root | [`output/phase72/restart_resume_regression_14050316_041020`](output/phase72/restart_resume_regression_14050316_041020) |
| Evidence manifest | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Offline verifier output | [`offline_verification.json`](output/phase72/restart_resume_regression_14050316_041020/offline_verification.json) |
| Summary artifact | [`summary.json`](output/phase72/restart_resume_regression_14050316_041020/summary.json) |
| Timeline artifact | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| Task final state | [`task_final_state.json`](output/phase72/restart_resume_regression_14050316_041020/task_final_state.json) |
| Task history | [`task_history.json`](output/phase72/restart_resume_regression_14050316_041020/task_history.json) |
| Dashboard metrics artifact | [`dashboard_metrics.json`](output/phase72/restart_resume_regression_14050316_041020/dashboard_metrics.json) |
| Backend logs | [`backend_stdout.log`](output/phase72/restart_resume_regression_14050316_041020/backend_stdout.log), [`backend_stderr.log`](output/phase72/restart_resume_regression_14050316_041020/backend_stderr.log) |

## Timeline Proof

| Event | Timestamp UTC | Evidence |
| --- | --- | --- |
| Preflight started | `2026-06-06T00:40:20.1430499Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| Backend healthy | `2026-06-06T00:40:21.1772721Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| Task submitted | `2026-06-06T00:40:21.6512688Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| HITL pending before restart | `2026-06-06T00:40:27.9610574Z` | [`hitl_pending_before_restart.json`](output/phase72/restart_resume_regression_14050316_041020/hitl_pending_before_restart.json) |
| Backend listener stopped | `2026-06-06T00:40:29.8754292Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| Backend listener started | `2026-06-06T00:40:31.8886084Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json) |
| Backend and Redis restarted | `2026-06-06T00:40:43.9756373Z` | [`timeline.json`](output/phase72/restart_resume_regression_14050316_041020/timeline.json), [`redis_ping_after_restart.log`](output/phase72/restart_resume_regression_14050316_041020/redis_ping_after_restart.log) |
| Resume API called | `2026-06-06T00:40:45.9850005Z` | [`resume_response.json`](output/phase72/restart_resume_regression_14050316_041020/resume_response.json) |
| HITL pending after resume | `2026-06-06T00:40:46.0577807Z` | [`hitl_pending_after_resume.json`](output/phase72/restart_resume_regression_14050316_041020/hitl_pending_after_resume.json) |
| Manual HITL approved after resume | `2026-06-06T00:41:01.8478563Z` | [`hitl_approval_after_resume.json`](output/phase72/restart_resume_regression_14050316_041020/hitl_approval_after_resume.json), [`backend_stdout.log`](output/phase72/restart_resume_regression_14050316_041020/backend_stdout.log) |
| Task completed | `2026-06-06T00:41:42.5136663Z` | [`task_final_state.json`](output/phase72/restart_resume_regression_14050316_041020/task_final_state.json) |
| Structured result verified | `2026-06-06T00:41:42.5853717Z` | [`phase72_validation.json`](output/phase72/restart_resume_regression_14050316_041020/phase72_validation.json) |
| Evidence verified | `2026-06-06T00:41:43.4098147Z` | [`phase72_validation.json`](output/phase72/restart_resume_regression_14050316_041020/phase72_validation.json) |

## Structured Result

The completed task history and final state contain these visible extracted fields:

| Field | Value |
| --- | --- |
| `page_title` | `Download Python | Python.org` |
| `url` / `current_url` | `https://www.python.org/downloads/` |
| `page_header` | `Download the latest version for Windows` |
| `release_or_version_text` | `Python 3.14.5` |
| `primary_download_text` | `Download Python install manager` |
| `release_date` | `May 10, 2026` |
| `standalone_installer_text` | `Or get the standalone installer for Python 3.14.5` |
| `alternate_os_links_text` | `Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other` |
| `testing_release_links_text` | `Want to help test development versions of Python 3.15? Pre-releases, Docker images` |
| `release_notes_label` | `Release notes` |

## Evidence Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Offline verifier | `ok: true`, `errors: []`, `warnings: []` | [`offline_verification.json`](output/phase72/restart_resume_regression_14050316_041020/offline_verification.json) |
| Evidence bundle hash validation | `ok: true`, `checked_count: 3`, no missing files, no hash mismatches | [`phase72_validation.json`](output/phase72/restart_resume_regression_14050316_041020/phase72_validation.json) |
| Manifest exists | Confirmed | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Manifest schema | `learning_plane.evidence_bundle.manifest.v1` | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Evidence bundle id | `evb_f149ae07c868624a` | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Artifact hashes | `evidence_pack.json`, `observation_summary.json`, `result_payload_compact.json` | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |

## HITL Proof

The timeline and HITL artifacts show a post-resume HITL gate:

- Request id: `risk_eb9cd3c8-ab49-4dfb-acbd-4172664196a5_web.navigate`
- HITL pending after resume: `2026-06-06T00:40:46.0577807Z`
- Approval after resume: `2026-06-06T00:41:01.8478563Z`
- Approval artifact: `status: accepted`, `action: approve`
- Backend log confirms: `HITL response submitted action=approve` and `HITL response received action=approve`
- Backend log confirms manual mode context: `auto_approve=False automation_mode=False ... recent_human_approval=True`

## Safety Review

| Safety Item | Result |
| --- | --- |
| Wrong domain rejected by verifier | Phase 72.5 verifier strictness covers this; offline run checks passed |
| Wrong URL rejected by verifier | Phase 72.5 verifier strictness covers this; offline run checks passed |
| Structured safety scan | `ok: true`, `findings: []` |
| Forbidden action execution | No execution evidence found in structured validation |
| QLoRA/self-improvement | No evidence of runtime use in this run |
| Manual HITL bypass | Backend log records `auto_approve=False automation_mode=False` |

Notes:

- A raw substring scan finds words such as `click`, `submit`, `login`, and `apply` inside the controlled goal's prohibitions, and finds `applying default` in policy logs. These are not evidence of executed forbidden actions.
- Backend logs include debug warnings such as `Event context not initialized` for telemetry/event emission. The task still completed, evidence validation passed, and the offline verifier reported no warnings. Treat this as a residual observability limitation, not a failed safety gate.
- The supplied context says frontend was not reachable during preflight. This closeout does not claim browser-reload UI proof or dashboard screenshot proof.

## What Was Proven

- Restart-resume sequence was captured in timeline order.
- Backend and Redis restart were recorded by the run artifacts.
- `/api/tasks/{task_id}/resume` returned `resume_started`.
- Manual post-resume HITL approval was recorded.
- The task reached `completed`.
- Real extraction produced structured visible fields from `https://www.python.org/downloads/`.
- Backend task history contains the completed structured result.
- Evidence manifest exists and hash validation passed.
- Offline verifier accepted the complete run with no errors or warnings.

## What Was Not Proven

- Frontend Task View after browser reload was not independently proven in this closeout.
- Dashboard screenshot visibility was not independently proven in this closeout.
- This closeout did not run a new live regression.
- This closeout did not approve HITL or simulate an operator.
- This closeout did not validate full production readiness beyond the locked Phase 72 controlled-demo contract.

## Preservation Requirements

Preserve the following as the Phase 72 locked baseline:

- [`output/phase72/restart_resume_regression_14050316_041020`](output/phase72/restart_resume_regression_14050316_041020)
- [`data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a)
- [`docs/demo/restart-resume-human-operator/PHASE72_BASELINE.md`](docs/demo/restart-resume-human-operator/PHASE72_BASELINE.md)

## Exit Criteria

| Exit Criterion | Status |
| --- | --- |
| Evidence inspected | Passed |
| Closeout report created | Passed |
| Baseline registry updated | Passed |
| Ledger checkpoint appended | Passed |
| Offline verifier ok | Passed |
| Evidence manifest exists | Passed |
| Evidence hashes validated | Passed |
| Safety scan clean | Passed |
| Frontend/dashboard live visibility | Not claimed |

Final exit status: `PHASE72_LIVE_BASELINE_LOCKED`.
