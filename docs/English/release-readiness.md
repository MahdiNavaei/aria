# ARIA first-preview readiness

**Decision: not ready to release.** This is an evidence ledger, not a release
certificate. The latest fully settled source checkpoint is
[`a97d40b`](https://github.com/MahdiNavaei/aria/commit/a97d40b1a546807b4744a8e7b5345d0dd10e3ba4).
The development branch remains an open [draft PR](https://github.com/MahdiNavaei/aria/pull/1).
The original main revision `4c112fc` has not been merged, tagged, or replaced.
The follow-up compatibility-lockfile and CI job changes were also verified in
[CI at 1cb5a29](https://github.com/MahdiNavaei/aria/actions/runs/52670025461):
1,989 unit and 294 integration tests passed; the new frontend-quality job
passed both npm audits, all 45 frontend tests and the production build.
All 15 workflows settled (12 passed, three failed). A subsequent exact-byte
scenario recovery below is awaiting new-head CI; release is still blocked.

## Verified CI at a97d40b (2026-12-30)

All 15 PR workflows finished: 12 passed and three failed. The original
release gate remains skipped, and the production-readiness review is not an
override of required security checks.

| Gate | Observed result |
| --- | --- |
| [Unit tests](https://github.com/MahdiNavaei/aria/actions/runs/52667178784/job/162989479662) | 1,989 passed, 3 skipped, 0 failed |
| [Integration tests](https://github.com/MahdiNavaei/aria/actions/runs/52667178784/job/162989479581) | 294 passed, 2 skipped, 0 failed |
| [End-to-end workflow](https://github.com/MahdiNavaei/aria/actions/runs/52667178737) | 17 passed, 8 skipped, 8 deselected; configured test scope only |
| [Dependency review](https://github.com/MahdiNavaei/aria/actions/runs/52667178717/job/162989480124) | Passed after correcting the two moderate minimatch advisories |
| [Phase 6 learning](https://github.com/MahdiNavaei/aria/actions/runs/52667178796), [Phase 9 product readiness](https://github.com/MahdiNavaei/aria/actions/runs/52667178762) | Both now pass configured tests and parity; the nested signing check explicitly permits missing signing configuration and is not production-signature acceptance |
| [Production readiness review](https://github.com/MahdiNavaei/aria/actions/runs/52667178761) | Workflow passed, but does not override the failed release/security gates |
| [Phase 4](https://github.com/MahdiNavaei/aria/actions/runs/52667178727), [Phase 5](https://github.com/MahdiNavaei/aria/actions/runs/52667178717) | Required gates failed: genuine production signing configuration is missing; Scorecard aggregate checks now pass |
| [Static analysis and pre-commit](https://github.com/MahdiNavaei/aria/actions/runs/52667178784) | Failed: frozen scenario integrity and unresolved historical pre-commit findings |

The exact a97d40b source separately passed 294 integration tests (2 skipped,
zero failed, 41.74 seconds) against independent real Redis, Kafka and Qdrant
instances on loopback with an actual Kafka admin handshake. Phase 5 CI
confirmed no broken Python requirements. A real Chromium test exercised
separate task-owned browser contexts and scope denial for shared physical
desktop/IDE execution; local non-API adapters remain available.

## Functional evidence and boundaries

| Area | Observed evidence | Remaining acceptance |
| --- | --- | --- |
| API identity, task lifecycle, history and HITL | Real configured credentials, independent owner/task binding, cross-principal denial, terminal reconnect, and exact pending approval regressions; full integration suite passed | Independent production deployment and multi-worker isolation |
| Browser/Eye/Hand | Real Chromium 158, separate concurrent task contexts/cookies/local storage/screenshots, independent streams, scoped UIRef stores, cleanup on completion; controlled interception of synthetic HTML | Complete browser egress enforcement and generic vision grounding, external websites, dedicated Windows desktop/IDE runtime |
| Planning and cognition | Actual local CPU Qwen3 4B generated a parsed structured navigate/extract plan on 2311753; real graph with Redis and controlled Chromium fixture on 4fded26 passed HITL before action and persisted 28 events | Broad planning quality, recovery under real external site behavior, real GPU and long-horizon runs |
| Visual perception | Actual local Qwen3-VL 4B Instruct identified four labels in one synthetic scene on 8ce4295; invalid coordinates rejected, some in-range boxes inaccurate; thinking model produced no usable answer and failed safely | Reliable coordinate grounding, quantitative accuracy and real desktop/model hardware acceptance |
| Memory | Actual pinned Tooka-SBERT-V2-Large CPU embeddings (1,024 dimensions), Mem0 and Qdrant semantic/episodic isolation and owner-checked updates on 499f533c using synthetic inputs and infer=False | Legacy migration, real inference-driven memory admission and broad retrieval quality |
| Voice | Actual pinned faster-whisper-large-v3 CPU int8 transcribed one public Persian FLEURS 13.32-second, ten-word sample, zero word edits on that sample; exact PyAV compatibility fixed | Independent fine-tuned Persian Transformer model, representative WER/latency and GPU tests |
| Infrastructure | Full integration suite on a97d40b independently passed with real loopback Redis 7.2.4, Kafka 3.9.1, and Qdrant 1.16.2; actual MCP stdio protocol regression and durable SQLite runtime state concurrency on earlier sources | Production HA/remote telemetry, dedicated per-tenant execution and external-integration tests |
| Job preparation | Persisted owner-bound draft preview and fingerprint, expiring exact approve/reject, restart and concurrent-decision tests; responsive review flow with synthetic job/profile | External application submission remains blocked; approval is not submission |
| Frontend | Real Node 20/npm 10, 34 Node + 11 Vitest tests, production Next build and zero findings in the frontend npm audit (all and production-only); real a97d40b Chromium desktop/mobile authenticated fixture, Persian RTL and no horizontal overflow | Complete live task interaction and usability review |
| Vendor and learning | Four immutable vendor pins actually materialized; focused Teacher/Judge/quarantine and policy tests, Phase 6.1 CI passed | Real compatible vendor execution, licensing, vulnerability remediation and live safe learning; no production promotion claim |
| Benchmarking | Current scoped CPU model measurements above are genuine; frozen historical benchmark remains separate | Original June benchmark raw evidence unavailable, no substitute scores or synthetic historical data |

See [runtime boundary](../engineering/security-runtime-boundary.md),
[memory scope](../engineering/memory-scope-v2.md),
[vision safety](../engineering/vlm-perception-readiness.md), and
[local speech models](../engineering/stt-model-integrity.md).

## Required next steps (no waiver)

1. Verify the restored original frozen scenario source in the new-head CI.
   The original script was recovered from the owner's local Git history;
   its raw bytes match the existing SHA-256. No checksum or historical
   evidence was changed. The actual Windows scenario run remains unverified.
2. Resolve historical formatting, type/lint, malformed JSON artifacts and
   secret-scan findings without destroying original evidence or weakening
   pre-commit controls. Original evidence must remain traceable.
3. Review the known upstream vulnerability findings below before vendor
   activation or distribution. Authentic pinned-commit Scorecard results are
   now archived and bound to the contract; passing the aggregate threshold
   is not a vulnerability clearance.
4. Configure genuine production signing/provenance and verify signatures. Test
   fixtures and missing-secret waivers are not production credentials.
5. Establish and verify the actual network boundary for redirects, frames,
   subresources, WebSockets and DNS; provide separate user runtimes for
   physical desktop, IDE/MCP and host filesystem access.
6. Verify fresh production install, Windows/GPU runtime, supported vendor
   workflows, representative VLM/STT accuracy, live learning and required
   release gates. Re-run exact-head CI and security checks.

The source is a development candidate, not an accepted production product.

## Upstream Scorecard evidence (2026-12-30)

The [Vendor Scorecard Evidence workflow](https://github.com/MahdiNavaei/aria/actions/runs/52665756407)
ran the official OpenSSF Scorecard v5.7.0 binary, verified against the release
SHA-256, with a read-only GitHub token. The result identity matched each
immutable vendor commit and the tool commit. Each scan assessed nine checks
supported for a pinned commit, not every current-repository governance check.
The archived reports were extracted from the four workflow artifacts after
their ZIP digests matched GitHub's published artifact digests.

| Vendor | Aggregate / 10 | Vulnerabilities check | Open findings |
| --- | ---: | ---: | ---: |
| [AIHawk](../../evidence/vendor-scorecard/aihawk.json) | 7.6 | 9 | 1 |
| [Skyvern](../../evidence/vendor-scorecard/skyvern.json) | 5.5 | 0 | 13 |
| [browser-use](../../evidence/vendor-scorecard/browser-use.json) | 7.2 | 9 | 1 |
| [OpenAdapt](../../evidence/vendor-scorecard/openadapt.json) | 7.0 | 0 | 20 |

The original aggregate minimum remains 5.0. All four measured aggregates
meet it. The gate now checks raw report digests, repository/commit identity,
tool version and supported check coverage. Missing, mismatched and
inconclusive evidence still fails closed. The vulnerability findings above
are the upstream tool's reported counts, not a local exploitability or
severity assessment. Do not treat successful aggregate checks as approval
to run, redistribute or enable the affected vendor runtimes. Their
dependency mapping, remediation and isolation remain required.

## Role-aware frontend evidence

The follow-up UI patch exposes only server-verified administrator membership
through authenticated principal introspection. Ordinary users do not mount
administrator-only pages or request global metrics/features; instance-wide
controls are not labeled as personal controls. External job submission remains
disabled and shared desktop/IDE actions are unavailable in API task scopes.

With a production Next.js build and real Chromium 158, a running local API
and real Redis, two synthetic authenticated principals (one administrator
and one ordinary member) each created an independent non-executing task.
The member's desktop 1440px and Persian RTL 390px/320px views had no page
errors, horizontal overflow, foreign task display, or global metrics/analytics
requests. Direct navigation to an administrator-only page returned the
access notice without mounting the page. The administrator retained system
navigation; settings accurately described the external submission block.
All 34 Node and 11 Vitest tests and the production build passed. This is
a real application fixture with synthetic task data; it does not establish
external site interaction, GPU inference or complete multi-tenant isolation.

## Detailed vendor dependency triage

The second [detailed Scorecard workflow](https://github.com/MahdiNavaei/aria/actions/runs/52667178742)
completed all four jobs. Its four original ZIP digests matched GitHub's
published artifact digests. The exact upstream pins, scores, and counts match
the bound evidence above, with 35 total findings across the four scans and
31 unique advisory IDs when deduplicated. All 31 official OSV records were
retrieved and mapped to package names and affected version ranges. These are
advisory references, not 35 distinct vulnerabilities in ARIA or proof of
exploitability. Some are unmaintained-dependency notices rather than CVEs.

| Vendor | Examples of affected package families in retrieved records |
| --- | --- |
| AIHawk | chrono (unmaintained notice) |
| Skyvern | Axios, MCP remote, PostCSS selector parser, Pillow, Brotli/pyarrow, LiteLLM, Bleach, minimatch, cron parser, semver, parse5 |
| browser-use | Pillow |
| OpenAdapt | Docutils, Pillow, Vite, Transformers, orjson, Rust libraries including chrono, glib, tao and zbus |

A comparison against the locally installed ARIA Python QA environment
found Brotli 1.2.1, pyarrow 26.0.1 and Transformers 5.27.1 at versions
outside the retrieved relevant affected ranges. Pillow 13.0.0 remains within
the retrieved [ImageMath advisory](https://osv.dev/GHSA-rr9w-vmjp-9cg9);
the retrieved record includes no fixed release and PyPI currently reports
13.0.0 as latest. Direct ImageMath usage was not found in ARIA source/tests;
transitive reachability and safe mitigation are unverified. Keep this as an
open dependency risk; do not infer safety from JavaScript audits.

The root compatibility lockfile was separately found to have seven npm
audit findings (one critical, four high, two moderate), despite the actual
frontend lockfile passing its audit. The root lock was refreshed within its
existing version constraints, with no force upgrade and no frontend package
change. The clean root dependency install on Node 20.20.2/npm 10.9.11
resolved Next 16.5.3, semver 7.8.6, sharp 0.35.6, React/ReactDOM 19.2.4.
Both root audits (all and production) reported zero, and actual Next/ReactDOM
imports and a real sharp PNG generation succeeded. The application still
uses the separate `frontend/` project, not the root compatibility lockfile.
A dedicated required CI job now audits both lockfiles, tests all frontend
tests, and builds the production frontend independently of the frozen
scenario static check. This validates the configured JavaScript checks only.

No vendor was enabled, rebuilt, redistributed or declared safe based on these
records. Actual pinned lockfile reachability and license/compatibility
review remain required for any vendor deployment.

## Historical scenario integrity recovery (2026-12-30)

The original source of `scripts/e2e/run_windows_real_world_scenarios.py`
was found in the repository owner's local ARIA Git history, in baseline
commit `318605bf9c7af9236863e4b3b26795a077ea95fc` (2026-02-12).
The original blob `772a65463c79c59fc771ad1a41b27e76bf32d1fa` is exactly
54,625 bytes with SHA-256
`bd42fdc574cd678092c361960678d57fea65d89380f17e64abaa71f0acd512e4`,
matching the unchanged historical integrity contract. The later blob
`ad8c174d360a8f3d8e1046d956ab56310074f0a1` differed only by changing
`WorkFinderScenarioOutputs` to `ARIAScenarioOutputs` in the default output
folder. The original blob was restored byte-for-byte; the historical
checksum was not changed. This restores provenance, not proof of a new
Windows or live-model execution. The static check and all other release
gates must still be verified on the resulting commit.


## Windows scenario entry point

Use the ARIA-branded launcher for supported runs:

`python scripts/e2e/run_aria_windows_scenarios.py`

It forwards supported arguments to the byte-preserved historical runner and
chooses `~/Desktop/ARIAScenarioOutputs` unless `--output-dir` is supplied.
The historical file and its SHA-256 manifest remain unchanged; its legacy
`WorkFinderScenarioOutputs` default is retained for provenance. The launcher
has no verified real Windows runtime result in this preview.

### Learning-artifact signing integrity

The preview now uses a versioned HMAC envelope binding immutable artifact content,
algorithm, key reference, source attribution and the registered payload digest.
The self-referential signature metadata is excluded from the signed body, but the
embedded signature and sidecar must agree. Verification runs on the persisted
record and again before staged/final promotion. Existing malformed, partial,
legacy raw-file signatures, wrong keys and tampered artifacts fail closed and
are not overwritten. For a legacy or interrupted signing pair, keep the original
evidence; review it out of band and propose a new artifact version through the
normal approval gates. Do not copy a previous signature or re-sign automatically.
This is scoped local learning-artifact integrity, not a public release signature
or a claim that the on-disk registry is tamper-proof against an actor with full
filesystem access. Production key custody, supply-chain/release attestation,
Windows runtime and crash/distributed persistence validation remain separate
open gates. Existing configured break-glass authorization is unchanged.

## Historical credential disclosure (2026-12-30)

An independent all-files secret scan found an exposed Together API credential in
six historical Docker inspection and Compose configuration reports. All exact
occurrences were redacted in the development working tree; inspection JSON was
reparsed and the remaining historical bytes verified unchanged. An exact-value
scan of the tracked development tree found no remaining match. This does not
remove the exposed value from existing commits, forks, caches, or the unchanged
main branch, and does not establish whether the credential is active. The owner
was notified to revoke and replace it. Credential rotation and any coordinated
history remediation are separate from release acceptance; no live credential was
used to test activity.


## Docker image promotion boundary

Automatic Docker Hub publication is disabled. The tag-triggered workflow in
`.github/workflows/build.yml` now validates a Docker build only; it does not
log in to a registry or push an image. The separate tag-triggered attestation
workflow attests and verifies the Python wheel and source archive only. It does
not attest or promote a container image.

Do not publish or manually push a Docker image from this branch. Container
promotion requires a reviewed workflow that builds the exact source, verifies
a trusted container-image attestation against the repository, signer workflow,
source commit and tag, then promotes only that verified digest. That workflow
does not exist yet. No production registry credentials or promotion job are
configured here. Tag protection, workflow review and a real signed release
acceptance run remain required.
