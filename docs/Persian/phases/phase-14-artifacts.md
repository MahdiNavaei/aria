---
title: "Phase 14: Artifacts + Replay/Failure Schemas"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-13"]
enables: ["phase-15", "phase-18", "phase-19"]
---

# فاز ۱۴: Artifacts + Replay/Failure Schemas

## 🎯 هدف فاز

تکمیل سیستم ذخیره‌سازی Artifacts **و** تعریف Schemas حیاتی برای Replay و Failure:

### ۱. Artifact Store
- **Content-Addressed Storage** با SHA-256
- **Lifecycle Management** (learned → validated → stable)
- **Runtime Artifacts** (snapshots, observations)
- **تکمیل Schemas** (vision_bbox, error_handlers, priority)

### ۲. 🆕 Execution Trace Schema (برای Replay)
- **ExecutionTrace**: ساختار کامل یک اجرا (trace_id, steps, observations)
- **StepSnapshot**: وضعیت دقیق قبل و بعد از هر step
- **ReplayConfiguration**: تنظیمات برای اجرای مجدد

### ۳. 🆕 Failure Record Schema (برای Taxonomy)
- **FailureRecord**: ساختار یک خطا با تمام context
- **FailureCategory**: دسته‌بندی خطاها (UI, Network, Logic, External)
- **FailureCluster**: گروه‌بندی خطاهای مشابه

> ⚠️ **وضعیت فعلی:** Artifacts ذخیره می‌شوند اما بدون hash-based naming. هیچ schema برای replay یا failure ندارم.

## 📋 پیش‌نیازها

```bash
# ✅ فازهای قبلی تکمیل شده باشند
python -c "from aria.core.memory import SemanticMemory; print('Memory OK')"
```

### ساختار فولدرها

```bash
# ایجاد ساختار artifacts
mkdir -p artifacts/skills/v1/global
mkdir -p artifacts/skills/v1/job_apply
mkdir -p artifacts/policies/v1/global
mkdir -p artifacts/policies/v1/job_apply
mkdir -p artifacts/ui_refs/v1/job_apply
mkdir -p artifacts/snapshots/v1
mkdir -p artifacts/observations/v1
```

---

## گام ۱: Content-Addressed Storage

### پرامپت Codex

```
Create Artifact Store in src/aria/core/artifacts/store.py:

Reference: Docs/artifact-store.md

```python
"""
Content-Addressed Artifact Store for ARIA.

Stores artifacts with SHA-256 based naming for integrity.
"""

import hashlib
import json
from pathlib import Path
from datetime import datetime
from typing import Any, Literal
from enum import Enum

from pydantic import BaseModel
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ArtifactType(str, Enum):
    SKILL = "skill"
    POLICY = "policy"
    UIREF = "ui_ref"
    SNAPSHOT = "snapshot"
    OBSERVATION = "observation"


class ArtifactStatus(str, Enum):
    LEARNED = "learned"       # Newly extracted, needs validation
    VALIDATED = "validated"   # Passed N successful uses
    STABLE = "stable"         # Manually approved/PR merged


class ArtifactMetadata(BaseModel):
    """Metadata for stored artifact."""
    artifact_id: str
    artifact_type: ArtifactType
    content_hash: str
    status: ArtifactStatus
    scope: str  # global, domain, page_signature
    domain: str | None
    version: int
    created_at: str
    updated_at: str
    use_count: int
    success_count: int
    source: str  # learning, manual, import


