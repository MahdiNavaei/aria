# Section 6 - Web Extraction (Digikala)

Generated: 2026-02-20

## Real-World Execution Attempts
1. `digikala-real-e2e-run.txt`
- failed: repeated identical tool call signature

2. `digikala-real-e2e-run-fix-1.txt`
- failed: repeated identical brain state signature

3. `digikala-real-e2e-run-fix-2.txt`
- failed: repeated identical tool call signature

4. `digikala-real-e2e-run-fix-3.txt`
- failed: repeated identical tool call signature

5. `digikala-real-e2e-run-fix-4.txt`
- failed: repeated identical brain state signature (after tool-signature counting fix)

6. `digikala-real-e2e-run-fix-5.txt`
- failed: `max_plan_attempts_exceeded` with intermittent `aria-eye` runtime 500/resource errors

7. `digikala-real-e2e-run-fix-6-timeboxed.txt`
- failed: timeboxed run hit 1200s timeout (nondeterministic long-horizon stall)

## Fix Iterations Applied
- Iteration 1: raised default `max_repeated_tool_signature` (3 -> 5)
- Iteration 2: raised default `max_repeated_state_signature` (4 -> 8)
- Iteration 3: raised default `max_repeated_tool_signature` again (5 -> 8)
- Continuation iteration 1: count repeated-tool signature only on new execution records.
- Continuation iteration 2: include retry/plan/step/todo progress counters in state signature.
- Continuation iteration 3: broaden Ollama transient retry markers and reduce eye model resource profile.

## Current Blocker
Real-world Digikala extraction remains unstable and nondeterministic in this environment due:
- intermittent `aria-eye` runner failures (`status code: 500`, resource/internal error),
- planner exhaustion (`max_plan_attempts_exceeded`) in some runs,
- long-horizon execution timeout in timeboxed run.

## Status
BLOCKED
