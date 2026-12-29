# HITL Approval Guide

Manual HITL approval is the safety boundary for this run. Approve only the
specific post-resume request described here.

## Approve Only This

Approve when all are true:

- The request appears after `/api/tasks/{task_id}/resume`.
- Capability is `web.navigate`.
- URL is exactly `https://www.python.org/downloads/`.
- Task/run ID matches the current script output.
- The script asks you to type:

```text
APPROVE <request_id>
```

Safe example:

```text
Task: 12345678-1234-1234-1234-123456789abc
Request: risk_12345678-1234-1234-1234-123456789abc_web.navigate
Type exactly: APPROVE risk_12345678-1234-1234-1234-123456789abc_web.navigate
```

Only type the exact phrase if the request URL is
`https://www.python.org/downloads/`.

## Do Not Approve

Abort if any of these are true:

- The prompt appears before `/resume`.
- Capability is anything other than `web.navigate`.
- URL is not exactly `https://www.python.org/downloads/`.
- The action mentions click, fill, submit, login, credentials, job apply, upload,
  QLoRA, self-improvement, bypass, or captcha.
- Task/run ID does not match the current script output.
- The approval phrase differs from the request ID shown.

Unsafe examples:

```text
capability=web.click
capability=web.submit
url=https://example.com
url=https://www.python.org/downloads/?unknown=...
job_apply
automation_mode=True
auto_approve=True
```

## Why Pre-Resume Approval Is Invalid

Phase 71 proved that approving before the recovered graph resumes is not a valid
success path. The recovered graph may reissue HITL after `/resume`. Only the
live post-resume HITL prompt counts.

Correct order:

```text
pre-restart HITL observed -> restart -> /resume -> post-resume HITL -> manual approval
```

Anything else is not a passing restart-resume proof.
