# Model Runtime Blocker

## Status

**Externally blocked; no guardrail bypass applied.**

| Timestamp (UTC) | ARIA client | Requested model | Observation | Guard limit | Outcome | Proposal emitted |
|---|---|---|---|---:|---|---|
| 2026-08-11T02:56:22Z | `OllamaClient` via `get_llm_client()` | `qwen2.5-coder:3b` | CPU 66.1%; GPU 100.0% | CPU/GPU ≤70.0% | `OllamaTransientError` after the 20 s admission wait | No |
| 2026-08-11 (subsequent guard audit) | `LocalInferenceResourceGuard` | N/A | Sampling command did not return within the external 30 s diagnostic bound | GPU signal required | Fail closed; no model request issued | No |

The canonical first admission record is append-only and hash-verified at
`research/ist2026/artifacts/raw/phase3_brain_availability.jsonl`. It is not a
behavioral run and is excluded from all Phase 3 comparative metrics.

## Required external condition to resume

The configured ARIA guard must admit a request with CPU and GPU telemetry both
at or below 70%. The research workflow must not lower, disable, or bypass this
threshold, and must not call Ollama outside the ARIA client.
