# Event Model Extraction - Complete Schema Reference

**Source:** event-model.md (v2, 2026-02-02)

---

## 1. Base Event Envelope Structure (Common to All Events)

### Required Fields (All Events)
- **schema_version** (string): Schema version, e.g., "1.0"
- **event_id** (string): Unique identifier for the event (must be unique within topic)
- **event_type** (string): Type of event (must match topic name, e.g., "hand.execution")
- **produced_at** (string): ISO-8601 UTC timestamp
- **session_id** (string): Identifies a single run (required)
- **trace_id** (string): Identifies a goal/story execution (required)
- **step_id** (string, optional): Logical step in plan (if related to a step)

### Optional Fields (Base Envelope)
- **model_id** (string, optional): Identifier of LLM/VLM model used to generate this output (useful for replay and model version comparison)
- **parent_event_id** (string, optional): For chaining events together
- **execution_id** (string, optional): Actual execution of a capability by Hand (contextual ID)

### Constraints (Base Envelope)
- `produced_at` MUST be UTC
- `event_id` MUST be unique at topic level
- `event_type` MUST match topic name (e.g., hand.execution)

---

## 2. Event Types and Complete Schemas

### 2.1 agent.command
**Topic:** `agent.command.v1`

**Purpose:** Start/stop/pause a run

**Required Fields (in addition to base envelope):**
- **command** (string): One of: "start", "pause", "resume", "stop"
- **goal** (string): Required when command is "start"

**Use Cases:**
- Starting a job-apply session
- Pausing for human handoff

**Producer:** UI/CLI  
**Primary Consumers:** Brain

---

### 2.2 agent.plan
**Topic:** `agent.plan.v1`

**Purpose:** Planner output: list of steps and capabilities

**Required Fields (in addition to base envelope):**
- **plan_id** (string): Unique identifier for this plan
- **steps** (array): Array of step objects, each containing:
  - **step_id** (string): Unique identifier for the step
  - **capability** (string): Capability to execute
  - **parameters** (object): Parameters for the capability

**Rules:**
- Plan MUST be deterministic relative to state snapshot at plan time
- Plan changes MUST produce a new event with a new `plan_id`

**Producer:** Brain  
**Primary Consumers:** Hand, Replay, Observability

---

### 2.3 hand.execution
**Topic:** `hand.execution.v1`

**Purpose:** Result of actual execution of a capability

**Required Fields (in addition to base envelope):**
- **execution_id** (string): Unique identifier for this execution
- **capability** (string): Capability that was executed
- **tool_id** (string): Tool used for execution
- **success** (boolean): Whether execution succeeded
- **error** (object, required if success=false): Error details containing:
  - **code** (string): Error code (e.g., "element_not_found", "timeout", "stale_element")
  - **recoverable** (boolean): Whether error is recoverable

**Optional Fields:**
- **observation_ref** (string, optional but recommended): Reference to observation artifact

**Recoverability Rules:**
- If `recoverable=true` → Brain is allowed to retry/use vision/human intervention
- If `recoverable=false` → Brain MUST abort or escalate

**Error Types (Tool/Execution-level):**
- element_not_found
- timeout
- stale_element

**Producer:** Hand  
**Primary Consumers:** Brain, Replay, Observability, Learning

---

### 2.4 hand.observation
**Topic:** `hand.observation.v1`

**Purpose:** Environment state after execution

**Required Fields (in addition to base envelope):**
- **execution_id** (string): For joining with hand.execution events
- At least ONE of the following MUST be present:
  - **url** (string)
  - **page_signature** (string)
  - **screenshot_ref** (string)
  - **dom_snapshot_ref** (string)

**Optional Fields:**
- **domain** (string): Domain of the page
- **page_signature** (string): Signature identifying the page
- **screenshot_ref** (string): Reference to screenshot artifact
- **dom_snapshot_ref** (string): Reference to DOM snapshot artifact
- **blockers** (array): Array of blocker identifiers (e.g., ["captcha", "login_wall"])
- **visible_ui_refs** (array, optional): Array of visible UI element references

**Notes:**
- `blockers` can trigger policy evaluation (e.g., captcha, login_wall)

**Producer:** Hand  
**Primary Consumers:** Brain, Replay, Learning, Observability

---

### 2.5 eye.perception
**Topic:** `eye.perception.v1`

**Purpose:** Vision suggestions for resolving elements or detecting UI

**Required Fields (in addition to base envelope):**
- **screenshot_ref** (string): Reference to screenshot used for perception
- **proposals** (array): Array of proposal objects, each containing:
  - **semantic_label** (string): Semantic label for the element
  - **confidence** (number): Confidence score
  - **bbox** (object, optional): Bounding box coordinates OR
  - **ui_ref_patch** (object, optional): UI reference patch

