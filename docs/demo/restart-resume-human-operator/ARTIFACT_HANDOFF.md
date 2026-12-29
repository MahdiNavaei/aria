# Artifact Handoff

After the human-operated run finishes, send the full artifact directory path to
the reviewer.

The directory should look like:

```text
output/phase72/restart_resume_regression_<timestamp>/
```

## Required Handoff Items

Send:

- artifact directory path;
- final run/task ID;
- evidence manifest path;
- `summary.json`;
- `timeline.json`;
- `task_created.json`;
- `hitl_pending_before_restart.json`;
- `resume_response.json`;
- `hitl_pending_after_resume.json`;
- `hitl_approval_after_resume.json`;
- `task_final_state.json`;
- `task_history.json`;
- `dashboard_metrics.json`;
- `phase72_validation.json`;
- backend stdout/stderr logs in the artifact directory;
- `redis_ping_after_restart.log`;
- optional Task View screenshot;
- optional dashboard screenshot.

## Minimum Passing Evidence

The run can be verified only if:

- final status is `completed`;
- `summary.json` includes a task ID and evidence manifest path;
- `timeline.json` includes the full restart-resume sequence;
- `hitl_approval_after_resume.json` has `status=accepted`;
- `task_final_state.json` contains all required structured fields;
- `task_history.json` contains the completed run;
- `dashboard_metrics.json` shows nonzero tasks and HITL rate;
- `phase72_validation.json` shows evidence, ordering, result, and safety checks passed.

## What Not To Send

Do not send secrets, tokens, credentials, browser cookies, or unrelated logs.
If a file contains secrets, stop and ask for review before sharing it.
