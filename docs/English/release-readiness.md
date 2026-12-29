# ARIA preview: capability and release readiness

This is a checkpoint-specific status report. “Implemented” means code exists; it does not mean the latest branch passed end-to-end tests.

| Area | Status | Evidence still required |
| --- | --- | --- |
| API authentication and owner isolation | Implemented | Re-run current-head tests for missing credentials, two principals, task/history/HITL ownership |
| WebSocket auth and reconnect | Implemented | Current-head browser handshake, reconnect, and stale-session isolation |
| Job search, extraction, matching, cover-letter generation | Implemented with configured dependencies | Provider integration and user-profile ownership checks |
| Draft review | Durable Redis-backed owner/task-bound preview, fingerprint, expiring one-time approve/reject, idempotent retry and recovery | Current-head unit, ASGI, real Redis restart and concurrent-decision tests |
| External application submission | Blocked | Safe per-principal browser context, request-bound approval consumption, and observable success evidence |
| Policy Wall | Implemented; earlier focused suite passed | Current-head red-team and policy tests |
| Vendor bootstrap | Exact pin materialization verified on earlier source | Adapter compatibility and redistribution review |
| Mem0 | Local-first asset provisioning, scope-v2 retrieval, owner-checked updates, and matching Qdrant dimensions; scoped local Persian embedding + real Qdrant proof | Final-head re-run, actual live LLM inference and audited migration of old records |
| Frontend | Earlier clean Node 20/npm 10 install, tests/build and Chromium smoke passed | Re-run current-head clean install/build and draft interaction browser checks |
| Local models, desktop, learning admission, replay and phase reports | Tested CPU Tooka-SBERT embedding and scoped memory retrieval; real Kafka/Redis integration on earlier head; desktop remains an explicit optional extra | Real reasoning/VLM/STT inference, Windows/desktop runtime, and production learning/replay/load acceptance |
| Release | Not ready | Current CI, signing, dependency review, SAST triage, official Scorecard evidence, and real D8/D9 evidence if required |

## Current verification boundary

The release-preparation branch has scoped evidence, not release acceptance.
At source revision 0969cc43bc6c8735d17ab5fc112ce023027dca0d, 61 focused unit
tests passed and a controlled real Chromium/Redis browser fixture demonstrated
approval before navigation and evidence capture. Its target was intercepted
synthetic HTML, not a real third-party submission or live VLM. On the same
source, 14 integration tests passed using Apache Kafka 3.9.1 and Redis 7.2.4
on loopback; a real Qdrant 1.16.2 vector query used synthetic vectors and
an explicit owner filter.

The follow-up memory and packaging patch has scoped test evidence: a real
Tooka-SBERT-V2-Large model snapshot (revision
b59682efa961122cc0e4408296d5852870c82eae), local CPU embeddings of length
1024, real Mem0 2.2.1 / Qdrant 1.16.2 semantic and episodic retrieval and
owner-checked update. The test seeded synthetic phrases with Mem0 infer=False,
disabled external sockets in the harness, and did not invoke an LLM. No
model-quality or production performance claims follow from these checks.
The patch also resolves a fresh isolated headless dev/safety install with
preinstalled CPU PyTorch, explicit spaCy provisioning and a clean pip check;
162 focused memory, learning, desktop-fixture and Ollama tests passed with
learning enabled for the test only. Mem0 reported that optional BM25 keyword
search was disabled; hybrid search quality is not verified.
See [Memory scope v2](../engineering/memory-scope-v2.md) for the deliberate
legacy-data migration boundary.

GitHub Actions runs on 0969cc4 were still queued when checked; no current green
CI result is confirmed. The prior README historical test count is not a
current result. This preview is not production-ready. Draft approval records
review only; no application is submitted to an external site.
