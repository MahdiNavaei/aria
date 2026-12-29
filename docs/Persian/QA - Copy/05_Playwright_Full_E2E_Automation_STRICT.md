# ARIA --- QA Phase 5: Playwright Full E2E Automation (STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:08:28

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY E2E automation, Codex MUST:

1.  Navigate to:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Recursively read ALL folders and ALL reports.
3.  Read ALL reports in the project root.
4.  Read ALL QA outputs under:

```{=html}
<!-- -->
```
    docs/persian/QA/

5.  Build a structured internal understanding of:

-   Graph lifecycle
-   HITL lifecycle
-   WebSocket contract
-   Timeout enforcement
-   Resume logic
-   MCP Desktop execution
-   Web automation layer
-   Known silent failure incidents
-   Known lifecycle bugs
-   Risk classification model

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-05-context-understanding.md

🚫 DO NOT begin E2E automation before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 5 OBJECTIVE

This phase is the HEART of QA.

Formally validate that ARIA:

-   Works correctly from UI
-   Emits correct lifecycle states
-   Does not silently fail
-   Correctly handles HITL
-   Produces real artifacts
-   Survives reconnect
-   Survives reload
-   Handles concurrency
-   Respects performance budget
-   Does not freeze UI
-   Does not leak state
-   Does not misreport completion

ALL failures MUST be fixed. ALL fixes MUST be validated. ALL results
MUST be documented.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Create subfolder:

    docs/persian/QA/report/phase-05-e2e/

Store:

-   Test results
-   Screenshots
-   Traces
-   Performance logs
-   Failure reports
-   Fix logs

------------------------------------------------------------------------

# 🔹 SECTION 1 --- Smoke Respond-Only Test

Test:

-   Domain = Auto
-   Prompt = "سلام. فقط یک کلمه بگو: آماده"

Verify:

-   session.started emitted
-   assistant.message emitted
-   session.ended emitted
-   Output visible in UI
-   UI transitions correctly
-   No stuck Running state
-   No reset before displaying output

Save:

    docs/persian/QA/report/phase-05-e2e/smoke-test.md

Include:

-   Screenshot
-   WS event log
-   Timing metrics
-   Pass/Fail verdict

------------------------------------------------------------------------

# 🔹 SECTION 2 --- HITL Approve Flow

Trigger HITL.

Verify:

-   hitl.pending emitted
-   Banner visible
-   Risk level visible
-   Explanation readable
-   Approve clickable
-   Approval resumes execution
-   session.ended emitted correctly
-   No double emit
-   No ghost decision

Simulate:

-   Double click approve
-   Approve near timeout
-   Approve after WS reconnect

Save:

    docs/persian/QA/report/phase-05-e2e/hitl-approve.md

------------------------------------------------------------------------

# 🔹 SECTION 3 --- HITL Reject Flow

Verify:

-   Reject terminates run
-   session.ended emitted
-   No resume
-   No artifact created
-   Decision logged to Kafka

Save:

    docs/persian/QA/report/phase-05-e2e/hitl-reject.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- HITL Timeout Expire

Simulate timeout expiration.

Verify:

-   Backend enforces expiration
-   hitl.expired emitted
-   session.ended emitted
-   UI updates correctly
-   No permanent pending state

Save:

    docs/persian/QA/report/phase-05-e2e/hitl-timeout.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Desktop Artifact Creation

Test:

-   Create file on Desktop
-   Create Word document
-   Validate file existence
-   Validate file size
-   Validate no false-positive success

Save:

    docs/persian/QA/report/phase-05-e2e/desktop-artifacts.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Web Extraction (Digikala)

Test:

-   Navigate digikala.com
-   Extract Samsung Galaxy A55 data
-   Save Excel file
-   Validate file exists
-   Validate at least one row of data

Simulate:

-   Captcha
-   Page load delay
-   WebSocket disconnect mid-run

