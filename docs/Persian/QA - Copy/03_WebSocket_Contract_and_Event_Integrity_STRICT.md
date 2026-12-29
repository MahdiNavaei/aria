# ARIA --- QA Phase 3: WebSocket Contract & Event Integrity (STRICT VERSION)

**Generated:** 2026-02-20 03:05:14

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY WebSocket or event integrity audit, Codex MUST:

1.  Navigate to:

```{=html}
<!-- -->
```
    D:\Projects\WorkFinder\Docs\Persian

2.  Recursively read ALL folders and ALL reports.
3.  Read ALL reports in the project root.
4.  Read all previously generated QA outputs in:

```{=html}
<!-- -->
```
    docs/persian/QA/

5.  Build a structured understanding of:

-   WebSocket lifecycle design
-   Event emission order
-   Graph → WS emission coupling
-   HITL event flow
-   SESSION_ENDED semantics
-   Reconnect behavior
-   Kafka → WS propagation model
-   Known lifecycle bugs
-   Known silent failure incidents

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-03-context-understanding.md

🚫 DO NOT begin WS audit before this context step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 3 OBJECTIVE

Formally verify that ARIA WebSocket layer:

-   Never silently drops critical lifecycle events
-   Emits deterministic event sequences
-   Prevents duplicate event emission
-   Handles reconnection safely
-   Replays state correctly after reconnect
-   Prevents ghost UI state
-   Handles backpressure safely
-   Survives network chaos

This phase MUST both:

1.  Detect every WS-related flaw
2.  Fix every flaw
3.  Add regression tests

No silent failure may remain.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Each section MUST produce its own file. Every finding MUST include
evidence. Every fix MUST include before/after validation.

------------------------------------------------------------------------

# 🔹 SECTION 1 --- Event Contract Enumeration

Enumerate and formally document all WS events:

-   session.started
-   assistant.message
-   hitl.pending
-   hitl.expired
-   session.ended

For each event:

-   Required payload fields
-   Optional payload fields
-   Emission trigger location (file + line)
-   Expected ordering constraints
-   Terminal vs non-terminal classification

Generate:

    docs/persian/QA/report/phase-03-event-contract.md

Include a full schema table.

------------------------------------------------------------------------

# 🔹 SECTION 2 --- Lifecycle Event Order Verification

Trace full run:

Idle → Running → HITL? → Resume? → Completed/Failed

Verify:

-   session.started always first
-   assistant.message before completion
-   hitl.pending before pause
-   hitl.expired before termination
-   session.ended always last
-   No event after session.ended

Simulate:

-   respond-only
-   HITL approve
-   HITL reject
-   HITL expire
-   execution error

Generate:

    docs/persian/QA/report/phase-03-lifecycle-order.md

Include:

-   Event timeline diagrams
-   Violations list
-   Coverage percentage

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Idempotency & Duplicate Emit Detection

Verify:

-   No duplicate session.started
-   No duplicate session.ended
-   No duplicate assistant.message
-   Idempotency key usage (if exists)
-   WS event deduplication mechanism
-   Kafka duplicate propagation prevention

Simulate:

-   Retry scenarios
-   Rapid reconnect
-   Rapid restart

Generate:

    docs/persian/QA/report/phase-03-idempotency.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Reconnect & Replay Integrity

Simulate:

-   Browser refresh mid-run
-   WS disconnect mid-run
-   Network drop
-   Backend restart while client connected

Verify:

-   Client receives accurate state on reconnect
-   Replay sends correct last known state
-   No missing assistant output
-   No duplicated replay events
-   No orphan pending state

Generate:

    docs/persian/QA/report/phase-03-reconnect-replay.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Backpressure & Throughput Safety

Simulate:

-   20 concurrent runs
-   Burst assistant.message events
-   Large payloads
-   HITL burst scenarios

Monitor:

-   WS queue growth
-   Dropped messages
-   Slow consumer handling
-   Memory growth

Generate:

    docs/persian/QA/report/phase-03-backpressure.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Chaos WS Disconnect Test

Perform Chaos Testing:

Randomly:

-   Kill WebSocket mid-event
-   Disconnect client during emit
-   Kill backend mid-session
-   Restart Redis mid-session
-   Delay Kafka events

Verify:

-   No permanent stuck state
-   No ghost session
-   No orphan UI
-   No missing session.ended

Generate:

    docs/persian/QA/report/phase-03-chaos-test.md

Include:

-   Chaos scenario table
-   Recovery time measurement
-   Failure classification

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Silent Failure Detection

Search logs and traces for:

-   session.ended without assistant.message
-   assistant.message without session.started
-   session completed in DB but no WS event
-   WS event emitted but DB state missing

Generate:

    docs/persian/QA/report/phase-03-silent-failure-detection.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- Mandatory Fixes

Codex MUST:

-   Fix missing emits
-   Add missing payload fields
-   Remove duplicate emits
-   Enforce deterministic event order
-   Add idempotency keys
-   Harden reconnect replay logic
-   Protect against backpressure overflow

All fixes must include:

-   Code diff explanation
-   Before/after logs
-   Regression test validation

Generate:

    docs/persian/QA/report/phase-03-fixes.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Regression & Determinism Tests

Add automated tests for:

-   Lifecycle event sequence
-   Duplicate prevention
-   Reconnect replay correctness
-   Chaos scenarios
-   Backpressure behavior

Tests must:

-   Fail before fix
-   Pass after fix
-   Be deterministic

Generate:

    docs/persian/QA/report/phase-03-test-suite.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create final report:

    docs/persian/QA/report/phase-03-summary.md

Include:

-   Silent failure risk score
-   Event integrity score (0--100)
-   Replay reliability score
-   Backpressure safety score
-   Chaos resilience score
-   Production readiness impact
-   Remaining risk assessment

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No silent assumptions.
-   No vague language.
-   No unverified claims.
-   No partial fix.
-   No incomplete regression testing.
-   Every issue must include reproducible steps.
-   Every fix must include validation proof.

------------------------------------------------------------------------

# 🏁 PHASE 3 COMPLETION CRITERIA

Phase 3 is complete only when:

-   All event types verified
-   No silent failure exists
-   No duplicate emit exists
-   Reconnect replay verified
-   Backpressure safe
-   Chaos tests passed
-   All issues fixed
-   All regression tests passing
-   Master summary written

------------------------------------------------------------------------

End of Phase 3 --- STRICT WebSocket Contract & Event Integrity Audit
Specification.
