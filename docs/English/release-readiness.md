# ARIA first-preview readiness

**Decision: not ready to release.** This is an evidence ledger, not a release
certificate. The source under review is
[`c443288`](https://github.com/MahdiNavaei/aria/commit/c4432885212c3d6a61cc3de6af5a9484019d9351).
The most recent completed full CI checkpoint below is the same source.
The development branch remains an open [draft PR](https://github.com/MahdiNavaei/aria/pull/1).
The original main revision `4c112fc` has not been merged, tagged, or replaced.

## Verified CI at c443288 (2026-12-30)

| Gate | Observed result |
| --- | --- |
| [Unit tests](https://github.com/MahdiNavaei/aria/actions/runs/52661697972/job/162971361866) | 1,981 passed, 3 skipped, 0 failed |
| [Integration tests](https://github.com/MahdiNavaei/aria/actions/runs/52661697972/job/162971361940) | 293 passed, 2 skipped, 0 failed |
| [End-to-end workflow](https://github.com/MahdiNavaei/aria/actions/runs/52661697918) | 17 passed, 8 skipped, 8 deselected; configured test scope only |
| [Dependency review](https://github.com/MahdiNavaei/aria/actions/runs/52661698104/job/162971361212) | Passed after correcting the two moderate minimatch advisories |
| [Phase 0](https://github.com/MahdiNavaei/aria/actions/runs/52661697917), [replay](https://github.com/MahdiNavaei/aria/actions/runs/52661697887), [observability](https://github.com/MahdiNavaei/aria/actions/runs/52661697923), [Phase 6.1](https://github.com/MahdiNavaei/aria/actions/runs/52661698093), [Phase 10](https://github.com/MahdiNavaei/aria/actions/runs/52661697960) | Passed configured workflows; not production load/soak or live-model acceptance |
| [Production readiness review](https://github.com/MahdiNavaei/aria/actions/runs/52661697968) | Workflow passed, but does not override the failed release/security gates |
| [Phase 4](https://github.com/MahdiNavaei/aria/actions/runs/52661698074), [Phase 5](https://github.com/MahdiNavaei/aria/actions/runs/52661698104), [Phase 6](https://github.com/MahdiNavaei/aria/actions/runs/52661698081), [Phase 9](https://github.com/MahdiNavaei/aria/actions/runs/52661697903) | Required gates failed: signing, upstream Scorecard and propagated parity |
| [Static analysis and pre-commit](https://github.com/MahdiNavaei/aria/actions/runs/52661697972) | Failed: frozen scenario integrity and unresolved historical pre-commit findings |

The full release gate was skipped because prerequisites failed. On c443288, focused unit tests confirmed API scope blocks physical-desktop and IDE
adapter access and leaves the configured CLI adapters available. A controlled
real Chromium test exercised browser/ML adapters with the default adapter list.
Phase 5's scanner and ARIA dependencies are now resolved in one transaction
and checked with `pip check`; the previous CI had conflicting OpenTelemetry
packages from sequential installs. Local resolution and package consistency
were checked. [CI Phase 5](https://github.com/MahdiNavaei/aria/actions/runs/52661698104/job/162971361663) confirmed no broken Python requirements; security gates still fail for missing signing and vendor scores.
The exact c443288 source also passed 293 integration tests (2 skipped,
zero failed, 38.74 seconds) against independent real Redis, Kafka and Qdrant
instances on loopback with an actual Kafka admin handshake.

## Functional evidence and boundaries

| Area | Observed evidence | Remaining acceptance |
| --- | --- | --- |
| API identity, task lifecycle, history and HITL | Real configured credentials, independent owner/task binding, cross-principal denial, terminal reconnect, and exact pending approval regressions; full integration suite passed | Independent production deployment and multi-worker isolation |
| Browser/Eye/Hand | Real Chromium 158, separate concurrent task contexts/cookies/local storage/screenshots, independent streams, scoped UIRef stores, cleanup on completion; controlled interception of synthetic HTML | Complete browser egress enforcement and generic vision grounding, external websites, dedicated Windows desktop/IDE runtime |
| Planning and cognition | Actual local CPU Qwen3 4B generated a parsed structured navigate/extract plan on 2311753; real graph with Redis and controlled Chromium fixture on 4fded26 passed HITL before action and persisted 28 events | Broad planning quality, recovery under real external site behavior, real GPU and long-horizon runs |
| Visual perception | Actual local Qwen3-VL 4B Instruct identified four labels in one synthetic scene on 8ce4295; invalid coordinates rejected, some in-range boxes inaccurate; thinking model produced no usable answer and failed safely | Reliable coordinate grounding, quantitative accuracy and real desktop/model hardware acceptance |
| Memory | Actual pinned Tooka-SBERT-V2-Large CPU embeddings (1,024 dimensions), Mem0 and Qdrant semantic/episodic isolation and owner-checked updates on 499f533c using synthetic inputs and infer=False | Legacy migration, real inference-driven memory admission and broad retrieval quality |
| Voice | Actual pinned faster-whisper-large-v3 CPU int8 transcribed one public Persian FLEURS 13.32-second, ten-word sample, zero word edits on that sample; exact PyAV compatibility fixed | Independent fine-tuned Persian Transformer model, representative WER/latency and GPU tests |
| Infrastructure | Full integration suite on c443288 independently passed with real loopback Redis 7.2.4, Kafka 3.9.1, and Qdrant 1.16.2; actual MCP stdio protocol regression and durable SQLite runtime state concurrency on earlier sources | Production HA/remote telemetry, dedicated per-tenant execution and external-integration tests |
| Job preparation | Persisted owner-bound draft preview and fingerprint, expiring exact approve/reject, restart and concurrent-decision tests; responsive review flow with synthetic job/profile | External application submission remains blocked; approval is not submission |
| Frontend | Real Node 20/npm 10 clean install, 34 Node + 9 Vitest tests, production Next build and zero findings in npm audit (all and production-only) on dc6ab30; prior real Chromium desktop/mobile authenticated fixture, Persian RTL and no horizontal overflow | Final-head re-run, complete live task interaction and usability review |
| Vendor and learning | Four immutable vendor pins actually materialized; focused Teacher/Judge/quarantine and policy tests, Phase 6.1 CI passed | Real compatible vendor execution, licensing, upstream supply-chain score evidence and live safe learning; no production promotion claim |
| Benchmarking | Current scoped CPU model measurements above are genuine; frozen historical benchmark remains separate | Original June benchmark raw evidence unavailable, no substitute scores or synthetic historical data |

See [runtime boundary](../engineering/security-runtime-boundary.md),
[memory scope](../engineering/memory-scope-v2.md),
[vision safety](../engineering/vlm-perception-readiness.md), and
[local speech models](../engineering/stt-model-integrity.md).

## Required next steps (no waiver)

1. Recover and authenticate the original frozen scenario source. The tracked
   script differs from the historical expected SHA-256 even on baseline main;
   updating the checksum without authenticating the source is not acceptance.
2. Resolve historical formatting, type/lint, malformed JSON artifacts and
   secret-scan findings without destroying original evidence or weakening
   pre-commit controls. Original evidence must remain traceable.
3. Produce trustworthy OpenSSF Scorecard results for all four pinned vendors.
   Missing scores are not zero, nor passing scores; the gate must fail closed.
   The separate pinned-CLI Vendor Scorecard Evidence workflow collects raw
   assessments without publishing or changing the policy. Its actual results
   must be reviewed before updating the contract.
4. Configure genuine production signing/provenance and verify signatures. Test
   fixtures and missing-secret waivers are not production credentials.
5. Establish and verify the actual network boundary for redirects, frames,
   subresources, WebSockets and DNS; provide separate user runtimes for
   physical desktop, IDE/MCP and host filesystem access.
6. Verify fresh production install, Windows/GPU runtime, supported vendor
   workflows, representative VLM/STT accuracy, live learning and required
   release gates. Re-run exact-head CI and security checks.

The source is a development candidate, not an accepted production product.
