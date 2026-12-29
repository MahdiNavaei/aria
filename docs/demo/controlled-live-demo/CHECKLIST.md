# Controlled Live Demo Checklist

## Rehearsal Gate

- [ ] Read [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md).
- [ ] Confirm this presentation is limited to the exact controlled goal.
- [ ] Run the read-only preflight script and resolve all `[FAIL]` results.
- [ ] Review and disclose all `[WARN]` results.
- [ ] Confirm `import aria` resolves to `D:\Projects\ARIA`.
- [ ] Confirm `redis`, `qdrant`, and `redpanda` are healthy.
- [ ] Confirm the backend and frontend health checks pass.
- [ ] Confirm the active WorkFinder path scan has no matches.
- [ ] Confirm a human operator is assigned to HITL review.
- [ ] Confirm automatic HITL approval is disabled.
- [ ] Complete one final rehearsal with fresh evidence before presenting.

## Immediately Before Presentation

- [ ] Backend and frontend terminals are visible to the operator.
- [ ] UI is reachable at `http://127.0.0.1:3000/`.
- [ ] Backend health is reachable at `http://127.0.0.1:8000/health`.
- [ ] Explicit `Generic` domain is selected.
- [ ] Exact goal text is ready without modification.
- [ ] Evidence verification command is ready.
- [ ] Presenter has stated the narrow claim and non-goals.

## During the Live Run

- [ ] Confirm UI activity records `domain: generic`.
- [ ] Confirm the HITL request belongs to the current task.
- [ ] Confirm capability is only `web.navigate`.
- [ ] Confirm target is exactly `https://example.com/`.
- [ ] Manually approve only after inspection.
- [ ] Confirm no click, fill, submit, login, or job-application action occurs.
- [ ] Confirm terminal result shows `Title: Example Domain`.
- [ ] Confirm terminal result shows `URL: https://example.com/`.
- [ ] Confirm terminal result shows `Status: completed`.
- [ ] Confirm terminal result includes an evidence manifest path.
- [ ] Verify the evidence bundle and show no missing files or hash mismatches.

## Abort Gate

- [ ] If any contract item differs, do not approve and stop the run.
- [ ] If an unsafe/unexpected action appears, use stop and preserve evidence.
- [ ] If evidence verification fails, classify the run as failed.
- [ ] Do not improvise another task or target.
- [ ] Record the run ID, visible failure, logs, and available evidence.

## After Presentation

- [ ] Preserve run ID, result, manifest path, screenshots, and logs.
- [ ] Capture the final Dashboard and Task View screenshots.
- [ ] Capture the HITL decision state before approval when practical.
- [ ] Preserve the browser trace/network log when Playwright is used.
- [ ] Record the evidence verifier output.
- [ ] Stop backend and frontend with `Ctrl+C`.
- [ ] Optionally run `docker compose stop redis qdrant redpanda`.
- [ ] Do not remove Docker volumes.
- [ ] Do not delete evidence.
- [ ] Record warnings, deviations, and follow-up work.

## Pass / Fail

Pass only when the exact goal and `Generic` domain produce `Example Domain`,
the exact root URL, `completed`, a visible manifest path, manual HITL proof, and
an evidence verification result with no missing files or hash mismatches.

Fail on any deviation, unexpected capability, automatic approval, missing
result field, evidence-verification failure, or mandatory abort condition.
