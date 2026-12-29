# ARIA --- QA Phase 8: Performance, Load & Stress Testing (STRICT ENTERPRISE VERSION)

**Generated:** 2026-02-20 03:11:53

------------------------------------------------------------------------

# 🚨 CRITICAL PRECONDITION --- CONTEXT LOADING IS MANDATORY

Before performing ANY performance or stress testing, Codex MUST:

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

5.  Build a structured understanding of:

-   Lifecycle execution cost
-   WebSocket throughput model
-   Kafka event pipeline
-   Redis usage pattern
-   MCP execution cost
-   LLM invocation cost
-   Known performance bottlenecks
-   Known race-condition hotspots
-   Current infrastructure limits

6.  Create:

```{=html}
<!-- -->
```
    docs/persian/QA/report/phase-08-context-understanding.md

🚫 DO NOT begin stress testing before this step is complete.

------------------------------------------------------------------------

# 🎯 PHASE 8 OBJECTIVE

Break the system before the user does.

Formally verify that ARIA:

-   Handles concurrency safely
-   Does not degrade silently
-   Does not leak memory
-   Does not saturate CPU unexpectedly
-   Does not overflow Kafka
-   Does not lose WebSocket events under load
-   Handles LLM latency spikes
-   Survives MCP delays
-   Maintains deterministic lifecycle under stress

ALL performance bottlenecks MUST be fixed. ALL stress failures MUST be
resolved.

------------------------------------------------------------------------

# 📁 OUTPUT DIRECTORY REQUIREMENT

ALL outputs MUST be saved under:

    docs/persian/QA/report/

Create subfolder:

    docs/persian/QA/report/phase-08-performance/

Store:

-   Raw metrics
-   Load scripts
-   Test results
-   Graphs
-   Bottleneck analysis
-   Fix reports

------------------------------------------------------------------------

# 🔹 SECTION 1 --- 10 Concurrent Sessions Test

Simulate:

-   10 simultaneous runs
-   Mixed domains (Auto, Desktop, Web)
-   Overlapping HITL flows

Measure:

-   CPU usage
-   Memory usage
-   WS latency
-   LLM latency
-   Completion time
-   Error rate

Generate:

    docs/persian/QA/report/phase-08-performance/concurrency-10.md

------------------------------------------------------------------------

# 🔹 SECTION 2 --- 50 Concurrent Sessions Test

Simulate:

-   50 simultaneous sessions
-   Rapid task submission
-   Mixed lifecycle scenarios

Monitor:

-   CPU saturation
-   Memory growth
-   Event backlog
-   Redis latency
-   Kafka lag
-   WS queue depth

Generate:

    docs/persian/QA/report/phase-08-performance/concurrency-50.md

------------------------------------------------------------------------

# 🔹 SECTION 3 --- Rapid HITL Bursts

Simulate:

-   20 rapid HITL triggers
-   Approve/reject bursts
-   Timeout expirations under load

Verify:

-   No orphan decision
-   No duplicate emit
-   No stuck state
-   Deterministic resolution

Generate:

    docs/persian/QA/report/phase-08-performance/hitl-burst.md

------------------------------------------------------------------------

# 🔹 SECTION 4 --- Kafka Backlog Stress Test

Simulate:

-   Event burst scenario
-   Artificial broker delay
-   Consumer slowdown

Measure:

-   Producer retry count
-   Delivery latency
-   Message duplication
-   Backlog size growth
-   Recovery time

Generate:

    docs/persian/QA/report/phase-08-performance/kafka-backlog.md

------------------------------------------------------------------------

# 🔹 SECTION 5 --- Memory Growth Analysis

Run prolonged test (\>= 15 minutes).

Monitor:

-   RSS growth
-   Object count growth
-   Thread growth
-   GC behavior
-   Redis memory usage

Detect:

-   Linear growth trend
-   Leak signature
-   Unreleased resources

Generate:

    docs/persian/QA/report/phase-08-performance/memory-growth.md

------------------------------------------------------------------------

