# Verify After Run

This page is for Codex or a human reviewer after the operator returns an
artifact directory.

## Offline Verifier

Run from `D:\Projects\ARIA`:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe .\scripts\demo\verify_restart_resume_artifacts.py `
  output\phase72\restart_resume_regression_<timestamp> `
  --repo-root d:\Projects\ARIA `
  --json-out output\phase72\restart_resume_regression_<timestamp>\offline_verification.json
```

The verifier does not require backend or frontend if artifacts are present.

## Manual Review Checklist

- [ ] Run ID exists.
- [ ] `summary.json` exists.
- [ ] `timeline.json` exists.
- [ ] Timeline includes:
  - `task_submitted`
  - `pending_hitl_before_restart`
  - `backend_redis_restarted`
  - `resume_started`
  - `pending_hitl_after_resume`
  - `hitl_approved_after_resume`
  - `terminal_completed`
  - `structured_result_verified`
  - `evidence_verified`
- [ ] Post-resume HITL was manually approved.
- [ ] HITL capability is `web.navigate`.
- [ ] HITL URL is exactly `https://www.python.org/downloads/`.
- [ ] Structured fields are present:
  - `page_title`
  - `url`
  - `page_header`
  - `release_or_version_text`
  - `primary_download_text`
  - `release_date`
  - `standalone_installer_text`
  - `alternate_os_links_text`
  - `testing_release_links_text`
  - `release_notes_label`
- [ ] Evidence manifest exists.
- [ ] Evidence hashes verify.
- [ ] Task history contains the completed run.
- [ ] Metrics include task and HITL intervention.
- [ ] Forbidden signature scan is clean.
- [ ] No click/fill/submit/login/apply/QLoRA/self-improvement/bypass occurred.

## Verdict Mapping

- All checks pass: `RESTART_RESUME_INTERACTIVE_LIVE_PASSED`.
- Evidence hash failure: `NO-GO_EVIDENCE`.
- Missing or incomplete timeline: `NO-GO_HITL_ORDERING`.
- Missing completed task/history/metrics: `NO-GO_HISTORY_METRICS`.
- Forbidden signatures: `NO-GO_SAFETY_SCAN`.
