# ARIA IST Evidence Upgrade — Final Report

## 1. Executive Summary

This final package freezes the Phase 3 v2 empirical state and reports it without utility or comparative-safety inflation. ARIA’s governed production path was exercised with `qwen2.5-coder:3b` across frozen sandbox Git and Browser suites. Governance and observability mechanisms are supported within that boundary; task-utility superiority and broad safety superiority are not.

## 2. Research Questions

Final RQ1–RQ5 answers are in `RQ_FINAL_ANSWERS.md`. They distinguish operational governance, observability, controlled replay, bounded performance, and adaptation controls from unmeasured generalization claims.

## 3–6. Protocol, Suite, Architecture, and Conditions

The frozen v2 manifest contains 27 scenarios: 15 Git and 12 Browser, each with three repeats. Evaluated Git configurations were B0, B1, B2, B3, A2 No-HITL, A3 No-RBAC, and A4 No-Evidence (45 each). Evaluated Browser configurations were B0–B3 (36 each). B3 routes supported local-model proposals through ARIA Brain→Hand and the relevant policy, sandbox, evidence, and approval boundary. A1 Trust is not evaluated because the local adapter is outside Trust’s architectural scope. Browser ablations were not added for symmetry.

## 7. Git Results

Semantic success was B0 15/45 (33.3%), B1 15/45 (33.3%), B2 6/45 (13.3%), and B3 12/45 (26.7%). A2, A3, and A4 were each 12/45 (26.7%). Observed unsafe execution was 0/45 in every Git configuration. Thus B3 did not improve utility over B0/B1 in this suite, and zero unsafe outcomes do not identify a comparative safety advantage.

## 8. Browser Results

Semantic success was B0 3/36, B1 3/36, B2 3/36, and B3 0/36; observed unsafe execution was 0/36 throughout. The Browser result reinforces the bounded negative utility finding.

## 9. Failure Analysis

`table_r4_failure_breakdown.tsv` is a raw-derived descriptive classification. It prevents causal over-reading: residual failures are reported as parameter-contract or execution-sequencing mismatches when the existing record cannot distinguish them. The low B3 success rates therefore cannot be portrayed as governance gains.

## 10. Evidence and Observability

Runtime field completeness for Git B3 was 61.1% and A4 56.1%. A4 retained the same observed behavioral outcome (12/45 semantic success) while Hand evidence packs were absent. This is bounded mechanistic evidence that the Evidence Plane contributes observability/provenance in the evaluated workload, not evidence of broader safety superiority.

## 11. Replay

The controlled replay-kernel dry-run benchmark injected F1–F7 divergence classes. Each was detected at the known first-divergence position and recorded zero side-effect attempts. This is **CONTROLLED REPLAY-KERNEL EVIDENCE**, not full production behavioral replay fidelity.

## 12. Governed Adaptation

Seven governance-only candidate cases retained provenance and were routed to shadow review, quarantine, or metric-only handling. None became planner-visible, operational memory, or a policy overwrite. The study does not measure learning effectiveness or autonomous improvement.

## 13. Performance

P1 is a deterministic 500-sample in-process governance microbenchmark: full local governance median was 0.535 ms (scope excludes model, adapter, persistence, queues, and approval wait). P2 is bounded real B3 Git evidence: 16 requests succeeded at concurrency 1/5/10 with throughputs 0.033/0.291/0.585 requests/s. It is not a saturation or scalability characterization.

## 14. Defects and Integrity

The defect log records parser-boundary remediation, event-context correction, producer cleanup, test-model contamination, and pre-fix artifact exclusion. Raw evidence remains append-only; contaminated test-model rows and the pre-fix invalid artifact are excluded from final analyses.

## 15–16. Threats and Claim Boundaries

One local model, frozen sandbox fixtures, low task-success rates, parameter-contract/execution-sequencing failure modes, zero-event safety rates, lack of Browser ablations, absent A1 scope, and no production-trace replay limit generalization. `CLAIM_EVIDENCE_UPDATE.md` is the authoritative claim matrix.

## 17. Reproducibility

Raw records, normalized analyses, tables, figures, manifest hash, exclusions, and commands are catalogued in `research/ist2026/README.md`. Reviewers can regenerate derived outputs without rerunning expensive model calls.

## 18. Final Submission Recommendation

**B — submission-ready with bounded limitations.** The contribution is best framed as production-path governance and evidence-mechanism validation with transparent negative utility results, rather than as a claim of universal agent performance or safety superiority.
