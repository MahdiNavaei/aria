# ARIA --- QA Phase 2: State Machine & Graph Formal Verification

**Generated:** 2026-02-20 03:01:03

------------------------------------------------------------------------

# 🔰 MANDATORY PREPARATION STEP (DO NOT SKIP)

Before starting this phase, Codex MUST:

1.  Navigate to:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Recursively read **all folders and reports** inside it.
3.  Read **all reports located in the project root**.
4.  Build a structured internal model of:
    -   Graph architecture
    -   Brain/Hand separation
    -   HITL lifecycle
    -   Resume logic
    -   WebSocket contract
    -   Working memory lifecycle
    -   Teacher/Judge integration
    -   Known race-condition incidents
    -   Prior lifecycle fixes
5.  Write a summary of understanding to:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-02-context-understanding.md

DO NOT begin verification before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 2 OBJECTIVE

Formally verify that ARIA's execution graph is:

-   Deterministic
-   Complete (no incomplete paths)
-   Free of early-return bypasses
-   Free of lifecycle inconsistencies
-   Safe under concurrent execution
-   Correct under HITL pause/resume
-   Correct under timeout expiry
-   Free of ghost sessions
-   Free of orphan runs

This phase is NOT a cosmetic review. It is a **formal lifecycle
correctness verification**.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

All outputs MUST be saved under:

    docs/persian/QA/report/

Each subsection must generate its own markdown file.

------------------------------------------------------------------------

# 🔹 SECTION 1 --- Graph Control Flow Exhaustive Analysis

Target file(s): - graph.py - orchestration layer - execution pipeline
modules

Verify:

-   No early return bypasses lifecycle
-   Every execution path reaches SESSION_ENDED
-   No conditional branch skips emit
-   No double SESSION_ENDED emit
-   No state transition without event emission
-   No branch that exits before working memory flush
-   No branch that clears memory before emit

Generate:

    docs/persian/QA/report/phase-02-graph-control-flow.md

Include:

-   Path enumeration table
-   Unreachable code analysis
-   Early-return detection report
-   Lifecycle coverage percentage

------------------------------------------------------------------------

# 🔹 SECTION 2 --- HITL Pause / Resume Formal Verification

Verify:

-   Pause creates deterministic checkpoint
-   Resume re-enters correct node
-   Reject terminates correctly
-   Approval resumes execution, not termination
-   No SESSION_ENDED before execution after approval
-   Timeout expiry triggers resolution
-   No infinite pending state

Generate:

    docs/persian/QA/report/phase-02-hitl-lifecycle.md

Include:

-   Pause/resume state diagram
-   Approval sequence timeline
-   Expiry enforcement verification
-   Failure mode analysis

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Timeout Enforcement Audit

Verify:

-   Backend-level timeout enforcement exists
-   No UI-only timer logic
-   Expired decisions transition state properly
-   Expiry emits correct event
-   Expiry prevents further execution
-   No silent expiration

Generate:

    docs/persian/QA/report/phase-02-timeout-enforcement.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Double Emit & Ghost Session Detection

Verify:

-   No duplicate session.started
-   No duplicate session.ended
-   No orphan WS events
-   No ghost sessions in Redis
-   No run.status mismatch vs WS state
-   No terminal state without event

Generate:

    docs/persian/QA/report/phase-02-emit-integrity.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Orphan Run & Concurrency Audit

Simulate:

-   Rapid run creation
-   HITL during concurrent sessions
-   Approve while session ending
-   Reject while WS reconnecting
-   Multiple browser tabs
-   Rapid refresh mid-run

Detect:

-   Orphaned run objects
-   Zombie sessions
-   Stuck state transitions
-   Race-condition vulnerabilities

Generate:

    docs/persian/QA/report/phase-02-concurrency-audit.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Working Memory Ordering Verification

Verify strict order:

1.  Assistant output stored
2.  Event emitted
3.  Memory cleared
4.  SESSION_ENDED emitted
5.  Final state persisted

Ensure:

-   No memory cleared before emit
-   No response lost before WS emission
-   No partial state exposure

Generate:

    docs/persian/QA/report/phase-02-memory-ordering.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Formal State Transition Diagram

Codex MUST generate a formal diagram of the entire lifecycle including:

States:

-   idle
-   running
-   hitl_pending
-   resumed
-   completed
-   failed
-   expired
-   rejected

Transitions:

-   planner_low_confidence
-   approve
-   reject
-   timeout
-   execution_complete
-   error
-   ws_disconnect

Generate diagram and explanation in:

    docs/persian/QA/report/phase-02-state-diagram.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- Race Condition Matrix

Create a full matrix including:

  Event A   Event B   Simultaneous?   Risk   Mitigation   Status
  --------- --------- --------------- ------ ------------ --------

Include combinations such as:

-   approve vs timeout
-   reject vs execution complete
-   ws reconnect vs session ended
-   rapid start vs previous completion
-   multiple approval clicks

Save to:

    docs/persian/QA/report/phase-02-race-matrix.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Automated Verification Tests

Codex MUST:

-   Add missing lifecycle tests
-   Add race-condition simulations
-   Add timeout enforcement tests
-   Add resume-after-hitl tests
-   Add double-emit prevention tests

All tests must:

-   Fail before fix
-   Pass after fix
-   Be deterministic

Save test summary to:

    docs/persian/QA/report/phase-02-test-suite.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- Critical Issue Resolution

Codex MUST:

-   Fix every identified lifecycle bug
-   Remove early return paths
-   Add missing emits
-   Correct resume logic
-   Enforce backend timeout
-   Eliminate race conditions
-   Ensure deterministic behavior

All fixes must:

-   Be minimal and targeted
-   Include justification
-   Include before/after comparison
-   Include test validation

Save to:

    docs/persian/QA/report/phase-02-fixes.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create final file:

    docs/persian/QA/report/phase-02-summary.md

It must include:

-   Lifecycle correctness score (0--100)
-   Race condition severity ranking
-   Determinism confidence score
-   Production readiness impact
-   Remaining risks
-   Recommended architectural improvements
-   Formal verification conclusion

------------------------------------------------------------------------

# 🔒 RULES

-   Do NOT redesign architecture without justification.
-   Do NOT ignore a detected flaw.
-   Every issue must include evidence.
-   Every fix must include proof.
-   Every lifecycle path must be explicitly traced.
-   No silent assumptions.
-   No vague language.
-   No incomplete verification.

------------------------------------------------------------------------

# 🏁 PHASE 2 COMPLETION CRITERIA

Phase 2 is complete only when:

-   Every graph path traced
-   HITL lifecycle verified
-   Timeout enforced
-   No ghost sessions
-   No orphan runs
-   No double emit
-   State transition diagram produced
-   Race matrix completed
-   All tests passing
-   Summary report written

------------------------------------------------------------------------

End of Phase 2 QA Specification.
