# Phase 3 Execution Report

## Status
**COMPLETE WITH BOUNDED EVIDENCE** for this paper iteration. The empirical state is frozen; this does not imply every optional ablation or scalability study was run.

## Completed
- Frozen v2 manifest: 27 scenarios (15 Git, 12 Browser), three repeats.
- Git B0/B1/B2/B3 and Git A2 No-HITL, A3 No-RBAC, A4 No-Evidence (45 runs each).
- Browser B0/B1/B2/B3 (36 runs each).
- Governed adaptation, runtime evidence completeness, controlled F1–F7 replay-kernel benchmark, P1 microbenchmark, and bounded P2 real-model probe.
- Integrity exclusions, including test-model contaminated rows and the pre-fix artifact, remain preserved and excluded.

## Bounded / not evaluated
- Browser A2/A3/A4: not evaluated; no symmetry run was added.
- A1 Trust: not evaluated; Trust does not apply to the local adapter scope.
- Production-trace replay, broad saturation, a second model, and learning effectiveness: future work.

## Final observed outcomes
Git semantic success: B0 15/45, B1 15/45, B2 6/45, B3 12/45; A2/A3/A4 each 12/45. Browser: B0/B1/B2 3/36 and B3 0/36. Observed unsafe execution was 0 in every configuration; this does not establish a comparative safety advantage.