Save:

    docs/persian/QA/report/phase-05-e2e/web-extraction.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Reload Mid-Run

Simulate:

-   Browser refresh during running state

Verify:

-   State restored
-   No lost output
-   No ghost session
-   Replay correct state

Save:

    docs/persian/QA/report/phase-05-e2e/reload-mid-run.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- WS Disconnect Mid-Run

Simulate:

-   Kill WebSocket during execution

Verify:

-   Reconnect restores state
-   No missing assistant.message
-   No duplicated event
-   No stuck UI

Save:

    docs/persian/QA/report/phase-05-e2e/ws-disconnect.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Multi-Run Concurrency

Simulate:

-   5 simultaneous runs
-   Rapid task submissions
-   HITL overlap

Verify:

-   Isolation maintained
-   No cross-session contamination
-   No race-induced misemit
-   No memory leak

Save:

    docs/persian/QA/report/phase-05-e2e/concurrency.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- Performance Measurement

Measure:

-   Time to first token
-   Time to completion
-   WS latency
-   UI responsiveness
-   CPU usage
-   Memory usage

Define budget:

-   Respond-only \< 5s
-   HITL resume \< 3s
-   Web extraction \< 60s

Fail test if budget exceeded.

Save:

    docs/persian/QA/report/phase-05-e2e/performance.md

------------------------------------------------------------------------

# 🔹 SECTION 11 --- Screenshot Diffing

Capture baseline screenshots. Re-run tests. Detect UI drift.

Fail if:

-   Unexpected UI regression
-   Layout breaking
-   Banner disappearance

Save:

    docs/persian/QA/report/phase-05-e2e/screenshot-diff.md

------------------------------------------------------------------------

# 🔹 SECTION 12 --- Freeze Detection

Detect:

-   UI freeze \> 3s
-   No DOM update while WS events flowing
-   Unresponsive buttons
-   Spinner stuck

Implement automated freeze detection.

Save:

    docs/persian/QA/report/phase-05-e2e/freeze-detection.md

------------------------------------------------------------------------

# 🔹 SECTION 13 --- Mandatory Fixes

Codex MUST:

-   Fix any lifecycle UI mismatch
-   Fix missing event handling
-   Fix performance bottlenecks
-   Fix race issues
-   Fix resume anomalies
-   Fix freeze conditions
-   Fix artifact validation logic

Each fix must include:

-   Code diff explanation
-   Before/after screenshots
-   Regression test validation

Save:

    docs/persian/QA/report/phase-05-e2e/fixes.md

------------------------------------------------------------------------

# 🔹 SECTION 14 --- Regression Test Suite

Add automated Playwright suite:

-   Smoke
-   HITL approve
-   HITL reject
-   Timeout expire
-   Desktop
-   Web extraction
-   Reload mid-run
-   WS disconnect
-   Concurrency
-   Performance budget

All tests must:

-   Fail before fix
-   Pass after fix
-   Be deterministic

Save:

    docs/persian/QA/report/phase-05-e2e/test-suite.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create:

    docs/persian/QA/report/phase-05-summary.md

Include:

-   E2E stability score
-   Performance score
-   Freeze safety score
-   Concurrency safety score
-   Silent failure risk score
-   Production readiness score (0--100)
-   Remaining risks
-   Certification recommendation

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No skipped test.
-   No partial validation.
-   No unverified fix.
-   No silent failure allowed.
-   No performance regression allowed.
-   No UX regression allowed.
-   Every failure must be fixed.
-   Every fix must be proven.

------------------------------------------------------------------------

# 🏁 PHASE 5 COMPLETION CRITERIA

Phase 5 is complete only when:

-   All E2E tests passing
-   No freeze detected
-   No lifecycle mismatch
-   No artifact inconsistency
-   Performance within budget
-   No race condition observed
-   All regressions fixed
-   Master summary written

------------------------------------------------------------------------

End of Phase 5 --- STRICT Playwright Full E2E Automation Specification.