# 🔹 SECTION 6 --- CPU Saturation Analysis

Simulate:

-   High concurrency
-   Rapid LLM calls
-   Rapid WS event bursts

Measure:

-   CPU utilization per container
-   Event loop blocking
-   Throughput degradation
-   Request latency spike

Generate:

    docs/persian/QA/report/phase-08-performance/cpu-saturation.md

------------------------------------------------------------------------

# 🔹 SECTION 7 --- LLM Latency Distribution

Measure:

-   Time to first token
-   Total completion time
-   p50, p95, p99 latency
-   Variance under load
-   Timeout frequency

Plot distribution curves.

Generate:

    docs/persian/QA/report/phase-08-performance/llm-latency.md

------------------------------------------------------------------------

# 🔹 SECTION 8 --- MCP Timeout Stress

Simulate:

-   Slow MCP response
-   Partial MCP failure
-   Concurrent MCP tasks

Verify:

-   Timeout enforcement
-   No stuck task
-   No zombie subprocess
-   No resource leak

Generate:

    docs/persian/QA/report/phase-08-performance/mcp-timeouts.md

------------------------------------------------------------------------

# 🔹 SECTION 9 --- Performance Budget Enforcement

Define explicit budgets:

-   Respond-only \< 5s
-   HITL resume \< 3s
-   Desktop action \< 10s
-   Web extraction \< 60s
-   WS latency \< 200ms

Fail test if exceeded.

Generate:

    docs/persian/QA/report/phase-08-performance/performance-budget.md

------------------------------------------------------------------------

# 🔹 SECTION 10 --- p95 / p99 Metrics Summary

Compute:

-   p50
-   p95
-   p99
-   Max latency
-   Error rate under load
-   Throughput per minute

Generate:

    docs/persian/QA/report/phase-08-performance/latency-summary.md

------------------------------------------------------------------------

# 🔹 SECTION 11 --- Resource Scaling Recommendation

Based on results:

-   Recommend CPU allocation
-   Recommend memory allocation
-   Recommend horizontal scaling threshold
-   Recommend Kafka partition count
-   Recommend Redis config
-   Recommend LLM concurrency limit

Generate:

    docs/persian/QA/report/phase-08-performance/scaling-recommendations.md

------------------------------------------------------------------------

# 🔹 SECTION 12 --- Mandatory Fixes

Codex MUST:

-   Fix memory leaks
-   Fix event loop blocking
-   Optimize heavy sync calls
-   Add async batching if needed
-   Tune Kafka producer config
-   Tune Redis usage
-   Add rate caps if needed
-   Improve MCP timeout handling

Each fix must include:

-   Code diff explanation
-   Before/after metrics
-   Regression validation
-   Stress retest results

Generate:

    docs/persian/QA/report/phase-08-performance/fixes.md

------------------------------------------------------------------------

# 📊 MASTER SUMMARY

Create:

    docs/persian/QA/report/phase-08-summary.md

Include:

-   Concurrency stability score
-   Memory stability score
-   CPU stability score
-   LLM latency score
-   Kafka resilience score
-   MCP resilience score
-   Overall performance score (0--100)
-   Production readiness impact
-   Remaining bottlenecks

------------------------------------------------------------------------

# 🔒 STRICT RULES

-   No unmeasured claim allowed.
-   No vague statement.
-   No performance regression allowed.
-   No bottleneck ignored.
-   Every bottleneck must be quantified.
-   Every fix must be validated.
-   Every metric must be reproducible.

------------------------------------------------------------------------

# 🏁 PHASE 8 COMPLETION CRITERIA

Phase 8 is complete only when:

-   50 concurrent sessions stable
-   No memory leak detected
-   CPU not saturated uncontrollably
-   No Kafka overflow
-   No stuck MCP tasks
-   p95 and p99 acceptable
-   Performance budget respected
-   All bottlenecks resolved
-   Master summary written

------------------------------------------------------------------------

End of Phase 8 --- STRICT Performance, Load & Stress Testing
Specification.