**Rules:**
- Eye NEVER executes, only provides proposals

**Producer:** Eye  
**Primary Consumers:** Brain, Hand (indirect), Learning

---

### 2.6 human.action
**Topic:** `human.action.v1`

**Purpose:** Record human correction or approval

**Required Fields (in addition to base envelope):**
- **action_type** (string): One of: "click", "type", "scroll", "drag", "key_press"
- At least ONE of the following MUST be present:
  - **semantic_label** (string): Semantic label (very important for learning)
  - **coordinates** (object): Coordinate information
  - **screenshot_ref** (string): Reference to screenshot

**Optional Fields:**
- **text** (string): Text input for type actions
- **semantic_label** (string): Critical for learning and UIRef updates

**Notes:**
- This event is the foundation for UIRef updates and skill induction

**Producer:** HITL UI  
**Primary Consumers:** Brain, Learning, Replay

---

### 2.7 learning.artifact
**Topic:** `learning.artifact.v1`

**Purpose:** Learning output as versioned artifact

**Required Fields (in addition to base envelope):**
- **artifact_type** (string): One of: "skill", "policy", "selector", "ui_ref_update"
- **artifact_id** (string): Unique identifier for the artifact
- **artifact_ref** (string): Reference to artifact in store
- **reason** (string): Reason for artifact creation/update

**Rules:**
- Event only contains ref; artifact payload is in store

**Producer:** Learning Engine  
**Primary Consumers:** Brain, Replay, Observability

---

### 2.8 agent.error
**Topic:** `agent.error.v1`

**Purpose:** Orchestrator-level errors

**Required Fields (in addition to base envelope):**
- **severity** (string): One of: "info", "warning", "error", "fatal"
- **code** (string): Error code
- **message** (string): Error message
- **context** (object, optional): Additional context

**Error Types (Orchestrator-level):**
- policy_blocked
- risk_gate_denied
- max_retries_exceeded
- invalid_goal

**Producer:** Brain  
**Primary Consumers:** Observability, Replay

---

## 3. Correlation IDs (Required for Timeline Joining)

### Required IDs (All Events)
- **session_id** (string): Identifies a single run
- **trace_id** (string): Identifies a goal/story execution
- **event_id** (string): Unique identifier for the event

### Contextual IDs (Optional but Important)
- **step_id** (string): Logical step in plan
- **execution_id** (string): Actual execution of a capability by Hand
- **parent_event_id** (string): For chaining events together

### Join Rules (for Replay Engine)
- Primary join: `hand.execution.execution_id` ↔ `hand.observation.execution_id`
- Trigger rules: `hand.observation.blockers` → policy evaluation
- Trigger rules: `hand.execution.error.recoverable=true` → retry/vision/human decision
- Learning linkage: `human.action.semantic_label` + `screenshot_ref` → `ui_ref_update`

---

## 4. Validation Rules and Constraints

### 4.1 Required Fields Validation (Per Event Type)

**All Events (Base):**
- schema_version ✓
- event_id ✓
- event_type ✓
- produced_at (ISO-8601 UTC) ✓
- session_id ✓
- trace_id ✓

**hand.execution:**
- execution_id ✓
- capability ✓
- success ✓
- If failure: error.code ✓, error.recoverable ✓

**hand.observation:**
- execution_id ✓
- At least ONE of: url, page_signature, screenshot_ref, dom_snapshot_ref ✓

**agent.plan:**
- plan_id ✓
- steps[] with step_id and capability ✓

**human.action:**
- action_type ✓
- At least ONE of: semantic_label, coordinates, screenshot_ref ✓

**agent.command:**
- command ✓
- goal ✓ (when command is "start")

**eye.perception:**
- screenshot_ref ✓
- proposals[] ✓

**learning.artifact:**
- artifact_type ✓
- artifact_id ✓
- artifact_ref ✓
- reason ✓

**agent.error:**
- severity ✓
- code ✓
- message ✓

### 4.2 Payload Size Constraints