class ArtifactStore:
    """
    Content-addressed artifact store.
    
    Naming convention:
    {type}__{semantic}__{date}__{shorthash}.{ext}
    
    Example:
    skill__linkedin_easy_apply__20260204__a1b2c3d4.yaml
    """
    
    def __init__(self, base_path: str = "artifacts"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Index for fast lookups
        self._index: dict[str, ArtifactMetadata] = {}
        self._load_index()
    
    def _load_index(self) -> None:
        """Load artifact index from disk."""
        index_path = self.base_path / "index.json"
        
        if index_path.exists():
            with open(index_path) as f:
                data = json.load(f)
                for key, meta in data.items():
                    self._index[key] = ArtifactMetadata(**meta)
    
    def _save_index(self) -> None:
        """Save artifact index to disk."""
        index_path = self.base_path / "index.json"
        
        with open(index_path, "w") as f:
            data = {k: v.model_dump() for k, v in self._index.items()}
            json.dump(data, f, indent=2)
    
    def compute_hash(self, content: Any) -> str:
        """Compute SHA-256 hash of content."""
        if isinstance(content, dict):
            content_str = json.dumps(content, sort_keys=True)
        elif isinstance(content, bytes):
            content_str = content
        else:
            content_str = str(content)
        
        if isinstance(content_str, str):
            content_str = content_str.encode()
        
        return hashlib.sha256(content_str).hexdigest()
    
    def _generate_path(
        self,
        artifact_type: ArtifactType,
        semantic_name: str,
        content_hash: str,
        scope: str = "global",
        domain: str | None = None
    ) -> Path:
        """Generate storage path for artifact."""
        date_str = datetime.utcnow().strftime("%Y%m%d")
        short_hash = content_hash[:8]
        
        # Clean semantic name
        semantic_clean = semantic_name.lower().replace(" ", "_").replace("-", "_")
        
        filename = f"{artifact_type.value}__{semantic_clean}__{date_str}__{short_hash}.yaml"
        
        # Build path: artifacts/{type}/v1/{scope}/
        if domain:
            return self.base_path / artifact_type.value / "v1" / domain / filename
        else:
            return self.base_path / artifact_type.value / "v1" / scope / filename
    
    async def store(
        self,
        artifact_type: ArtifactType,
        artifact_id: str,
        content: dict,
        semantic_name: str,
        scope: str = "global",
        domain: str | None = None,
        source: str = "learning"
    ) -> ArtifactMetadata:
        """
        Store artifact with content-addressed naming.
        
        Returns metadata of stored artifact.
        """
        import yaml
        
        # Compute hash
        content_hash = self.compute_hash(content)
        
        # Generate path
        path = self._generate_path(
            artifact_type=artifact_type,
            semantic_name=semantic_name,
            content_hash=content_hash,
            scope=scope,
            domain=domain
        )
        
        # Ensure directory exists
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if already exists
        existing = self._index.get(artifact_id)
        version = existing.version + 1 if existing else 1
        
        # Create metadata
        now = datetime.utcnow().isoformat()
        metadata = ArtifactMetadata(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            content_hash=content_hash,
            status=ArtifactStatus.LEARNED,
            scope=scope,
            domain=domain,
            version=version,
            created_at=existing.created_at if existing else now,
            updated_at=now,
            use_count=existing.use_count if existing else 0,
            success_count=existing.success_count if existing else 0,
            source=source
        )
        
        # Write content with metadata header
        full_content = {
            "_metadata": metadata.model_dump(),
            **content
        }
        
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(full_content, f, allow_unicode=True, default_flow_style=False)
        
        # Update index
        self._index[artifact_id] = metadata
        self._save_index()
        
        logger.info(
            "Artifact stored",
            artifact_id=artifact_id,
            type=artifact_type.value,
            hash=content_hash[:8],
            path=str(path)
        )
        
        return metadata
    
    async def load(
        self,
        artifact_id: str
    ) -> tuple[dict, ArtifactMetadata] | None:
        """Load artifact by ID."""
        import yaml
        
        metadata = self._index.get(artifact_id)
        if not metadata:
            return None
        
        # Find file
        pattern = f"*__{artifact_id.split('.')[-1]}__*__{metadata.content_hash[:8]}.yaml"
        
        for path in self.base_path.rglob("*.yaml"):
            if metadata.content_hash[:8] in path.name:
                with open(path, encoding="utf-8") as f:
                    content = yaml.safe_load(f)
                    
                # Remove metadata from content
                content.pop("_metadata", None)
                
                return content, metadata
        
        return None
    
    async def promote(
        self,
        artifact_id: str,
        new_status: ArtifactStatus
    ) -> bool:
        """Promote artifact to new status."""
        metadata = self._index.get(artifact_id)
        if not metadata:
            return False
        
        # Validate promotion path
        valid_promotions = {
            ArtifactStatus.LEARNED: [ArtifactStatus.VALIDATED],
            ArtifactStatus.VALIDATED: [ArtifactStatus.STABLE, ArtifactStatus.LEARNED],
            ArtifactStatus.STABLE: [ArtifactStatus.VALIDATED],  # Demote
        }
        
        if new_status not in valid_promotions.get(metadata.status, []):
            logger.warning(
                "Invalid promotion",
                artifact_id=artifact_id,
                current=metadata.status,
                requested=new_status
            )
            return False
        
        metadata.status = new_status
        metadata.updated_at = datetime.utcnow().isoformat()
        
        self._index[artifact_id] = metadata
        self._save_index()
        
        logger.info(
            "Artifact promoted",
            artifact_id=artifact_id,
            new_status=new_status.value
        )
        
        return True
    
    async def record_use(
        self,
        artifact_id: str,
        success: bool
    ) -> None:
        """Record artifact usage."""
        metadata = self._index.get(artifact_id)
        if not metadata:
            return
        
        metadata.use_count += 1
        if success:
            metadata.success_count += 1
        metadata.updated_at = datetime.utcnow().isoformat()
        
        # Auto-promote if learned and successful enough
        if (
            metadata.status == ArtifactStatus.LEARNED and
            metadata.use_count >= 5 and
            metadata.success_count / metadata.use_count >= 0.8
        ):
            await self.promote(artifact_id, ArtifactStatus.VALIDATED)
        
        self._index[artifact_id] = metadata
        self._save_index()
    
    async def verify_integrity(self, artifact_id: str) -> bool:
        """Verify artifact hasn't been corrupted."""
        result = await self.load(artifact_id)
        if not result:
            return False
        
        content, metadata = result
        current_hash = self.compute_hash(content)
        
        return current_hash == metadata.content_hash


# Singleton
_artifact_store: ArtifactStore | None = None


def get_artifact_store() -> ArtifactStore:
    """Get artifact store singleton."""
    global _artifact_store
    if _artifact_store is None:
        from aria.config import get_settings
        settings = get_settings()
        _artifact_store = ArtifactStore(settings.artifacts.base_path)
    return _artifact_store
```
```

---

## گام ۲: تکمیل UIRef Schema با vision_bbox

### پرامپت Codex

```
Update src/aria/core/eye/uiref.py to add vision_bbox support:

```python
# Add to existing Locator class:

class Locator(BaseModel):
    """Single locator strategy."""
    type: LocatorType
    value: str
    confidence: float = 0.5
    last_success: str | None = None
    last_failure: str | None = None
    
    # NEW: BoundingBox for vision-based locators
    bbox: "BoundingBox | None" = None


class BoundingBox(BaseModel):
    """Bounding box for vision-based location."""
    x: int
    y: int
    width: int
    height: int
    screenshot_ref: str | None = None  # Reference to screenshot where this was detected
    
    @property
    def center(self) -> tuple[int, int]:
        """Get center point of bbox."""
        return (self.x + self.width // 2, self.y + self.height // 2)
    
    @property
    def area(self) -> int:
        """Get area of bbox."""
        return self.width * self.height
    
    def contains_point(self, x: int, y: int) -> bool:
        """Check if point is inside bbox."""
        return (
            self.x <= x <= self.x + self.width and
            self.y <= y <= self.y + self.height
        )
    
    def overlaps(self, other: "BoundingBox") -> bool:
        """Check if this bbox overlaps with another."""
        return not (
            self.x + self.width < other.x or
            other.x + other.width < self.x or
            self.y + self.height < other.y or
            other.y + other.height < self.y
        )
    
    def iou(self, other: "BoundingBox") -> float:
        """Calculate Intersection over Union with another bbox."""
        # Calculate intersection
        x1 = max(self.x, other.x)
        y1 = max(self.y, other.y)
        x2 = min(self.x + self.width, other.x + other.width)
        y2 = min(self.y + self.height, other.y + other.height)
        
        if x2 < x1 or y2 < y1:
            return 0.0
        
        intersection = (x2 - x1) * (y2 - y1)
        union = self.area + other.area - intersection
        
        return intersection / union if union > 0 else 0.0


# Update UIRef to support vision locators:

class UIRef(BaseModel):
    """UI Reference with multiple locator strategies."""
    uiref_id: str
    description: str
    domain: str
    page_pattern: str | None = None
    locators: list[Locator]
    visual_description: str | None = None  # For VLM-based location
    metadata: dict = {}
    
    # NEW: Primary vision bbox (most recent successful)
    primary_vision_bbox: BoundingBox | None = None
    
    def add_vision_locator(
        self,
        bbox: BoundingBox,
        confidence: float = 0.7
    ) -> None:
        """Add or update vision-based locator."""
        # Check if vision locator already exists
        for loc in self.locators:
            if loc.type == LocatorType.VISION_BBOX:
                # Update existing
                loc.bbox = bbox
                loc.value = f"{bbox.x},{bbox.y},{bbox.width},{bbox.height}"
                loc.confidence = confidence
                loc.last_success = datetime.utcnow().isoformat()
                return
        
        # Add new vision locator
        self.locators.append(Locator(
            type=LocatorType.VISION_BBOX,
            value=f"{bbox.x},{bbox.y},{bbox.width},{bbox.height}",
            confidence=confidence,
            bbox=bbox,
            last_success=datetime.utcnow().isoformat()
        ))
        
        # Update primary
        self.primary_vision_bbox = bbox
    
    def get_best_locator(self) -> Locator | None:
        """Get locator with highest confidence."""
        if not self.locators:
            return None
        return max(self.locators, key=lambda l: l.confidence)
```
```

---

## گام ۳: تکمیل Skill Schema با error_handlers

### پرامپت Codex

```
Update skill schema in src/aria/core/learning/skill_extractor.py:

```python
# Add ErrorHandler model:

class ErrorHandler(BaseModel):
    """Error handling strategy for skill execution."""
    error_pattern: str  # Regex or error code pattern
    action: Literal["retry", "skip", "abort", "human", "fallback"]
    max_retries: int = 3
    fallback_skill_id: str | None = None
    message: str | None = None


# Update Skill class:

class Skill(BaseModel):
    """Learned skill definition."""
    skill_id: str
    name: str
    description: str
    domain: str
    trigger: str
    steps: list[dict]
    parameters: list[str] = []
    
    # NEW: Error handlers
    error_handlers: list[ErrorHandler] = []
    
    # Metrics
    success_rate: float = 1.0
    use_count: int = 0
    last_used: str | None = None
    
    # Lifecycle
    status: str = "learned"  # learned, validated, stable
    version: int = 1
    
    def add_error_handler(
        self,
        error_pattern: str,
        action: str,
        **kwargs
    ) -> None:
        """Add error handler to skill."""
        handler = ErrorHandler(
            error_pattern=error_pattern,
            action=action,
            **kwargs
        )
        self.error_handlers.append(handler)
    
    def get_handler_for_error(self, error: str) -> ErrorHandler | None:
        """Find matching error handler."""
        import re
        
        for handler in self.error_handlers:
            if re.search(handler.error_pattern, error, re.IGNORECASE):
                return handler
        
        return None
```
```

---

## گام ۴: تکمیل Policy Schema با priority

### پرامپت Codex

```
Update policy schema in src/aria/core/learning/policy_learner.py:

```python
# Update Policy class:

class Policy(BaseModel):
    """Decision policy definition."""
    policy_id: str
    name: str
    domain: str
    
    # NEW: Priority (0-1000, higher = more important)
    priority: int = 500
    
    # Conditions (all must match for policy to apply)
    conditions: list[dict] = []
    
    # Actions
    action: str  # require_human, block, retry, use_skill, etc.
    action_params: dict = {}
    
    # Confidence (for learned policies)
    confidence: float = 0.5
    
    # Metadata
    source: str = "learned"  # learned, manual, imported
    created_at: str
    updated_at: str | None = None
    
    # Statistics
    applied_count: int = 0
    success_count: int = 0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.applied_count == 0:
            return 0.0
        return self.success_count / self.applied_count
    
    def matches(self, context: dict) -> bool:
        """Check if policy matches context."""
        for condition in self.conditions:
            if not self._check_condition(condition, context):
                return False
        return True
    
    def _check_condition(self, condition: dict, context: dict) -> bool:
        """Check single condition."""
        cond_type = condition.get("type")
        
        if cond_type == "equals":
            key = condition.get("key")
            value = condition.get("value")
            return context.get(key) == value
        
        elif cond_type == "contains":
            key = condition.get("key")
            value = condition.get("value")
            return value in str(context.get(key, ""))
        
        elif cond_type == "regex":
            import re
            key = condition.get("key")
            pattern = condition.get("pattern")
            return bool(re.search(pattern, str(context.get(key, ""))))
        
        elif cond_type == "in_list":
            key = condition.get("key")
            values = condition.get("values", [])
            return context.get(key) in values
        
        elif cond_type == "greater_than":
            key = condition.get("key")
            threshold = condition.get("threshold", 0)
            return context.get(key, 0) > threshold
        
        return False


# Helper to create common policies:

def create_high_risk_policy(
    capability: str,
    domain: str = "global"
) -> Policy:
    """Create policy requiring human confirmation for high-risk action."""
    return Policy(
        policy_id=f"policy_high_risk_{capability.replace('.', '_')}",
        name=f"Require human for {capability}",
        domain=domain,
        priority=800,  # High priority
        conditions=[
            {"type": "equals", "key": "capability", "value": capability}
        ],
        action="require_human",
        action_params={"reason": "high_risk_action"},
        confidence=1.0,
        source="manual",
        created_at=datetime.utcnow().isoformat()
    )


def create_domain_block_policy(
    domain_pattern: str
) -> Policy:
    """Create policy to block certain domains."""
    return Policy(
        policy_id=f"policy_block_domain_{domain_pattern.replace('*', 'x')}",
        name=f"Block domain {domain_pattern}",
        domain="global",
        priority=900,  # Very high priority
        conditions=[
            {"type": "regex", "key": "url", "pattern": domain_pattern}
        ],
        action="block",
        action_params={"reason": "domain_blocked"},
        confidence=1.0,
        source="manual",
        created_at=datetime.utcnow().isoformat()
    )
```
```

---

---

## گام ۵: 🆕 Execution Trace Schema (برای Deterministic Replay)

### توضیح

برای اینکه بتوانیم یک execution را **دقیقاً** دوباره اجرا کنیم (یا بفهمیم چرا fail شده)، نیاز به یک **schema کامل** داریم که تمام اطلاعات لازم را ذخیره کند.

### اصول طراحی

1. **Immutable**: یک trace هرگز تغییر نمی‌کند
2. **Complete**: تمام inputs و outputs ذخیره می‌شود
3. **Deterministic**: با همان inputs، همان outputs را می‌دهد
4. **Versioned**: schema versioning برای backward compatibility

### پرامپت Codex

```
Create Execution Trace Schema in src/aria/core/artifacts/schemas/trace.py:

Reference: Deterministic Replay patterns, Event Sourcing

```python
"""
Execution Trace Schema for ARIA.

Provides complete, immutable records of task executions
for replay, debugging, and learning.
"""

from datetime import datetime
from typing import Any, Literal
from enum import Enum
from pydantic import BaseModel, Field
from uuid import uuid4


class TraceVersion(str, Enum):
    """Trace schema versions."""
    V1 = "1.0"
    V2 = "2.0"  # Current


class StepOutcome(str, Enum):
    """Possible outcomes for a step."""
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"
    BLOCKED_BY_POLICY = "blocked_by_policy"
    BLOCKED_BY_SAFETY = "blocked_by_safety"
    REQUIRES_HUMAN = "requires_human"


class ObservationSnapshot(BaseModel):
    """
    Snapshot of observations at a point in time.
    
    Captures everything the agent "saw" before making a decision.
    """
    timestamp: datetime
    
    # Visual observation
    screenshot_ref: str | None = None  # Reference to stored screenshot
    screenshot_hash: str | None = None  # SHA-256 of screenshot
    
    # DOM/UI state
    page_url: str | None = None
    page_title: str | None = None
    dom_snapshot_ref: str | None = None  # Reference to DOM snapshot
    
    # Detected elements (from Eye)
    detected_elements: list[dict] = Field(default_factory=list)
    focused_element: dict | None = None
    
    # Windows-specific
    active_window_title: str | None = None
    active_window_handle: int | None = None
    screen_resolution: tuple[int, int] | None = None
    
    # Memory context pulled
    memory_context: dict | None = None
    relevant_skills: list[str] = Field(default_factory=list)
    relevant_policies: list[str] = Field(default_factory=list)


class StepInput(BaseModel):
    """Inputs to a step execution."""
    capability: str
    parameters: dict[str, Any]
    
    # Context
    observation: ObservationSnapshot
    trust_level: str | None = None  # HIGH, MEDIUM, LOW
    confidence: float | None = None
    
    # Decision metadata
    alternatives_considered: list[dict] = Field(default_factory=list)
    selection_reason: str | None = None


class StepOutput(BaseModel):
    """Outputs from a step execution."""
    outcome: StepOutcome
    result_data: dict[str, Any] | None = None
    error: str | None = None
    error_type: str | None = None
    
    # Timing
    started_at: datetime
    completed_at: datetime
    duration_ms: int
    
    # Post-execution observation
    post_observation: ObservationSnapshot | None = None
    
    # Side effects
    ui_changes_detected: list[dict] = Field(default_factory=list)
    state_changes: dict[str, Any] = Field(default_factory=dict)


class StepRecord(BaseModel):
    """
    Complete record of a single step execution.
    
    Contains everything needed to:
    1. Understand what happened
    2. Replay the step
    3. Learn from the outcome
    """
    step_id: str = Field(default_factory=lambda: str(uuid4()))
    step_index: int
    
    # Input/Output
    input: StepInput
    output: StepOutput
    
    # Metadata
    retry_count: int = 0
    was_human_involved: bool = False
    human_feedback: str | None = None


class ExecutionTrace(BaseModel):
    """
    Complete execution trace for a task.
    
    This is the "golden record" of what happened during execution.
    Immutable after completion.
    """
    # Identity
    trace_id: str = Field(default_factory=lambda: str(uuid4()))
    schema_version: TraceVersion = TraceVersion.V2
    
    # Task info
    task_id: str
    goal: str
    domain: str
    
    # Context
    session_id: str
    user_id: str
    started_at: datetime
    completed_at: datetime | None = None
    
    # Steps
    steps: list[StepRecord] = Field(default_factory=list)
    
    # Outcome
    final_outcome: StepOutcome | None = None
    final_error: str | None = None
    
    # Metrics
    total_duration_ms: int | None = None
    step_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    human_intervention_count: int = 0
    
    # Learning
    skills_used: list[str] = Field(default_factory=list)
    policies_applied: list[str] = Field(default_factory=list)
    new_skill_extracted: str | None = None
    
    # Integrity
    content_hash: str | None = None  # SHA-256 of trace content
    
    def add_step(self, step: StepRecord) -> None:
        """Add a step record to the trace."""
        step.step_index = len(self.steps)
        self.steps.append(step)
        self.step_count = len(self.steps)
        
        if step.output.outcome == StepOutcome.SUCCESS:
            self.success_count += 1
        elif step.output.outcome == StepOutcome.FAILED:
            self.failure_count += 1
        
        if step.was_human_involved:
            self.human_intervention_count += 1
    
    def complete(self, outcome: StepOutcome, error: str | None = None) -> None:
        """Mark trace as complete."""
        self.completed_at = datetime.utcnow()
        self.final_outcome = outcome
        self.final_error = error
        
        if self.started_at and self.completed_at:
            self.total_duration_ms = int(
                (self.completed_at - self.started_at).total_seconds() * 1000
            )
        
        # Compute content hash
        import hashlib
        import json
        
        content = self.model_dump(exclude={"content_hash"})
        content_str = json.dumps(content, sort_keys=True, default=str)
        self.content_hash = hashlib.sha256(content_str.encode()).hexdigest()
    
    def get_failed_steps(self) -> list[StepRecord]:
        """Get all failed steps."""
        return [
            s for s in self.steps
            if s.output.outcome == StepOutcome.FAILED
        ]
    
    def get_step_by_capability(self, capability: str) -> list[StepRecord]:
        """Get steps by capability."""
        return [
            s for s in self.steps
            if s.input.capability == capability
        ]


class ReplayConfiguration(BaseModel):
    """
    Configuration for replaying a trace.
    
    Allows modification of replay behavior without changing the trace.
    """
    # Replay mode
    mode: Literal["exact", "adaptive", "counterfactual"] = "exact"
    
    # Step control
    skip_steps: list[int] = Field(default_factory=list)
    stop_at_step: int | None = None
    pause_on_failure: bool = True
    
    # Counterfactual changes (for "what-if" scenarios)
    parameter_overrides: dict[int, dict] = Field(default_factory=dict)  # step_index -> params
    trust_level_override: str | None = None
    
    # Timing
    speed_multiplier: float = 1.0  # 0.5 = half speed, 2.0 = double speed
    max_timeout_ms: int = 300000  # 5 minutes max
    
    # Observation handling
    use_recorded_observations: bool = True  # False = capture new observations
    
    # Learning
    enable_learning: bool = False  # Don't learn during replay by default
```

Also create trace storage:

```python
# src/aria/core/artifacts/schemas/trace_store.py
"""
Trace Storage - Persists execution traces.
"""

import json
from pathlib import Path
from datetime import datetime

from aria.utils.logging import get_logger
from .trace import ExecutionTrace

logger = get_logger(__name__)


class TraceStore:
    """
    Persistent storage for execution traces.
    
    Traces are stored as immutable JSON files with content-addressed naming.
    """
    
    def __init__(self, base_path: str = "artifacts/traces"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Index by trace_id
        self._index: dict[str, str] = {}  # trace_id -> file_path
        self._load_index()
    
    def _load_index(self) -> None:
        """Load trace index from disk."""
        index_path = self.base_path / "trace_index.json"
        
        if index_path.exists():
            with open(index_path) as f:
                self._index = json.load(f)
    
    def _save_index(self) -> None:
        """Save trace index to disk."""
        index_path = self.base_path / "trace_index.json"
        
        with open(index_path, "w") as f:
            json.dump(self._index, f, indent=2)
    
    def save(self, trace: ExecutionTrace) -> str:
        """
        Save a completed trace.
        
        Returns the file path.
        """
        if not trace.content_hash:
            trace.complete(trace.final_outcome or StepOutcome.SUCCESS)
        
        # Generate filename
        date_str = trace.started_at.strftime("%Y%m%d")
        short_hash = trace.content_hash[:8]
        filename = f"trace__{trace.domain}__{date_str}__{short_hash}.json"
        
        file_path = self.base_path / trace.domain / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write trace
        with open(file_path, "w") as f:
            json.dump(trace.model_dump(mode="json"), f, indent=2, default=str)
        
        # Update index
        self._index[trace.trace_id] = str(file_path)
        self._save_index()
        
        logger.info(
            "Trace saved",
            trace_id=trace.trace_id,
            path=str(file_path),
            steps=trace.step_count,
        )
        
        return str(file_path)
    
    def load(self, trace_id: str) -> ExecutionTrace | None:
        """Load a trace by ID."""
        file_path = self._index.get(trace_id)
        if not file_path:
            return None
        
        path = Path(file_path)
        if not path.exists():
            return None
        
        with open(path) as f:
            data = json.load(f)
        
        return ExecutionTrace.model_validate(data)
    
    def find_similar(
        self,
        domain: str,
        goal_pattern: str,
        limit: int = 10
    ) -> list[ExecutionTrace]:
        """Find traces with similar goals."""
        import re
        
        results = []
        domain_path = self.base_path / domain
        
        if not domain_path.exists():
            return []
        
        for file_path in domain_path.glob("*.json"):
            with open(file_path) as f:
                data = json.load(f)
            
            if re.search(goal_pattern, data.get("goal", ""), re.IGNORECASE):
                results.append(ExecutionTrace.model_validate(data))
                if len(results) >= limit:
                    break
        
        return results
    
    def get_recent(
        self,
        domain: str | None = None,
        limit: int = 20
    ) -> list[ExecutionTrace]:
        """Get recent traces."""
        results = []
        
        search_path = self.base_path / domain if domain else self.base_path
        
        # Get all trace files sorted by modification time
        files = sorted(
            search_path.rglob("trace__*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )
        
        for file_path in files[:limit]:
            with open(file_path) as f:
                data = json.load(f)
            results.append(ExecutionTrace.model_validate(data))
        
        return results
```
```

---

## گام ۶: 🆕 Failure Record Schema (برای Failure Taxonomy)

### توضیح

برای اینکه بتوانیم خطاها را **تحلیل** و **گروه‌بندی** کنیم، نیاز به یک schema کامل داریم که:
1. تمام context خطا را ذخیره کند
2. قابل دسته‌بندی باشد
3. قابل clustering باشد

### پرامپت Codex

```
Create Failure Record Schema in src/aria/core/artifacts/schemas/failure.py:

Reference: Error taxonomy patterns, Incident management systems

```python
"""
Failure Record Schema for ARIA.

Provides structured records of failures for taxonomy and clustering.
"""

from datetime import datetime
from typing import Any, Literal
from enum import Enum
from pydantic import BaseModel, Field
from uuid import uuid4


class FailureCategory(str, Enum):
    """High-level failure categories."""
    UI_ELEMENT = "ui_element"          # Element not found, not interactable
    UI_STATE = "ui_state"              # Unexpected UI state
    NETWORK = "network"                # Network errors, timeouts
    AUTHENTICATION = "authentication"  # Auth failures
    EXTERNAL_SERVICE = "external_service"  # Third-party service failures
    LOGIC = "logic"                    # Unexpected behavior, assertion failures
    RESOURCE = "resource"              # Out of memory, disk full
    PERMISSION = "permission"          # Access denied
    TIMEOUT = "timeout"                # Operation timed out
    SAFETY = "safety"                  # Blocked by safety
    UNKNOWN = "unknown"


class FailureSeverity(str, Enum):
    """Failure severity levels."""
    CRITICAL = "critical"   # Task cannot continue
    HIGH = "high"           # Significant impact
    MEDIUM = "medium"       # Recoverable with retry
    LOW = "low"             # Minor, often ignorable


class FailureSource(str, Enum):
    """Where the failure originated."""
    EYE = "eye"
    HAND = "hand"
    BRAIN = "brain"
    MEMORY = "memory"
    SAFETY = "safety"
    EXTERNAL = "external"
    SYSTEM = "system"


class UIElementContext(BaseModel):
    """Context for UI element failures."""
    uiref_id: str | None = None
    locator_type: str | None = None
    locator_value: str | None = None
    expected_state: str | None = None
    actual_state: str | None = None
    screenshot_ref: str | None = None
    
    # Element details
    element_visible: bool | None = None
    element_enabled: bool | None = None
    element_in_viewport: bool | None = None


class NetworkContext(BaseModel):
    """Context for network failures."""
    url: str | None = None
    method: str | None = None
    status_code: int | None = None
    response_time_ms: int | None = None
    error_message: str | None = None


class FailureContext(BaseModel):
    """
    Complete context at the time of failure.
    
    Captures everything needed to understand and reproduce the failure.
    """
    # Task context
    trace_id: str
    step_id: str
    step_index: int
    capability: str
    
    # UI context
    page_url: str | None = None
    page_title: str | None = None
    active_window: str | None = None
    
    # Specific contexts
    ui_context: UIElementContext | None = None
    network_context: NetworkContext | None = None
    
    # Parameters that caused failure
    input_parameters: dict[str, Any] = Field(default_factory=dict)
    
    # State at failure
    trust_level: str | None = None
    retry_count: int = 0
    time_in_step_ms: int | None = None


class FailureRecord(BaseModel):
    """
    Complete record of a failure.
    
    Used for:
    1. Debugging individual failures
    2. Building failure taxonomy
    3. Clustering similar failures
    4. Learning from failures
    """
    # Identity
    failure_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Classification
    category: FailureCategory
    severity: FailureSeverity
    source: FailureSource
    
    # Error details
    error_type: str  # Exception class name
    error_message: str
    error_code: str | None = None  # Application-specific error code
    
    # Stack trace (if available)
    stack_trace: str | None = None
    
    # Context
    context: FailureContext
    
    # Recovery
    was_recovered: bool = False
    recovery_action: str | None = None
    recovery_success: bool | None = None
    
    # Clustering
    cluster_id: str | None = None  # Assigned by auto-clustering
    signature: str | None = None   # Computed signature for similarity
    
    # User impact
    user_notified: bool = False
    user_feedback: str | None = None
    
    def compute_signature(self) -> str:
        """
        Compute signature for clustering.
        
        Signature is based on:
        - Category
        - Source
        - Error type
        - Capability
        - Normalized error message
        """
        import hashlib
        import re
        
        # Normalize error message (remove variable parts)
        normalized_msg = re.sub(r'\b\d+\b', 'N', self.error_message)  # Numbers
        normalized_msg = re.sub(r'\b[a-f0-9-]{36}\b', 'UUID', normalized_msg)  # UUIDs
        normalized_msg = re.sub(r'https?://[^\s]+', 'URL', normalized_msg)  # URLs
        
        parts = [
            self.category.value,
            self.source.value,
            self.error_type,
            self.context.capability,
            normalized_msg[:100],  # First 100 chars of normalized message
        ]
        
        sig_string = "|".join(parts)
        self.signature = hashlib.sha256(sig_string.encode()).hexdigest()[:16]
        
        return self.signature


class FailureCluster(BaseModel):
    """
    A cluster of similar failures.
    
    Used for:
    1. Identifying common issues
    2. Prioritizing fixes
    3. Tracking fix effectiveness
    """
    cluster_id: str = Field(default_factory=lambda: str(uuid4()))
    signature: str
    
    # Classification
    category: FailureCategory
    source: FailureSource
    
    # Representative failure
    representative_failure_id: str
    representative_message: str
    
    # Statistics
    failure_count: int = 0
    first_seen: datetime
    last_seen: datetime
    
    # Impact
    affected_traces: list[str] = Field(default_factory=list)
    affected_domains: list[str] = Field(default_factory=list)
    
    # Resolution
    is_resolved: bool = False
    resolution_notes: str | None = None
    resolved_at: datetime | None = None
    
    # Trend
    trend: Literal["increasing", "stable", "decreasing"] = "stable"
    
    def add_failure(self, failure: FailureRecord) -> None:
        """Add a failure to this cluster."""
        self.failure_count += 1
        self.last_seen = failure.timestamp
        
        if failure.context.trace_id not in self.affected_traces:
            self.affected_traces.append(failure.context.trace_id)
        
        # Extract domain from capability
        domain = failure.context.capability.split(".")[0]
        if domain not in self.affected_domains:
            self.affected_domains.append(domain)


class FailureTaxonomy(BaseModel):
    """
    The complete failure taxonomy.
    
    Contains all clusters and provides analysis methods.
    """
    clusters: dict[str, FailureCluster] = Field(default_factory=dict)
    unclustered: list[str] = Field(default_factory=list)  # failure_ids
    
    # Statistics
    total_failures: int = 0
    cluster_count: int = 0
    
    def add_failure(self, failure: FailureRecord) -> FailureCluster:
        """
        Add a failure to the taxonomy.
        
        Either adds to existing cluster or creates new one.
        """
        signature = failure.compute_signature()
        
        if signature in self.clusters:
            cluster = self.clusters[signature]
            cluster.add_failure(failure)
        else:
            # Create new cluster
            cluster = FailureCluster(
                signature=signature,
                category=failure.category,
                source=failure.source,
                representative_failure_id=failure.failure_id,
                representative_message=failure.error_message,
                first_seen=failure.timestamp,
                last_seen=failure.timestamp,
                failure_count=1,
            )
            self.clusters[signature] = cluster
            self.cluster_count += 1
        
        failure.cluster_id = cluster.cluster_id
        self.total_failures += 1
        
        return cluster
    
    def get_top_clusters(
        self,
        limit: int = 10,
        category: FailureCategory | None = None
    ) -> list[FailureCluster]:
        """Get top clusters by failure count."""
        clusters = list(self.clusters.values())
        
        if category:
            clusters = [c for c in clusters if c.category == category]
        
        return sorted(
            clusters,
            key=lambda c: c.failure_count,
            reverse=True
        )[:limit]
    
    def get_unresolved(self) -> list[FailureCluster]:
        """Get unresolved clusters."""
        return [
            c for c in self.clusters.values()
            if not c.is_resolved
        ]
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۴ (به‌روزرسانی شده)

### Artifact Store
- [ ] ArtifactStore با SHA-256 hashing کار می‌کند
- [ ] Naming convention صحیح است (`type__name__date__hash.yaml`)
- [ ] Lifecycle management (learned → validated → stable) کار می‌کند
- [ ] Auto-promotion بر اساس success rate
- [ ] UIRef شامل vision_bbox است
- [ ] BoundingBox با متدهای کمکی
- [ ] Skill شامل error_handlers است
- [ ] Policy شامل priority است

### 🆕 Execution Trace Schema
- [ ] ExecutionTrace model کامل تعریف شده
- [ ] StepRecord شامل input و output کامل است
- [ ] ObservationSnapshot وضعیت قبل/بعد را ذخیره می‌کند
- [ ] ReplayConfiguration برای replay تنظیمات دارد
- [ ] TraceStore برای ذخیره‌سازی trace کار می‌کند
- [ ] content_hash برای integrity verification

### 🆕 Failure Record Schema
- [ ] FailureRecord model کامل تعریف شده
- [ ] FailureCategory دسته‌بندی خطاها
- [ ] FailureContext تمام context را ذخیره می‌کند
- [ ] compute_signature() برای clustering
- [ ] FailureCluster برای گروه‌بندی
- [ ] FailureTaxonomy برای مدیریت taxonomy

- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/core/
├── artifacts/
│   ├── __init__.py
│   ├── store.py              # Content-addressed storage
│   └── schemas/              # 🆕 جدید
│       ├── __init__.py
│       ├── trace.py          # ExecutionTrace, StepRecord, ObservationSnapshot
│       ├── trace_store.py    # TraceStore
│       └── failure.py        # FailureRecord, FailureCluster, FailureTaxonomy
├── eye/
│   └── uiref.py              # + BoundingBox, vision support
└── learning/
    ├── skill_extractor.py    # + ErrorHandler
    └── policy_learner.py     # + priority, conditions

artifacts/
├── index.json
├── traces/                   # 🆕 جدید
│   ├── trace_index.json
│   └── {domain}/
│       └── trace__*.json
├── skills/v1/
├── policies/v1/
├── ui_refs/v1/
├── snapshots/v1/
└── observations/v1/
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 14 | Phase 13 (Observability) | Phase 15 (Trust Envelope) |
| | | Phase 18 (Deterministic Replay) |
| | | Phase 19 (Failure Taxonomy) |

---

## 🔧 تغییرات Excel Generation & Crash-Safe Persistence (2026-02-10)

### Offer Extraction Helpers
- **فایل جدید:** `src/aria/core/brain/extraction/offers.py`
- **قابلیت‌ها:**
  - `OfferRow` dataclass - Structured offer data
  - `coerce_offer_row()` - Normalize raw data
  - `validate_offer_row()` - Row-level validation
  - `append_jsonl()` - Crash-safe append
  - `build_excel_from_jsonl()` - Build Excel با deduplication

### Crash-Safe Partial Results
- **قابلیت:** `partial_results_path()` - مسیر JSONL برای partial results
- **استفاده:** در `brain.extract_and_persist_offers`
- **مزیت:** اگر execution crash کند، partial data حفظ می‌شود

### Excel Generation با Validation
- **فرآیند:** Read JSONL → Coerce → Validate → Deduplicate → Build DataFrame → Write Excel با SHA256

### Desktop Path Resolution
- **فایل جدید:** `src/aria/utils/paths.py`
- **قابلیت:** `resolve_desktop_path()` - پیدا کردن Desktop path (Windows/macOS/Linux)
- **پشتیبانی:** OneDrive Desktop, fallback creation

### SHA256 File Checksum
- **قابلیت:** `sha256_file()` - محاسبه SHA256 برای verification

### Domain-Based Naming
- **قابلیت:** `domain_base_from_goal()`, `product_short_from_goal()`, `default_excel_path()`
- **فرمت:** `{domain}_{product}_sellers.xlsx`

---

## ➡️ فاز بعدی

[Phase 15: Trust Envelope](phase-15-trust-envelope.md) 🆕

## Reality Findings (Phase 6)
- Artifacts اکنون content-address + manifest + rollout log + audit summary دارند و صرفاً snapshot خام نیستند.
- امضای artifact برای promotion مسیر policy patch فعال است و فایل `.sig.json` در کنار artifact تولید می‌شود.

## What changed in Phase 6
- مسیرهای کد:
  - `src/aria/core/learning_artifacts/registry.py`
  - `src/aria/core/learning_artifacts/signing.py`
  - `src/aria/core/learning_artifacts/promotion.py`
- مسیرهای فایل:
  - `artifacts/manifest.json`
  - `artifacts/rollouts/*_events.jsonl`
  - `artifacts/audit_summaries/*.md`

## Risks / Mitigations
- ریسک: رشد سریع حجم artifact/evidence.
  - کنترل: retention tier policy در `contracts/learning_artifacts/retention_policy.yml` + gate lint.

## Test/Drill Evidence
- `scripts/learning/phase6_disaster_drill.py`
- `outputs/master_pipeline_evidence/phase6_disaster_drill.json`

## Reality Findings (Phase 6.1)
- artifact registry abstraction برای backend اختیاری deterministic شد (با isolation واقعی per-root در memory optimistic mode).
- رویدادهای rollout legacy اکنون attribution canonical دارند و triage کامل است.

## What changed in Phase 6.1
- `src/aria/core/learning_artifacts/backend.py`
- `scripts/learning/backfill_rollout_attribution.py`
- `Docs/learning-registry-migration.md`

## Risks / Mitigations (Phase 6.1)
- ریسک: conflict race در backend اختیاری.
  - کنترل: optimistic conflict deterministic + parity digest checks.

## Evidence (Phase 6.1)
- `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`
- `tests/integration/test_phase6_1_registry_optimistic_conflict.py`
- backfill run: `updated_files=4`, `updated_events=14`
