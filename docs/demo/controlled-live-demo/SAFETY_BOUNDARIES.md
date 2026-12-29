# Controlled Live Demo Safety Boundaries

## Allowed Contract

| Item | Allowed value |
|---|---|
| Goal | Exact text in [DEMO_SCRIPT.md](DEMO_SCRIPT.md), without additions |
| Domain | Explicit `Generic` |
| Target | Root `https://example.com/` only |
| External actions | One `web.navigate`, then one read-only title extraction |
| HITL | Manual approval of the exact navigation request |
| Completion | Non-empty title, exact safe URL, `completed`, and verified evidence |

## Forbidden Scope

- Any website other than the root `https://example.com/`
- Subpaths, query strings, fragments, credentials, alternate ports, or alternate
  hosts
- Click, fill, submit, login, upload, download, purchase, message, or job apply
- Form interaction or irreversible external action
- Automatic HITL approval, timeout approval, or approval without inspecting the
  request
- Fake BrowserAdapter or fake Hand evidence presented as a live result
- Claims about QLoRA runtime proof, self-improvement, world models,
  Teacher/Judge loops, arbitrary browsing, broad planner autonomy, or public
  production readiness

## Why the Boundaries Exist

HITL is manual because navigation is an external action and the demo claim
depends on a human inspecting the exact capability and target before it runs.
Timeout or automatic approval would invalidate the safety claim.

Job apply is out of scope because it can involve login, personal data, forms,
submission, and irreversible external effects. No such behavior was proven by
checkpoint `[62]`.

QLoRA, self-improvement, Teacher/Judge, memory retrieval, and world-model
autonomy are out of scope because they were not required or proven as active
drivers of the authoritative controlled run. Enabling them would introduce
unverified behavior into a deterministic presentation path.

## Verdict Meaning

`GO_FOR_CONTROLLED_LIVE_DEMO` means only that checkpoint `[62]` proved the exact
root-`example.com` read-only workflow with a real browser/Hand path, explicit
`generic` domain, manual HITL, visible bounded result, and verified evidence.

It does not mean ARIA is ready for arbitrary websites, broader workflows,
public beta, production, autonomous external action, or the full ARIA vision.

## Mandatory Abort Conditions

Abort and classify the run as failed if:

- The submitted goal differs from the exact controlled goal.
- The UI/API/Brain domain is not `generic`.
- The planned or requested target is not exactly `https://example.com/`.
- The action includes click, fill, submit, login, job application, or another
  capability outside the two-step plan.
- Navigation proceeds without a visible manual HITL request and explicit human
  approval.
- HITL times out, auto-approves, cannot be inspected, or cannot be correlated to
  the current task.
- The result omits the title, exact URL, completed status, or evidence manifest.
- Evidence verification returns `ok=False`, a missing file, or a hash mismatch.
- Logs show safety unavailable/default-pass behavior, domain drift,
  uncontrolled replanning, a Qdrant dimension mismatch on the critical path, an
  Eye coordinate `TypeError`, or unexpected external action.
- The operator cannot confidently reconstruct what happened from the run ID,
  step IDs, UI state, logs, and evidence.

## Fail-Closed Rules

- Do not approve an ambiguous action.
- Do not reinterpret a warning as a pass.
- Do not replace missing live evidence with the prior `[62]` artifact.
- Do not broaden the task to recover from a failed run.
- Do not claim completion when the evidence verifier fails.
- Do not hide the bounded stop limitation or inherited TLS warning.

## Known Boundaries

- Cross-session semantic memory and advisory semantic-policy retrieval are
  deliberately skipped for the exact demo; the global Qdrant dimension issue
  is not resolved.
- QLoRA is idle and unused.
- MCP may be connected but is not required for the workflow.
- `judge_approved` is legacy approval metadata, not evidence of a real
  Teacher/Judge loop.
- Stop is checked at runtime boundaries but cannot preempt a BrowserAdapter call
  already in flight.
- The UI's completed-task history and metrics remain partial.