- **Maximum payload size per message (MVP recommendation):** 256 KB
- Heavy payloads MUST only appear as refs in events (not inline)
- Ref formats allowed: URI with defined schemes (file://, s3://, or equivalent) OR content-addressed identifiers (e.g., shot_sha256_<hex>)

### 4.3 PII and Forbidden Content in Events

**NEVER include in event payload:**
- Full resume text (resume body)
- Passwords, tokens, API keys
- Full form field content (raw name, email, phone)
- Any data defined as PII in safety-and-guardrails.md

**Allowed:**
- Only refs (e.g., candidate_profile_ref, artifact_ref)
- Unique identifiers
- Non-sensitive metadata

### 4.4 Format Constraints

- **produced_at:** MUST be ISO-8601 UTC format
- **event_id:** MUST be unique within topic
- **event_type:** MUST match topic name
- **Ref formats:** Must use defined URI schemes or content-addressed identifiers

### 4.5 Delivery Semantics

- **Delivery guarantee:** At-least-once delivery
- **Consumer requirements:** Must be idempotent; must handle duplicate events correctly (using event_id)
- **Ordering expectation:** Within an execution_id, typically: hand.execution first, then hand.observation. System must tolerate delayed observations.
- **Partitioning recommendation:** Partition key should be `session_id` or `trace_id` (preferably `trace_id` to keep one goal in one partition)

---

## 5. Topic Map

### Core Topics (MVP Minimum)
- agent.command.v1
- agent.plan.v1
- hand.execution.v1
- hand.observation.v1
- agent.error.v1

### Optional/Advanced Topics
- eye.perception.v1
- human.action.v1
- learning.artifact.v1

**Rule:** MVP can have only core topics, but schemas are defined from the start.

---

## 6. Producer/Consumer Matrix

| Event Type | Topic | Producer | Primary Consumers | Purpose |
|------------|-------|----------|-------------------|---------|
| agent.command | agent.command.v1 | UI/CLI | Brain | Start/stop/pause run |
| agent.plan | agent.plan.v1 | Brain | Hand, Replay, Observability | Publish plan and steps |
| hand.execution | hand.execution.v1 | Hand | Brain, Replay, Observability, Learning | Capability execution result (success/error) |
| hand.observation | hand.observation.v1 | Hand | Brain, Replay, Learning, Observability | Environment state after execution + refs |
| eye.perception | eye.perception.v1 | Eye | Brain, Hand (indirect), Learning | Vision proposals (bbox/labels) |
| human.action | human.action.v1 | HITL UI | Brain, Learning, Replay | Human correction/approval |
| learning.artifact | learning.artifact.v1 | Learning Engine | Brain, Replay, Observability | Produce/update skill/policy/ui_ref/selector |
| agent.error | agent.error.v1 | Brain | Observability, Replay | Orchestrator/policy/risk errors |

**Ownership Rules:**
- Brain: Only producer for agent.plan and agent.error
- Hand: Only producer for hand.*
- Eye: Only producer for eye.perception
- Human gateway: Only producer for human.action
- Learning engine: Only producer for learning.artifact

---

## 7. Versioning Strategy

### Schema Version
- `schema_version` in payload
- Topic version in topic name (*.v1)

### Backward/Forward Compatibility
- Adding new field: Allowed (consumer should ignore)
- Removing/renaming field: Requires major version bump (v2)

---

## 8. High-Level Rules

### 2.1 "Refs-only" for Heavy Payloads
- Kafka only carries light messages
- Heavy data (screenshot/DOM/artifacts) stored in Artifact Store
- Events only contain refs: **screenshot_ref**, **dom_snapshot_ref**, **observation_ref**, **artifact_ref**

### 2.2 Mandatory Correlation IDs
- Every event must be joinable in timeline
- Required IDs: session_id, trace_id, event_id
- Contextual IDs: step_id, execution_id, parent_event_id (optional)

---

## 9. Example Timeline (Job-Apply - 8 Sequential Events)

**Correlation:** session_id = sess_20260131T092355Z_TR5C9J, trace_id = trace_3KJ8Q2M1PD

1. **agent.command — start:** Start a goal. Key: goal
2. **agent.plan — steps:** Brain publishes plan. Key: steps[] with step_id and capability
3. **hand.execution — web.open_page:** Hand executes capability with specific tool. Key: execution_id, tool_id, success=true
4. **hand.observation — after open_page:** Environment state recorded. Key: url/domain/page_signature, screenshot_ref, dom_snapshot_ref
5. **hand.execution — web.detect_apply_entry (fails):** Locator fails. Key: success=false, error.code=element_not_found, recoverable=true
6. **hand.observation — blocker detected:** System detects captcha issue. Key: blockers=[captcha]
7. **human.action — user solves captcha + clicks Apply:** HITL intervention, human correction converted to data. Key: action_type=click, semantic_label=apply_button, coordinates
8. **learning.artifact — ui_ref_update (+ optional policy):** Learning output from human correction. Key: artifact_type=ui_ref_update, artifact_ref=...; Optional: another learning.artifact for policy: captcha_requires_human

---

## 10. Replay Contract

### Minimal Replay Inputs
- All events related to a trace_id
- Required artifact refs: observations/snapshots, skill/policy versions (at execution time)

### Replay Output
- Sorted timeline
- KPIs: success rate, retries, vision triggers, human interventions, time-to-completion

---

## 11. Privacy & Retention Notes

- Snapshots may contain PII
- Event and snapshot retention are separate
- Deleting a run must include: deleting snapshot refs, deleting/masking observation payloads, preserving minimal event metadata if needed (configurable)
