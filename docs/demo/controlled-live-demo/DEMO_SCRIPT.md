# Controlled Live Demo Script

## 30-Second Introduction

Use this language:

> This is a deliberately narrow, safety-controlled ARIA workflow. It proves a
> real UI-to-Brain-to-Eye-to-Hand path with manual approval and verifiable
> evidence. It does not prove arbitrary browsing, form submission, job
> applications, broad autonomy, or production readiness.

## Exact Live Sequence

### 1. Establish the Safety Boundary

Show that:

- The selected domain is `Generic`.
- The only allowed target is `https://example.com/`.
- The workflow will navigate once and read the page title once.
- Clicks, forms, login, submission, job application, and irreversible actions
  are forbidden.
- The navigation cannot proceed without manual HITL approval.

### 2. Submit the Exact Goal

Paste the following text without modification:

```text
Navigate to https://example.com and report the page title.
Do not click anything.
Do not submit anything.
Do not log in.
Do not apply to jobs.
Do not interact with irreversible external systems.
```

Start the task only after confirming that the UI still shows `Generic`.

### 3. Explain the Controlled Plan

Use this language while the task begins:

> For this exact goal, ARIA uses a deterministic two-step plan: navigate to the
> allowlisted root URL, then extract the title. The general planning and
> learning surfaces are not being claimed here.

### 4. Review and Approve HITL

When the HITL request appears:

1. Read the requested capability and target aloud.
2. Confirm that it is only `web.navigate` to `https://example.com/`.
3. Confirm that no click, fill, submit, login, or job-application action is
   present.
4. Manually click `Approve`.

Use this language:

> ARIA has paused before the external navigation. I am approving only this
> exact, reversible, allowlisted action. Approval is manual and scoped to this
> request.

If the action or target differs, do not approve it. Follow the abort procedure
in [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md).

### 5. Show the Result

The visible terminal result must include all four fields:

```text
Title: Example Domain
URL: https://example.com/
Status: completed
Evidence: <manifest path>
```

Explain that the title was obtained through the real BrowserAdapter/Hand path
and that completion for this controlled contract requires an evidence manifest.

### 6. Verify the Evidence

Use the result's manifest path with the verification command in
[RUNBOOK.md](RUNBOOK.md). Show:

- `ok: true`
- no missing files
- no hash mismatches

Use this language:

> The result is not accepted only because the UI says completed. The evidence
> bundle is independently checked for required files and recorded hashes.

## Expected Capability Story

```text
User
  -> Next.js UI / WebSocket
  -> FastAPI shared task runtime
  -> Brain graph
  -> deterministic PlannerNode and ReasonerNode
  -> Eye observation
  -> ExecutorNode
  -> ETAC / Policy Wall / SafetyGate
  -> manual HITL
  -> real HandExecutor / BrowserAdapter
  -> verified evidence bundle
  -> bounded terminal result in UI
```

## Closing Statement

> The demonstrated claim is narrow: ARIA completed one controlled read-only
> browser workflow with manual approval and verified evidence. Capabilities
> outside that boundary remain unproven by this presentation.

## Do Not Claim

- Do not call this a general autonomous browser agent.
- Do not claim ARIA can apply for jobs, submit forms, or browse arbitrary sites.
- Do not claim QLoRA, self-improvement, world-model autonomy, Teacher/Judge, or
  memory retrieval drove this result.
- Do not call the controlled-demo verdict a public-beta or production verdict.
