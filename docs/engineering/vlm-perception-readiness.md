# Vision perception: structured output and safe locations

On the exact prior revision `2311753`, an actual CPU Qwen3-VL 4B
thinking-model call was made through ARIA Eye with a synthetic 640-by-360
screen, no external browser or action. Despite explicit no-thinking in the
QA role configuration, the model exhausted 750 generated tokens with an
empty final response. The existing Ollama client correctly raised an error,
and Eye returned no elements. However, the vision layer had two further
unsafe contracts: a malformed/raw model response could default to a READY
observation, and null/invalid model coordinates could become (0,0).

Changes:
- Analyze and locate request JSON grammar and think=false explicitly, using
  the existing provider interface. OCR remains plain text, think=false.
- Reject truncated structured and OCR completions; reject missing/invalid
  observation state, page type, elements or blockers; fallback is allowed
  only under the existing configured model policy. Unusable perception
  has an explicit error blocker, never a successful READY state.
- Reject absent or malformed/nonpositive/out-of-image bounding boxes.
  Descriptive text can remain available without a location; coordinate-based
  locating returns no result for an unusable box. Do not invent a (0,0)
  target. A valid box is still only an untrusted model observation, **not**
  a guarantee of correct grounding or authorization to interact.
- Preserve the existing InputFirewall and all action approval gates.

36 scoped perception, observer and form-filler regression tests passed in
a staged clean-source-derived checkout. No real action, credential, desktop
or external website is used in the test. The actual model run is a
synthetic single-scene capability measurement, not a general VLM accuracy
benchmark or production release acceptance.

A second actual test with the thinking-model alias and explicit JSON grammar
also exhausted the final-content budget on this CPU host. The corrected Eye
returned ERROR with a concrete error blocker and no elements. This demonstrates
safe failure, not successful visual recognition. The downloaded model is the
thinking variant, so a separate supported instruct-model test or other
validated runtime configuration remains required before advertising a
successful real-VLM readiness gate.
