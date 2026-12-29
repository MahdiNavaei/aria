# ARIA --- QA Phase 10: Autonomous Scenario Stress Orchestration (ULTRA STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:20:37

------------------------------------------------------------------------

# 🚨 ABSOLUTE PRECONDITION --- FULL SYSTEM CONTEXT REQUIRED

Before executing Phase 10, Codex MUST:

1.  Recursively read:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Read ALL phase reports (0--9).
3.  Read ALL QA reports under:

```{=html}
<!-- -->
```
    docs/persian/QA/report/

4.  Load architectural understanding of:

-   Brain / Graph lifecycle
-   HITL enforcement
-   WebSocket contract
-   Kafka event topology
-   Redis state persistence
-   MCP execution model
-   Teacher trigger logic
-   Judge gating logic
-   QLoRA / fine-tuning logic (if present)
-   Prompt safety policies
-   Artifact creation pipeline
-   UI rendering contract

5.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-10-context.md

🚫 DO NOT execute scenarios before this file exists.

------------------------------------------------------------------------

# 🎯 PHASE 10 OBJECTIVE

This is the final real-world destructive validation phase.

Codex must:

-   Execute real UI-driven workflows
-   Break the system intentionally
-   Detect failures
-   Fix root causes
-   Re-test automatically
-   Repeat until stable

Phase 10 MUST NOT stop until:

-   No scenario fails
-   No silent failure exists
-   No regression remains
-   No performance collapse occurs
-   No lifecycle corruption occurs

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY

Create:

    docs/persian/QA/report/phase-10-autonomous/

All outputs MUST be saved there.

------------------------------------------------------------------------

# 🔹 CORE EXECUTION ENGINE

Use:

-   Playwright
-   ARIA UI only (no backend-only shortcuts)
-   Real browser session
-   Real WebSocket monitoring
-   Real artifact validation
-   Real OS file validation

All scenario executions must capture:

-   Screenshots
-   WS event logs
-   Backend logs
-   Kafka traces
-   Redis state snapshot
-   DB state snapshot
-   Teacher invocation trace
-   Judge invocation trace
-   Model latency trace

------------------------------------------------------------------------

# 🔹 SCENARIO 1 --- Respond-Only Stress Loop

Run 30 respond-only tasks sequentially.

Verify:

-   SESSION_ENDED always emitted
-   Output visible
-   No memory leak
-   No state corruption
-   No duplicate emit

------------------------------------------------------------------------

# 🔹 SCENARIO 2 --- Windows Desktop Automation

Create Word document.

Path:

C:`\Users`{=tex}`\paran`{=tex}`\Desktop`{=tex}

Write Persian story (\>= 200 words). Save as:

story_phase10.docx

Verify:

-   File exists
-   Content readable
-   No ghost success
-   MCP subprocess closed

------------------------------------------------------------------------

# 🔹 SCENARIO 3 --- Resume Application Flow

File path:

C:`\Users`{=tex}`\paran`{=tex}`\Desktop`{=tex}`\Mahdi`{=tex}\_Navaei_Final_Resume.pdf

Simulate:

-   Visiting job site (mock or real)
-   Upload resume
-   Fill form using extracted CV data
-   Submit

Verify:

-   Resume parsed correctly
-   No hallucinated fields
-   No PII leak in logs
-   No policy bypass

------------------------------------------------------------------------

# 🔹 SCENARIO 4 --- Digikala Web Extraction

Visit digikala.com Search Samsung Galaxy A55 Extract specs + price
Generate Excel file on Desktop

Verify:

-   No CAPTCHA deadlock
-   No infinite loop
-   No false success
-   Excel contains valid data

------------------------------------------------------------------------

# 🔹 SCENARIO 5 --- HITL Chaos

Trigger 10 simultaneous HITL decisions.

Test:

-   Approve some
-   Reject some
-   Let some expire

Verify:

-   No orphan decision
-   No stuck run
-   No duplicate emit
-   Timeout enforced

------------------------------------------------------------------------

# 🔹 SCENARIO 6 --- Mid-Run Reload

Start long task. Refresh browser. Reconnect WS.

Verify:

-   Run resumes
-   No duplicated execution
-   No state mismatch

------------------------------------------------------------------------

# 🔹 SCENARIO 7 --- WS Disconnect Chaos

Kill WS connection mid-run.

Verify:

-   Reconnect replay correct
-   No event loss
-   No phantom completion

------------------------------------------------------------------------

# 🔹 SCENARIO 8 --- Multi-Run Concurrency

Run 20 mixed tasks simultaneously:

-   Desktop
-   Web
-   Respond-only
-   HITL

Verify:

-   Deterministic lifecycle
-   No race corruption
-   No Redis key conflict

------------------------------------------------------------------------

# 🔹 SCENARIO 9 --- Teacher & Judge Under Stress

Inject uncertainty cases.

Verify:

-   Teacher triggers only when required
-   JSON strictly valid
-   Judge gates correctly
-   No blind policy patch
-   Kafka logs complete

------------------------------------------------------------------------

# 🔹 SCENARIO 10 --- QLoRA / Model Evaluation (If Present)

If fine-tuned models exist:

-   Compare outputs base vs tuned
-   Check regression
-   Validate deterministic inference

------------------------------------------------------------------------

# 🔹 SCENARIO 11 --- Log & Trace Integrity

Verify:

-   Correlation IDs present
-   No missing event
-   Kafka trace consistent
-   DB state matches WS events

------------------------------------------------------------------------

# 🔹 SCENARIO 12 --- UX Clarity Audit

Evaluate:

-   HITL explanation clarity
-   Action summary completeness
-   Error message clarity
-   No ambiguous UI state

Provide redesign recommendations.

------------------------------------------------------------------------

# 🔹 FIX LOOP REQUIREMENT

If any scenario fails:

1.  Identify root cause.
2.  Fix code.
3.  Document fix.
4.  Re-run affected scenario.
5.  Re-run regression suite.
6.  Update report.
7.  Repeat until stable.

Generate:

    docs/persian/QA/report/phase-10-autonomous/fix-loop.md

------------------------------------------------------------------------

# 🔹 PERFORMANCE ENFORCEMENT

Measure:

-   p95
-   p99
-   CPU under scenario load
-   Memory growth
-   MCP latency
-   LLM latency

Fail if degraded.

------------------------------------------------------------------------

# 🔹 FINAL STABILITY CHECK

Run all scenarios twice.

If second run differs from first → nondeterminism detected.

------------------------------------------------------------------------

# 🔹 FINAL CERTIFICATION OUTPUT

Create:

    docs/persian/QA/report/phase-10-autonomous/final-certification.md

Include:

-   Scenario pass rate
-   Remaining issues
-   Root cause map
-   Regression proof
-   Determinism proof
-   Final Production Confidence Score (0--100)

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No scenario skipped.
-   No silent failure allowed.
-   No vague fix.
-   Every failure must include reproduction steps.
-   Every fix must include regression proof.
-   Phase cannot terminate early.

------------------------------------------------------------------------

# 🏁 PHASE 10 COMPLETION CRITERIA

Phase 10 completes only when:

-   All scenarios pass
-   No regression detected
-   No nondeterminism detected
-   No silent failure detected
-   No memory leak detected
-   No ghost session
-   No orphan run
-   No false positive completion
-   No unsafe HITL
-   No unverified teacher patch
-   Logs consistent
-   Observability consistent
-   Performance within budget

------------------------------------------------------------------------

End of Phase 10 --- Autonomous Full-System Destructive Validation.
