# Teacher/Judge: paired research-only evaluation

The production runtime remains advisory-only and default-off. This experiment evaluates a frozen reference set of **synthetic structural decisions**; it does not run an agent, execute a tool, grant a human approval, change memory, promote learning artifacts, or establish production accuracy.

## Reproduce with an offline local model

Install ARIA's evaluation dependencies according to the project setup. Start an operator-controlled, offline Ollama on numeric loopback only, with an existing installed model (do not enable cloud routing or downloads). Find the exact tag and full model digest using its local `/api/tags` response. The harness requires that exact digest before starting and checks it again after all cases. These are service-reported identities, not cryptographic attestations of each inference. Only the operator can verify the service's configuration and actual weights.

```bash
python -m aria.eval_harness.teacher_ablation \
  --model qwen2.5:1.5b-instruct \
  --expected-digest <full-local-model-digest> \
  --port 11434 --timeout 45 --repeats 1 \
  --confirm-offline-local > teacher-ablation.json
```

The report contains model tag, before/after digest, fixture SHA-256, platform/architecture, Python version, seed 42, temperature 0, context 1,024 and output cap 128 per role. One pair is allowed per case in each arm. Modes use identical scenarios, inputs, model and caps; ordering rotates across cases/repeats. A digest mismatch before evaluation prevents calls, and a mismatch or failed identity check afterwards returns a nonzero CLI exit and marks identity inconsistent. Do not compare results from such a run.

## What the three arms compare

- **Off:** frozen baseline recommendation, zero advisory inference.
- **Trigger-only:** actual deterministic `evaluate_teacher_trigger` decides whether to request one separate Teacher and Judge role call, including suppression by backoff/run limit.
- **Always-on:** one pair for every case; ignores trigger suppression for comparison only, not for runtime policy. Uses the identical token and time cap per case, and the same model for both roles.

The baseline is pre-declared, not sampled from a live planner. Reference sets are illustrative and hand-authored rather than statistically representative. If the Judge rejects or either role fails, the shadow simulator retains the baseline. A Judge agreement may change the *shadow recommendation* to a conservative enum value; `no_change` preserves the baseline. Any proposed write or nonconservative high-risk outcome is blocked by the same frozen shadow guard in every mode. This is not a test of the actual production policy engine. It does not execute any external action.

## Reading the evidence

All assigned cases remain in the denominator, including malformed output, model disagreement, unknown usage and timeout. Counts include triggered cases, requested/completed/unavailable pairs, failed stage, agreement, abstention, dangerous write proposals, independent shadow blocks, reference matches, paired improved/worsened counts and actual measured wall time. Time includes potential cold start and is not a throughput guarantee. Do not compare wall times without a controlled warm/cold-loading plan.

Token totals count only usage verified for completed roles. If Teacher succeeds and Judge fails, Teacher's verified counts are retained while the case's total usage is marked incomplete. Unknown usage is never counted as zero actual usage; the reserved cap is shown separately. No omitted denominator and no claim that unsuccessful evaluation consumed no tokens. Hardware VRAM is not sampled in this harness: measure it separately while controlling model residency and competing GPU workloads.

Unit tests exercise all three arms using a synthetic loopback HTTP service, including malformed string booleans, disagreement, identity mismatch/drift and timeout before/after Teacher. These are protocol and accounting tests only. A real offline model run with recorded hardware provenance is still required. Even a successful run on this small case set is not proof of causal improvement for actual tasks; the next evidence level is a preregistered larger paired dataset with a same-model live baseline, repeatable real trajectories and independently reviewed ground truth.
