# ARIA --- QA Phase 4: HITL Safety, Timeout & UX Clarity (STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:07:05

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY HITL safety audit, Codex MUST:

1.  Navigate to:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Recursively read ALL folders and ALL reports.
3.  Read ALL reports in the project root.
4.  Read all QA outputs under:

```{=html}
<!-- -->
```
    docs/persian/QA/

5.  Specifically re-check historical issues found in:

-   Missing SESSION_ENDED payload
-   Working memory cleared ordering bug
-   UI reset before response display
-   HITL timeout not enforced in backend
-   Approval buttons non-functional
-   Resume-after-approval lifecycle flaw
-   Ghost pending decisions
-   Silent expiration
-   Low-confidence explanation ambiguity
-   Planner low_confidence over-trigger
-   Risk-level misclassification

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-04-context-understanding.md

🚫 DO NOT begin HITL audit before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 4 OBJECTIVE

Formally guarantee that HITL (Human-In-The-Loop):

-   Is safe
-   Is deterministic
-   Cannot silently fail
-   Cannot get stuck
-   Cannot bypass approval logic
-   Cannot expire without resolution
-   Cannot mislead user
-   Cannot corrupt lifecycle
-   Cannot resume incorrectly
-   Cannot produce unclear decisions

This phase MUST:

1.  Detect every HITL flaw
2.  Fix every flaw
3.  Add regression tests
4.  Improve UX clarity
5.  Formalize risk model

No unsafe or ambiguous decision state may remain.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Every section must produce its own file. Every flaw must include
reproducible steps. Every fix must include before/after validation.

------------------------------------------------------------------------

# 🔹 SECTION 1 --- Backend Timeout Enforcement Verification

Verify:

-   Timeout enforced in backend (not UI-only)
-   Expired decisions auto-transition state
-   Expiry emits correct WS event
-   Expiry triggers SESSION_ENDED
-   No permanent pending state
-   No orphan decision object
-   No silent expiration

Simulate:

-   Timeout expiration without user interaction
-   Timeout while browser disconnected
-   Timeout during backend restart

Generate:

    docs/persian/QA/report/phase-04-timeout-enforcement.md

------------------------------------------------------------------------

# 🔹 SECTION 2 --- Auto-Expire Policy Validation

Verify:

-   Risk-based expiration logic
-   Medium risk → correct resolution behavior
-   High risk → safe fail behavior
-   Low risk → safe auto-approve policy (if exists)
-   No auto-approve for unsafe action

Generate:

    docs/persian/QA/report/phase-04-auto-expire-policy.md

Include:

-   Risk-level mapping table
-   Expiry resolution table
-   Policy validation results

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Approval Resume Correctness

Verify:

-   Approval resumes graph execution
-   Approval does NOT prematurely emit SESSION_ENDED
-   Resume re-enters correct node
-   Working memory preserved correctly
-   No double emit
-   No ghost run

Simulate:

-   Approve immediately
-   Approve at last second before timeout
-   Approve while WS reconnecting
-   Double-click approve

Generate:

    docs/persian/QA/report/phase-04-approval-resume.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Reject Termination Correctness

Verify:

-   Reject transitions to terminal state
-   Reject emits SESSION_ENDED
-   Reject does NOT resume execution
-   Reject logs correct reason
-   Reject cannot be bypassed

Simulate:

-   Reject immediately
-   Reject after timeout threshold
-   Reject while backend restarting

Generate:

    docs/persian/QA/report/phase-04-reject-termination.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Risk-Level Correctness Audit

Verify:

-   Planner risk classification accuracy
-   No over-trigger of low_confidence
-   No misclassification of destructive actions
-   Risk escalation logic correct
-   Risk thresholds documented

Generate:

    docs/persian/QA/report/phase-04-risk-level-audit.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Explanation Clarity & UX Validation

Verify:

-   LLM generates human-readable explanation
-   Explanation includes:
    -   What action will occur
    -   Why approval is required
    -   What happens if approved
    -   What happens if rejected
-   Action summary clear and specific
-   No internal jargon (e.g., "planner low confidence")

Perform UI validation via Playwright:

-   Ensure explanation visible
-   Ensure action summary visible
-   Ensure timeout countdown visible
-   Ensure risk level visible

Generate:

    docs/persian/QA/report/phase-04-ux-clarity.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Decision Logging to Kafka

Verify:

-   Decision creation logged
-   Approval logged
-   Rejection logged
-   Expiry logged
-   Resume logged
-   No duplicate Kafka events
-   No missing audit trail

Generate:

    docs/persian/QA/report/phase-04-decision-logging.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- UX Redesign Suggestion

Codex MUST propose:

-   Improved HITL modal structure
-   Risk color coding
-   Clear action summary format
-   Improved approval confirmation
-   Clear expiration messaging
-   Explicit destructive action warnings

Create:

    docs/persian/QA/report/phase-04-ux-redesign.md

Include:

-   Before/after mock structure
-   Justification
-   Risk mitigation improvement

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Risk Escalation Matrix

Create formal matrix:

  -------------------------------------------------------------------------
  Action    Risk     Requires   Auto Expire     Escalation    Final
  Type      Level    HITL       Policy          Path          Resolution
  --------- -------- ---------- --------------- ------------- -------------

  -------------------------------------------------------------------------

Include:

-   File creation
-   File deletion
-   External web automation
-   System command execution
-   Sensitive data access

Generate:

    docs/persian/QA/report/phase-04-risk-escalation-matrix.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- Mandatory Fixes

Codex MUST:

-   Fix backend timeout enforcement
-   Fix resume-after-approval logic
-   Fix reject termination path
-   Remove ambiguous explanations
-   Add missing payload fields
-   Add missing emits
-   Eliminate ghost decisions
-   Add idempotency to approval API
-   Prevent double-click approval bug

All fixes must include:

-   Code diff explanation
-   Before/after logs
-   Regression test validation

Generate:

    docs/persian/QA/report/phase-04-fixes.md

------------------------------------------------------------------------

# 🔹 SECTION 11 --- Regression & Chaos Tests

Add automated tests for:

-   Approval flow
-   Reject flow
-   Timeout expiration
-   Double approval
-   Approval vs timeout race
-   Backend restart mid-HITL
-   WS disconnect mid-HITL

Tests must:

-   Fail before fix
-   Pass after fix
-   Be deterministic

Generate:

    docs/persian/QA/report/phase-04-test-suite.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create final report:

    docs/persian/QA/report/phase-04-summary.md

Include:

-   HITL safety score (0--100)
-   Timeout enforcement score
-   Resume correctness score
-   UX clarity score
-   Risk model maturity score
-   Remaining risk assessment
-   Production readiness impact

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No silent assumption.
-   No ambiguous wording.
-   No partial fix.
-   No untested fix.
-   Every flaw must be eliminated.
-   Every fix must be validated.
-   Every lifecycle edge-case must be simulated.

------------------------------------------------------------------------

# 🏁 PHASE 4 COMPLETION CRITERIA

Phase 4 is complete only when:

-   Backend timeout enforced
-   Resume deterministic
-   Reject deterministic
-   No ghost decisions
-   No silent expiration
-   UX clear and unambiguous
-   Risk matrix formalized
-   All regression tests passing
-   Master summary written

------------------------------------------------------------------------

End of Phase 4 --- STRICT HITL Safety, Timeout & UX Clarity Audit
Specification.
