---
title: "Phase 14: Artifact Store & Schemas"
version: v1
date: "2026-02-04"
status: pending
priority: low
---

# Phase 14: Artifact Store & Schemas

## 🎯 Phase Goal

Complete Artifact storage and Schemas:
- **Content-Addressed Storage** with SHA-256
- **Lifecycle Management** (learned → validated → stable)
- **Runtime Artifacts** (snapshots, observations)
- **Schema completion** (vision_bbox, error_handlers, priority)

> ⚠️ **Current Status:** Artifacts are stored but without hash-based naming and lifecycle management.

## 📋 Prerequisites

```bash
# ✅ Previous phases must be completed
python -c "from aria.core.memory import SemanticMemory; print('Memory OK')"
```

### Folder Structure

```bash
# Create artifacts structure
mkdir -p artifacts/skills/v1/global
mkdir -p artifacts/skills/v1/job_apply
mkdir -p artifacts/policies/v1/global
mkdir -p artifacts/policies/v1/job_apply
mkdir -p artifacts/ui_refs/v1/job_apply
mkdir -p artifacts/snapshots/v1
mkdir -p artifacts/observations/v1
```

---

## Step ۱: Content-Addressed Storage

### Codex Prompt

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

## Step 2: Complete UIRef Schema with vision_bbox

### Codex Prompt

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

## Step 3: Complete Skill Schema with error_handlers

### Codex Prompt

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

## Step 4: Complete Policy Schema with priority

### Codex Prompt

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

## ✅ Phase 14 Completion Checklist

- [ ] ArtifactStore works with SHA-256 hashing
- [ ] Naming convention correct (`type__name__date__hash.yaml`)
- [ ] Lifecycle management (learned → validated → stable) works
- [ ] Auto-promotion based on success rate
- [ ] UIRef includes vision_bbox
- [ ] BoundingBox with helper methods
- [ ] Skill includes error_handlers
- [ ] Policy includes priority
- [ ] Tests pass

---

## 📎 Phase Outputs

```
src/aria/core/
├── artifacts/
│   ├── __init__.py
│   └── store.py          # new
├── eye/
│   └── uiref.py          # + BoundingBox, vision support
└── learning/
    ├── skill_extractor.py  # + ErrorHandler
    └── policy_learner.py   # + priority, conditions

artifacts/
├── index.json
├── skills/v1/
├── policies/v1/
├── ui_refs/v1/
├── snapshots/v1/
└── observations/v1/
```

---

## ➡️ Next Phase

[Phase 15: Tests Completion](phase-15-tests.md)
