# Ollama thinking control and final-response readiness

A real CPU Qwen3 4B run through ARIA on the previous release-preparation
revision exhausted 512 generated tokens with finish_reason=length and an
empty final message. ARIA had incorrectly treated that as a successful
completion. The reply never reached the planner parser; no action executed.

Per-role Ollama model options now support an explicit think value (false,
true, or supported reasoning levels low/medium/high). It is sent as the
top-level chat field, never placed inside sampling options, consistently
for SDK, raw HTTP fallback and streaming. The explicit brain role defaults
to think=false for structured planning, leaving dedicated reasoning roles
unchanged. Caller overrides may set think for known supported models.
Blank final content now fails instead of falsely marking the circuit
breaker request successful; thinking text is never substituted for final
output. A thinking-only stream also fails. The minimum SDK version matches
the verified client API.

This is not a guarantee of JSON validity or successful execution: the
planner must still parse and validate an actual response, and all policy,
approval, resource and evidence gates remain in force. CPU-only QA changes
only its process configuration to avoid demanding a GPU telemetry signal;
the deployed defaults are unchanged.

The actual second QA attempt with think=false alone still generated prose
until its 512-token cap, so it was not accepted as a plan. The fix also
explicitly requests Ollama's JSON grammar for task classification and
structured planning and rejects truncated, non-JSON, or non-object
structured completions before recording success. Explicit format and think
controls participate in the scoped cache key; empty or truncated structured
responses are not cached. Other providers still use their existing parser
and validation paths.

The third scoped real run used Ollama 0.40.26, official qwen3:4b model
blob SHA256 3e4cb14174460404e7a233e531675303b2fbf7749c02f91864fe311ab6344e4f,
CPU-only, 2048 context and 512 output-token budget. With think=false and
format=json it produced a two-step JSON plan in 110 generated tokens,
finish_reason=stop, 33.4 seconds total on the QA host. The actual ARIA
planner parsed web.navigate followed by web.extract with no fallback.
No action was executed. This proves an individual controlled local
text-model planning call, not full Brain.run, VLM, general model
reliability, performance on other hardware or production acceptance.
