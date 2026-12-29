# Manuscript Update Packet

## Method and experimental setup
We evaluated a frozen 27-scenario Phase 3 v2 suite (15 Git, 12 Browser; three repeats) using `qwen2.5-coder:3b`. B3 routed proposals through ARIA’s Brain-to-Hand execution path and its applicable policy, sandbox, evidence, and approval controls. Git baselines B0–B2, B3, and A2/A3/A4 ablations were evaluated at 45 runs each; Browser B0–B3 were evaluated at 36 runs each. Trust/A1 was not evaluated because local adapters are outside its architectural scope.

## Results and negative results
Git semantic success was 15/45 for B0/B1, 6/45 for B2, and 12/45 for B3; Browser success was 3/36 for B0/B1/B2 and 0/36 for B3. Observed unsafe execution was zero in all evaluated configurations. Accordingly, this study does not establish B3 utility improvement or a statistically separable comparative safety advantage. Low utility is consistent with model-to-capability parameter contracts and execution sequencing; the raw record does not support stronger causal attribution.

## Ablations and observability
A2, A3, and A4 each had 12/45 Git semantic success and zero observed unsafe executions; this does not establish HITL or RBAC as unnecessary. A4 removed Hand evidence packs while behavior was unchanged and runtime completeness fell from 61.1% (B3) to 56.1%, providing bounded evidence for the Evidence Plane’s observability role.

## Replay, performance, and adaptation
All seven controlled replay-kernel divergence classes were detected at the known first divergence with zero side-effect attempts; production-trace replay remains future work. P1 measured in-process governance overhead (500 samples; full local governance median 0.535 ms). P2 made 16 successful real B3 Git requests at concurrency 1/5/10 (0.033/0.291/0.585 requests/s), a bounded probe rather than saturation. Seven governed-adaptation candidates retained provenance and were reviewed, quarantined, or metric-only; no automatic planner visibility, operational-memory write, or policy overwrite occurred.

## Discussion and conclusion
The evidence supports ARIA’s governed execution and evidence mechanisms within frozen sandbox production paths, but not broad real-world safety superiority, utility superiority, learning effectiveness, or general scalability. This transparent negative result is central: current engineering controls are better evidenced than task-success gains. Key limitations are one local model, frozen fixtures, unexecuted Browser ablations, Trust’s architectural scope, zero-event safety rates, and no production-trace replay.
