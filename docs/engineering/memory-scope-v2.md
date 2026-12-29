# Memory isolation and Mem0 compatibility (preview)

The previous scope encoding replaced distinct identity characters with underscores.
That could alias records across tenants or users. New MemoryScope keys use
version 2 and lossless delimiter-safe encoding. Empty or padded identities are
rejected rather than mapped to a shared default. The private semantic artifact
scope uses a SHA-256 digest of the complete scope under scoped-v2; the explicit
system artifact layout remains unchanged. Skill, policy and UI reference IDs
are bounded single components with link and containment checks on reads and
writes. Existing scoped-v1 files and Redis/Mem0 records are retained, but
are not read automatically. Recover historical data only after an operator
can attribute each record to its original owner. This is a deliberate isolation
boundary and not a transparent migration. Filesystem validation excludes a
concurrent privileged filesystem adversary.

Retrieval explicitly uses filters/user_id and top_k/limit according to the
Mem0 method signature; unsupported signatures fail closed. Both direct list
and results-object response formats are handled. Malformed results and results
with a mismatching explicit owner are skipped. The episodic update path checks
the actual stored owner before mutation; owner fields cannot be reassigned.
The configured Qdrant vector dimension is taken from the configured embedder,
rather than allowing a conflicting upstream default. An existing collection
with incompatible vector size must be migrated by an operator; it is not
automatically recreated or deleted.

The tests cover identity collisions, legacy isolation, traversal, links,
malformed responses and owner-checked updates. Real model quality, legacy
attribution, distributed filesystem concurrency and cross-host memory
migration remain separate release gates.

Mem0 2.2 and a Qdrant client within one minor version of the shipped 1.16
server are selected for dependency resolution. In default local-first mode,
install the English spaCy model as an explicit provisioning step
(`python -m spacy download en_core_web_sm`) and cache or configure the
complete embedding model before starting ARIA. Mem0's implicit spaCy download
is blocked and its Hugging Face embedder requests local-files-only, without
remote-code execution. The operator can opt into upstream provisioning with
ARIA_MEM0_ALLOW_DOWNLOAD=true. This does not imply a guarantee that every
other ARIA integration is offline or that a user-specified remote provider
cannot send data.

For the default Tooka embedding model, the observed upstream revision is
b59682efa961122cc0e4408296d5852870c82eae. Provision a complete local
snapshot (including tokenizer, pooling configuration and weight file) rather
than only the safetensors weights. Use the resulting local snapshot directory
as the model_name in config/memory.yaml if not using the normal Hugging Face
cache. The preview does not redistribute model weights.

The core headless install no longer pulls GUI/RPA packages, which previously
triggered native evdev builds even on server CI. Desktop and RPA packages
remain available in the explicit desktop extra, including Windows UI
automation. The safety extra relies on the current redis package rather than
the obsolete conflicting redis-py-cluster package, which is not imported
anywhere by ARIA. Headed runtime acceptance remains required.

Opt-in reproduction (start a disposable Qdrant 1.16.x instance on loopback,
install the headless extras and the spaCy model, and provide the complete
local Tooka snapshot):

    python scripts/qa_memory_local.py --model-dir /path/to/verified/snapshot

The standalone harness verifies the weight digest, blocks external socket
connections, uses an isolated history directory and uniquely named Qdrant
collection, seeds synthetic Persian text with infer=False, and removes only
its own test collection. It uses actual model embeddings and scoped ARIA
retrieval/update APIs; it is not a reasoning model, live agent or model-quality
benchmark.

The isolated install also caught Ollama's import-time use of environment
SOCKS proxy settings. The core dependency explicitly includes HTTPX SOCKS
support; ARIA's own configured Ollama SDK clients use trust_env=False,
matching the raw HTTP fallback. Upstream Mem0 provider transport remains
outside this guarantee; configure loopback NO_PROXY at deployment where
applicable.
