# ARIA --- QA Phase 6: Teacher & Judge Reliability Audit (STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:09:32

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY Teacher/Judge audit, Codex MUST:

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

-   Teacher trigger conditions
-   Judge gating logic
-   Cost ladder model
-   Kafka logging model
-   Policy patch lifecycle
-   Eval case generation pipeline
-   Memory note safety
-   Known hallucination risks
-   Known past self-correction bugs
-   Learning persistence mechanism

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-06-context-understanding.md

🚫 DO NOT begin reliability audit before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 6 OBJECTIVE

Formally guarantee that ARIA's self-learning loop:

-   Cannot corrupt itself
-   Cannot accept hallucinated corrections
-   Cannot bypass Judge approval
-   Cannot exceed cost constraints
-   Cannot write unsafe policy patches
-   Cannot create inconsistent eval cases
-   Cannot lose audit trace
-   Cannot silently mutate behavior

This phase MUST:

1.  Detect all self-learning vulnerabilities
2.  Fix every vulnerability
3.  Add regression tests
4.  Add replay validation harness
5.  Harden cost and gating logic

No blind self-modification may remain.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Create subfolder:

    docs/persian/QA/report/phase-06-learning/

Every finding MUST include evidence. Every fix MUST include before/after
validation.

------------------------------------------------------------------------

# 🔹 SECTION 1 --- Teacher Trigger Condition Verification

Verify:

-   Teacher only triggers when confidence threshold met
-   No over-triggering
-   No silent skip when needed
-   Deterministic trigger logic
-   No duplicate teacher invocation
-   No teacher call during HITL pause

Simulate:

-   Low confidence
-   High confidence
-   Partial output
-   Malformed output

Generate:

    docs/persian/QA/report/phase-06-learning/teacher-trigger.md

------------------------------------------------------------------------

# 🔹 SECTION 2 --- JSON Validation Strictness

Verify:

-   Strict schema validation
-   No loose parsing
-   No fallback to string interpretation
-   Reject malformed JSON
-   Log validation failure

Simulate:

-   Invalid JSON
-   Missing fields
-   Extra fields
-   Wrong types

Generate:

    docs/persian/QA/report/phase-06-learning/json-validation.md

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Hallucination Prevention

Verify:

-   Teacher cannot fabricate corrections without evidence
-   Teacher must reference actual trace logs
-   No invented policy rules
-   No speculative memory writes

Add verification guard:

-   Require evidence reference field

Generate:

    docs/persian/QA/report/phase-06-learning/hallucination-prevention.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Judge Gating Correctness

Verify:

-   Judge must approve before policy patch
-   Judge cannot be bypassed
-   No auto-accept without evaluation
-   Deterministic judge threshold
-   Judge logs decision to Kafka

Simulate:

-   Teacher correction
-   Judge reject
-   Judge approve
-   Judge timeout

Generate:

    docs/persian/QA/report/phase-06-learning/judge-gating.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Cost Ladder Enforcement

Verify:

-   Low-cost model first
-   Escalation only when necessary
-   No infinite escalation loop
-   Budget cap enforced
-   Cost logging accurate

Simulate:

-   High load scenario
-   Multiple teacher calls
-   Judge retry attempts

Generate:

    docs/persian/QA/report/phase-06-learning/cost-ladder.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- Eval Case Generation Audit

Verify:

-   Eval cases reflect actual error
-   No duplicate eval case
-   Eval cases stored persistently
-   Eval case replayable
-   Eval schema validated

Generate:

    docs/persian/QA/report/phase-06-learning/eval-generation.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- Policy Patch Safety

Verify:

-   Policy patch only written after Judge approval
-   Patch idempotent
-   Patch reversible
-   Patch logged
-   Patch cannot overwrite unrelated rules

Generate:

    docs/persian/QA/report/phase-06-learning/policy-patch-safety.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- Kafka Trace Integrity

Verify:

-   All Teacher events logged
-   All Judge events logged
-   No duplicate events
-   No missing trace link
-   Event correlation IDs correct

Generate:

    docs/persian/QA/report/phase-06-learning/kafka-trace-integrity.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Regression Replay Suite

Implement replay harness:

-   Replay historical failures
-   Replay known bad outputs
-   Replay judge reject cases
-   Replay timeout scenarios

Verify:

-   No regression
-   No repeat error
-   Deterministic behavior

Generate:

    docs/persian/QA/report/phase-06-learning/regression-replay.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- Mandatory Fixes

Codex MUST:

-   Fix teacher over-trigger
-   Fix judge bypass risk
-   Harden JSON schema validation
-   Add hallucination guard
-   Enforce cost caps
-   Fix missing Kafka logs
-   Ensure patch safety
-   Add missing replay tests

Each fix must include:

-   Code diff explanation
-   Before/after logs
-   Regression validation

Generate:

    docs/persian/QA/report/phase-06-learning/fixes.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create:

    docs/persian/QA/report/phase-06-summary.md

Include:

-   Self-corruption risk score
-   Gating reliability score
-   Cost safety score
-   Trace integrity score
-   Eval robustness score
-   Production readiness impact
-   Remaining risks
-   Certification recommendation

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No blind policy mutation allowed.
-   No hallucinated correction accepted.
-   No partial validation.
-   No missing trace allowed.
-   Every failure must be reproducible.
-   Every fix must be validated.
-   No silent fallback permitted.

------------------------------------------------------------------------

# 🏁 PHASE 6 COMPLETION CRITERIA

Phase 6 is complete only when:

-   Teacher deterministic
-   Judge gating enforced
-   Cost ladder respected
-   No hallucination accepted
-   Policy patches safe
-   Eval replay validated
-   Kafka trace complete
-   All regression tests passing
-   Master summary written

------------------------------------------------------------------------

End of Phase 6 --- STRICT Teacher & Judge Reliability Audit
Specification.
