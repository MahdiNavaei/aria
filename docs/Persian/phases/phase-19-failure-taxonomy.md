---
title: "Phase 19: Failure Taxonomy — طبقه‌بندی و خوشه‌بندی خطاها"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-14", "phase-18"]
enables: ["phase-20", "phase-28"]
is_new: true
---

# فاز ۱۹: Failure Taxonomy 🆕

## 🎯 هدف فاز

پیاده‌سازی **Failure Taxonomy + Auto-Clustering** — سیستمی که:
- **طبقه‌بندی خودکار** خطاها بر اساس نوع، منبع، و شدت
- **خوشه‌بندی هوشمند** خطاهای مشابه
- **تشخیص الگو**: شناسایی خطاهای سیستماتیک
- **Root Cause Analysis**: کمک به یافتن ریشه مشکلات

## 🧠 مفهوم کلیدی

### مشکل فعلی

```
Error log بدون Taxonomy:

[ERROR] Something went wrong
[ERROR] UI element not found
[ERROR] Network timeout
[ERROR] Click failed
[ERROR] Element not visible
[ERROR] Timeout waiting for element

👆 همه این‌ها جدا ثبت می‌شوند
   ولی شاید همه از یک ریشه باشند!
```

### راه‌حل: Failure Taxonomy

```
با Taxonomy:

🔴 CLUSTER: UI_RELIABILITY_ISSUES
   ├── Type: UIREF_RESOLUTION
   ├── Source: eye / hand
   ├── Count: 15 failures in 2 hours
   ├── Pattern: All involve "submit_button"
   │
   └── Related Failures:
       ├── UI element not found
       ├── Click failed
       ├── Element not visible
       └── Timeout waiting for element

🎯 Root Cause Suggestion:
   "submit_button locator may be outdated or unstable"
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                     Failure Taxonomy System                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │  Failure Event   │   (from any component)                     │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌─────────────────────────────────────┐                         │
│  │         Failure Classifier          │                         │
│  │  • Category (UI, Network, LLM...)   │                         │
│  │  • Severity (Low, Medium, High...)  │                         │
│  │  • Source (eye, hand, brain...)     │                         │
│  │  • Context extraction               │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │         Failure Store               │                         │
│  │  (FailureRecord + FailureCluster)   │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│           ┌───────┴───────┐                                      │
│           ▼               ▼                                       │
│  ┌──────────────┐ ┌──────────────────────────┐                   │
│  │  Clusterer   │ │    Pattern Detector      │                   │
│  │  (Similarity)│ │  (Systematic failures)   │                   │
│  └──────────────┘ └──────────────────────────┘                   │
│                                                                   │
│  Output:                                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  FailureTaxonomy                                         │    │
│  │  • clusters: [FailureCluster, ...]                       │    │
│  │  • patterns: [DetectedPattern, ...]                      │    │
│  │  • suggestions: [RootCauseSuggestion, ...]              │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۴ (Failure Schema) تکمیل شده باشد
python -c "from aria.core.artifacts.schemas.failure import FailureRecord; print('Schema OK')"

# ✅ فاز ۱۸ (Replay) تکمیل شده باشد
python -c "from aria.replay import get_replay_engine; print('Replay OK')"
```

---

## گام ۱: Failure Classification

### پرامپت Codex

```
Create Failure Taxonomy system in src/aria/failures/:

```python
# src/aria/failures/__init__.py
"""
Failure Taxonomy System for ARIA.

Classifies, clusters, and analyzes failures for root cause detection.
"""

from .classifier import FailureClassifier, classify_failure
from .store import FailureStore, get_failure_store
from .clusterer import FailureClusterer, get_clusterer
from .patterns import PatternDetector, DetectedPattern
from .analyzer import FailureAnalyzer, get_analyzer

__all__ = [
    "FailureClassifier",
    "classify_failure",
    "FailureStore",
    "get_failure_store",
    "FailureClusterer",
    "get_clusterer",
    "PatternDetector",
    "DetectedPattern",
    "FailureAnalyzer",
    "get_analyzer",
]
```

```python
# src/aria/failures/classifier.py
"""
Failure Classifier.

Classifies failures by category, severity, and source.
"""

import re
from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.core.artifacts.schemas.failure import (
    FailureRecord,
    FailureCategory,
    FailureSeverity,
    FailureSource,
    FailureContext,
    UIElementContext,
    NetworkContext,
)

logger = get_logger(__name__)


class FailureClassifier:
    """
    Classifies failures based on error message, stack trace, and context.
    
    Uses rule-based classification (no ML) for determinism.
    """
    
    # Patterns for category detection
    CATEGORY_PATTERNS: dict[FailureCategory, list[str]] = {
        FailureCategory.UI_ELEMENT: [
            r"element not found",
            r"ui.*not.*found",
            r"cannot locate",
            r"element.*missing",
            r"click.*failed",
            r"element.*not visible",
            r"uiref.*invalid",
        ],
        FailureCategory.NETWORK: [
            r"timeout",
            r"connection.*refused",
            r"network.*error",
            r"dns.*failed",
            r"ssl.*error",
            r"api.*unreachable",
        ],
        FailureCategory.AUTOMATION: [
            r"automation.*failed",
            r"ui automation",
            r"com.*exception",
            r"accessibility.*error",
            r"hwnd.*invalid",
        ],
        FailureCategory.LLM: [
            r"llm.*error",
            r"model.*failed",
            r"token.*limit",
            r"rate.*limit",
            r"context.*length",
        ],
        FailureCategory.PERMISSION: [
            r"permission.*denied",
            r"access.*denied",
            r"unauthorized",
            r"forbidden",
        ],
        FailureCategory.VALIDATION: [
            r"validation.*failed",
            r"invalid.*input",
            r"schema.*error",
            r"constraint.*violated",
        ],
        FailureCategory.TIMEOUT: [
            r"operation.*timed out",
            r"deadline.*exceeded",
            r"timeout.*waiting",
        ],
        FailureCategory.STATE: [
            r"invalid.*state",
            r"unexpected.*state",
            r"state.*mismatch",
        ],
    }
    
    # Patterns for source detection
    SOURCE_PATTERNS: dict[FailureSource, list[str]] = {
        FailureSource.EYE: [
            r"eye\.",
            r"vlm",
            r"observation",
            r"screenshot",
            r"vision",
        ],
        FailureSource.HAND: [
            r"hand\.",
            r"click",
            r"type",
            r"automation",
            r"desktop",
        ],
        FailureSource.BRAIN: [
            r"brain\.",
            r"planner",
            r"executor",
            r"decision",
        ],
        FailureSource.MEMORY: [
            r"memory\.",
            r"recall",
            r"store",
        ],
        FailureSource.LLM: [
            r"llm",
            r"model",
            r"completion",
            r"api/chat",
        ],
        FailureSource.EXTERNAL_API: [
            r"external",
            r"api\.",
            r"http",
            r"rest",
        ],
        FailureSource.WINDOWS: [
            r"windows",
            r"win32",
            r"com\.",
            r"registry",
        ],
    }
    
    def classify(
        self,
        error_message: str,
        stack_trace: str | None = None,
        context: dict[str, Any] | None = None,
        component: str | None = None,
    ) -> FailureRecord:
        """
        Classify a failure and create a FailureRecord.
        
        Args:
            error_message: The error message
            stack_trace: Optional stack trace
            context: Optional additional context
            component: Optional component that raised the error
        
        Returns:
            Classified FailureRecord
        """
        # Detect category
        category = self._detect_category(error_message, stack_trace)
        
        # Detect source
        source = self._detect_source(error_message, stack_trace, component)
        
        # Detect severity
        severity = self._detect_severity(error_message, category)
        
        # Build context
        failure_context = self._build_context(context, category, error_message)
        
        # Generate fingerprint for clustering
        fingerprint = self._generate_fingerprint(error_message, category, source)
        
        record = FailureRecord(
            error_message=error_message,
            stack_trace=stack_trace,
            category=category,
            severity=severity,
            source=source,
            context=failure_context,
            fingerprint=fingerprint,
        )
        
        logger.info(
            "Failure classified",
            category=category.value,
            severity=severity.value,
            source=source.value,
            fingerprint=fingerprint,
        )
        
        return record
    
    def _detect_category(
        self,
        error_message: str,
        stack_trace: str | None,
    ) -> FailureCategory:
        """Detect failure category from patterns."""
        combined = f"{error_message} {stack_trace or ''}".lower()
        
        for category, patterns in self.CATEGORY_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, combined, re.IGNORECASE):
                    return category
        
        return FailureCategory.UNKNOWN
    
    def _detect_source(
        self,
        error_message: str,
        stack_trace: str | None,
        component: str | None,
    ) -> FailureSource:
        """Detect failure source."""
        # Use component if provided
        if component:
            for source, patterns in self.SOURCE_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern, component, re.IGNORECASE):
                        return source
        
        combined = f"{error_message} {stack_trace or ''}".lower()
        
        for source, patterns in self.SOURCE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, combined, re.IGNORECASE):
                    return source
        
        return FailureSource.UNKNOWN
    
    def _detect_severity(
        self,
        error_message: str,
        category: FailureCategory,
    ) -> FailureSeverity:
        """Detect failure severity."""
        msg_lower = error_message.lower()
        
        # Critical patterns
        if any(p in msg_lower for p in ["fatal", "crash", "unrecoverable", "critical"]):
            return FailureSeverity.CRITICAL
        
        # High severity based on category
        if category in [FailureCategory.PERMISSION, FailureCategory.STATE]:
            return FailureSeverity.HIGH
        
        # Low severity patterns
        if any(p in msg_lower for p in ["warning", "retry", "temporary"]):
            return FailureSeverity.LOW
        
        # Default to medium
        return FailureSeverity.MEDIUM
    
    def _build_context(
        self,
        context: dict[str, Any] | None,
        category: FailureCategory,
        error_message: str,
    ) -> FailureContext:
        """Build failure context."""
        context = context or {}
        
        # Extract UI element context if applicable
        ui_context = None
        if category == FailureCategory.UI_ELEMENT:
            ui_context = UIElementContext(
                element_type=context.get("element_type"),
                locator=context.get("locator"),
                window_title=context.get("window_title"),
                application=context.get("application"),
            )
        
        # Extract network context if applicable
        network_context = None
        if category == FailureCategory.NETWORK:
            network_context = NetworkContext(
                url=context.get("url"),
                method=context.get("method"),
                status_code=context.get("status_code"),
            )
        
        return FailureContext(
            trace_id=context.get("trace_id"),
            step_id=context.get("step_id"),
            task_id=context.get("task_id"),
            ui_element=ui_context,
            network=network_context,
            additional=context,
        )
    
    def _generate_fingerprint(
        self,
        error_message: str,
        category: FailureCategory,
        source: FailureSource,
    ) -> str:
        """
        Generate fingerprint for clustering similar failures.
        
        Fingerprint = normalized_message + category + source
        """
        # Normalize message (remove IDs, timestamps, etc.)
        normalized = re.sub(r"\b[a-f0-9-]{36}\b", "<ID>", error_message)  # UUIDs
        normalized = re.sub(r"\b\d{10,}\b", "<TIMESTAMP>", normalized)  # Timestamps
        normalized = re.sub(r"\b0x[a-f0-9]+\b", "<HEX>", normalized)  # Hex values
        normalized = re.sub(r"\s+", " ", normalized).strip().lower()
        
        import hashlib
        fingerprint_input = f"{category.value}:{source.value}:{normalized}"
        return hashlib.sha256(fingerprint_input.encode()).hexdigest()[:16]


def classify_failure(
    error_message: str,
    stack_trace: str | None = None,
    context: dict[str, Any] | None = None,
    component: str | None = None,
) -> FailureRecord:
    """Convenience function for failure classification."""
    classifier = FailureClassifier()
    return classifier.classify(error_message, stack_trace, context, component)
```
```

---

## گام ۲: Failure Store

### پرامپت Codex

```
Create Failure Store in src/aria/failures/store.py:

```python
"""
Failure Store.

Persists and retrieves failure records.
"""

from datetime import datetime, timedelta
from typing import Any
from collections import defaultdict

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.artifacts.schemas.failure import (
    FailureRecord,
    FailureCategory,
    FailureSeverity,
    FailureSource,
    FailureCluster,
)

logger = get_logger(__name__)


class FailureStore:
    """
    Stores and retrieves failure records.
    
    Features:
    - In-memory storage with optional persistence
    - Time-based windowing
    - Fingerprint indexing for clustering
    - Category/source/severity filtering
    """
    
    def __init__(self, max_records: int = 10000, retention_hours: int = 72):
        self._records: dict[str, FailureRecord] = {}
        self._by_fingerprint: dict[str, list[str]] = defaultdict(list)
        self._by_category: dict[FailureCategory, list[str]] = defaultdict(list)
        self._by_source: dict[FailureSource, list[str]] = defaultdict(list)
        self._by_trace: dict[str, list[str]] = defaultdict(list)
        
        self._max_records = max_records
        self._retention_hours = retention_hours
    
    def store(self, record: FailureRecord) -> str:
        """Store a failure record."""
        # Cleanup old records if needed
        self._cleanup_if_needed()
        
        # Store record
        self._records[record.failure_id] = record
        
        # Index
        self._by_fingerprint[record.fingerprint].append(record.failure_id)
        self._by_category[record.category].append(record.failure_id)
        self._by_source[record.source].append(record.failure_id)
        
        if record.context and record.context.trace_id:
            self._by_trace[record.context.trace_id].append(record.failure_id)
        
        # Emit event
        emit_event(
            "failure.recorded",
            {
                "failure_id": record.failure_id,
                "category": record.category.value,
                "severity": record.severity.value,
                "fingerprint": record.fingerprint,
            },
        )
        
        logger.debug(
            "Failure stored",
            failure_id=record.failure_id,
            fingerprint=record.fingerprint,
        )
        
        return record.failure_id
    
    def get(self, failure_id: str) -> FailureRecord | None:
        """Get a failure record by ID."""
        return self._records.get(failure_id)
    
    def get_by_fingerprint(self, fingerprint: str) -> list[FailureRecord]:
        """Get all failures with same fingerprint (similar failures)."""
        ids = self._by_fingerprint.get(fingerprint, [])
        return [self._records[fid] for fid in ids if fid in self._records]
    
    def get_by_category(
        self,
        category: FailureCategory,
        since: datetime | None = None,
    ) -> list[FailureRecord]:
        """Get failures by category."""
        ids = self._by_category.get(category, [])
        records = [self._records[fid] for fid in ids if fid in self._records]
        
        if since:
            records = [r for r in records if r.occurred_at >= since]
        
        return records
    
    def get_by_source(
        self,
        source: FailureSource,
        since: datetime | None = None,
    ) -> list[FailureRecord]:
        """Get failures by source."""
        ids = self._by_source.get(source, [])
        records = [self._records[fid] for fid in ids if fid in self._records]
        
        if since:
            records = [r for r in records if r.occurred_at >= since]
        
        return records
    
    def get_for_trace(self, trace_id: str) -> list[FailureRecord]:
        """Get all failures for a trace."""
        ids = self._by_trace.get(trace_id, [])
        return [self._records[fid] for fid in ids if fid in self._records]
    
    def get_recent(
        self,
        hours: int = 24,
        limit: int = 100,
    ) -> list[FailureRecord]:
        """Get recent failures."""
        since = datetime.utcnow() - timedelta(hours=hours)
        records = [r for r in self._records.values() if r.occurred_at >= since]
        records.sort(key=lambda r: r.occurred_at, reverse=True)
        return records[:limit]
    
    def count_by_category(
        self,
        since: datetime | None = None,
    ) -> dict[FailureCategory, int]:
        """Count failures by category."""
        counts = {}
        for category in FailureCategory:
            records = self.get_by_category(category, since)
            counts[category] = len(records)
        return counts
    
    def count_by_fingerprint(
        self,
        since: datetime | None = None,
        min_count: int = 2,
    ) -> list[tuple[str, int]]:
        """
        Count failures by fingerprint (for clustering).
        
        Returns list of (fingerprint, count) sorted by count descending.
        """
        counts = {}
        since = since or datetime.utcnow() - timedelta(hours=24)
        
        for fingerprint, ids in self._by_fingerprint.items():
            recent = [
                self._records[fid]
                for fid in ids
                if fid in self._records and self._records[fid].occurred_at >= since
            ]
            if len(recent) >= min_count:
                counts[fingerprint] = len(recent)
        
        return sorted(counts.items(), key=lambda x: x[1], reverse=True)
    
    def _cleanup_if_needed(self) -> None:
        """Cleanup old or excess records."""
        # Remove old records
        cutoff = datetime.utcnow() - timedelta(hours=self._retention_hours)
        old_ids = [
            fid for fid, record in self._records.items()
            if record.occurred_at < cutoff
        ]
        
        for fid in old_ids:
            self._remove(fid)
        
        # Remove excess records (oldest first)
        if len(self._records) > self._max_records:
            sorted_records = sorted(
                self._records.items(),
                key=lambda x: x[1].occurred_at,
            )
            excess = len(self._records) - self._max_records
            for fid, _ in sorted_records[:excess]:
                self._remove(fid)
    
    def _remove(self, failure_id: str) -> None:
        """Remove a record and its indexes."""
        record = self._records.pop(failure_id, None)
        if not record:
            return
        
        # Remove from indexes
        if record.fingerprint in self._by_fingerprint:
            self._by_fingerprint[record.fingerprint] = [
                fid for fid in self._by_fingerprint[record.fingerprint]
                if fid != failure_id
            ]
        
        if record.category in self._by_category:
            self._by_category[record.category] = [
                fid for fid in self._by_category[record.category]
                if fid != failure_id
            ]
        
        if record.source in self._by_source:
            self._by_source[record.source] = [
                fid for fid in self._by_source[record.source]
                if fid != failure_id
            ]


# Singleton
_store: FailureStore | None = None


def get_failure_store() -> FailureStore:
    """Get the failure store."""
    global _store
    if _store is None:
        _store = FailureStore()
    return _store
```
```

---

## گام ۳: Failure Clusterer

### پرامپت Codex

```
Create Failure Clusterer in src/aria/failures/clusterer.py:

```python
"""
Failure Clusterer.

Groups similar failures into clusters for analysis.
"""

from datetime import datetime, timedelta
from typing import Any

from aria.utils.logging import get_logger
from aria.core.artifacts.schemas.failure import FailureRecord, FailureCluster
from .store import get_failure_store

logger = get_logger(__name__)


class FailureClusterer:
    """
    Clusters similar failures together.
    
    Uses fingerprint-based clustering (deterministic).
    No ML required - similar errors get same fingerprint.
    """
    
    def __init__(self):
        self._store = get_failure_store()
        self._clusters: dict[str, FailureCluster] = {}
    
    def cluster_recent(
        self,
        hours: int = 24,
        min_cluster_size: int = 2,
    ) -> list[FailureCluster]:
        """
        Cluster recent failures.
        
        Args:
            hours: Look back window
            min_cluster_size: Minimum failures to form cluster
        
        Returns:
            List of FailureClusters
        """
        since = datetime.utcnow() - timedelta(hours=hours)
        
        # Get fingerprint counts
        fingerprint_counts = self._store.count_by_fingerprint(
            since=since,
            min_count=min_cluster_size,
        )
        
        clusters = []
        for fingerprint, count in fingerprint_counts:
            records = self._store.get_by_fingerprint(fingerprint)
            recent_records = [r for r in records if r.occurred_at >= since]
            
            if len(recent_records) >= min_cluster_size:
                cluster = self._create_cluster(fingerprint, recent_records)
                clusters.append(cluster)
                self._clusters[cluster.cluster_id] = cluster
        
        # Sort by size descending
        clusters.sort(key=lambda c: c.failure_count, reverse=True)
        
        logger.info(
            "Clustering complete",
            hours=hours,
            clusters_found=len(clusters),
            total_failures=sum(c.failure_count for c in clusters),
        )
        
        return clusters
    
    def get_cluster(self, cluster_id: str) -> FailureCluster | None:
        """Get a specific cluster."""
        return self._clusters.get(cluster_id)
    
    def _create_cluster(
        self,
        fingerprint: str,
        records: list[FailureRecord],
    ) -> FailureCluster:
        """Create a cluster from records."""
        # Use first record as representative
        representative = records[0]
        
        # Analyze patterns
        first_seen = min(r.occurred_at for r in records)
        last_seen = max(r.occurred_at for r in records)
        
        # Common attributes
        categories = list(set(r.category for r in records))
        sources = list(set(r.source for r in records))
        
        # Build cluster name from common attributes
        name = self._generate_cluster_name(representative, len(records))
        
        return FailureCluster(
            fingerprint=fingerprint,
            name=name,
            representative_message=representative.error_message,
            failure_count=len(records),
            failure_ids=[r.failure_id for r in records],
            first_seen=first_seen,
            last_seen=last_seen,
            primary_category=representative.category,
            primary_source=representative.source,
            severity=max(r.severity for r in records),  # Worst severity
        )
    
    def _generate_cluster_name(
        self,
        representative: FailureRecord,
        count: int,
    ) -> str:
        """Generate human-readable cluster name."""
        category = representative.category.value.replace("_", " ").title()
        source = representative.source.value.title()
        
        # Extract key terms from error message
        keywords = self._extract_keywords(representative.error_message)
        keyword_str = " / ".join(keywords[:2]) if keywords else "Generic"
        
        return f"{category} ({source}): {keyword_str} [{count}x]"
    
    def _extract_keywords(self, message: str) -> list[str]:
        """Extract key terms from error message."""
        # Simple keyword extraction
        import re
        
        # Remove common words
        stop_words = {"the", "a", "an", "is", "was", "not", "found", "error", "failed"}
        
        words = re.findall(r"\b[a-z_]+\b", message.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        # Return unique, order preserved
        seen = set()
        result = []
        for w in keywords:
            if w not in seen:
                seen.add(w)
                result.append(w)
        
        return result


# Singleton
_clusterer: FailureClusterer | None = None


def get_clusterer() -> FailureClusterer:
    """Get the failure clusterer."""
    global _clusterer
    if _clusterer is None:
        _clusterer = FailureClusterer()
    return _clusterer
```
```

---

## گام ۴: Pattern Detector

### پرامپت Codex

```
Create Pattern Detector in src/aria/failures/patterns.py:

```python
"""
Failure Pattern Detector.

Detects systematic failure patterns for root cause analysis.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.core.artifacts.schemas.failure import (
    FailureRecord,
    FailureCluster,
    FailureCategory,
    FailureSource,
)
from .store import get_failure_store
from .clusterer import get_clusterer

logger = get_logger(__name__)


class PatternType(str, Enum):
    """Types of detected patterns."""
    SPIKE = "spike"                 # Sudden increase in failures
    RECURRING = "recurring"         # Same failure repeating
    CASCADE = "cascade"             # One failure causing others
    DEGRADATION = "degradation"     # Gradual increase over time
    TIME_BASED = "time_based"       # Failures at specific times
    COMPONENT_SPECIFIC = "component_specific"  # Isolated to one component


class ConfidenceLevel(str, Enum):
    """Confidence in pattern detection."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DetectedPattern(BaseModel):
    """
    A detected failure pattern.
    """
    pattern_id: str = Field(default_factory=lambda: f"pattern-{datetime.utcnow().timestamp()}")
    pattern_type: PatternType
    
    # Description
    name: str
    description: str
    
    # Confidence
    confidence: ConfidenceLevel
    evidence: list[str] = Field(default_factory=list)
    
    # Related failures
    related_clusters: list[str] = Field(default_factory=list)
    affected_sources: list[FailureSource] = Field(default_factory=list)
    
    # Time context
    first_detected: datetime = Field(default_factory=datetime.utcnow)
    
    # Suggested action
    suggested_action: str | None = None
    root_cause_hypothesis: str | None = None


class RootCauseSuggestion(BaseModel):
    """
    Suggested root cause based on pattern analysis.
    """
    suggestion_id: str
    pattern_id: str
    
    # The suggestion
    hypothesis: str
    likelihood: ConfidenceLevel
    
    # Evidence
    supporting_evidence: list[str]
    
    # Recommended actions
    recommended_actions: list[str]


class PatternDetector:
    """
    Detects systematic patterns in failures.
    
    Patterns detected:
    1. Spike: Sudden increase in failures
    2. Recurring: Same failure repeating
    3. Cascade: Chain reaction of failures
    4. Degradation: Gradual worsening
    5. Time-based: Failures at specific times
    6. Component-specific: Isolated to one area
    """
    
    def __init__(self):
        self._store = get_failure_store()
        self._clusterer = get_clusterer()
        self._detected_patterns: dict[str, DetectedPattern] = {}
    
    def detect_patterns(
        self,
        hours: int = 24,
    ) -> list[DetectedPattern]:
        """
        Detect all patterns in recent failures.
        
        Args:
            hours: Look back window
        
        Returns:
            List of detected patterns
        """
        patterns = []
        
        # Get recent failures and clusters
        clusters = self._clusterer.cluster_recent(hours=hours)
        recent = self._store.get_recent(hours=hours)
        
        # Detect each pattern type
        patterns.extend(self._detect_spikes(recent, hours))
        patterns.extend(self._detect_recurring(clusters))
        patterns.extend(self._detect_cascades(recent))
        patterns.extend(self._detect_degradation(recent, hours))
        patterns.extend(self._detect_time_based(recent))
        patterns.extend(self._detect_component_specific(clusters))
        
        # Store detected patterns
        for pattern in patterns:
            self._detected_patterns[pattern.pattern_id] = pattern
        
        logger.info(
            "Pattern detection complete",
            patterns_found=len(patterns),
            by_type={pt.value: sum(1 for p in patterns if p.pattern_type == pt) for pt in PatternType},
        )
        
        return patterns
    
    def get_pattern(self, pattern_id: str) -> DetectedPattern | None:
        """Get a detected pattern."""
        return self._detected_patterns.get(pattern_id)
    
    def _detect_spikes(
        self,
        records: list[FailureRecord],
        hours: int,
    ) -> list[DetectedPattern]:
        """Detect sudden spikes in failure rate."""
        patterns = []
        
        # Compare recent hour vs average
        now = datetime.utcnow()
        recent_hour = [r for r in records if r.occurred_at > now - timedelta(hours=1)]
        earlier = [r for r in records if r.occurred_at <= now - timedelta(hours=1)]
        
        if not earlier:
            return patterns
        
        avg_per_hour = len(earlier) / (hours - 1) if hours > 1 else len(earlier)
        recent_count = len(recent_hour)
        
        # Spike = 3x or more above average
        if avg_per_hour > 0 and recent_count > avg_per_hour * 3:
            patterns.append(DetectedPattern(
                pattern_type=PatternType.SPIKE,
                name="Failure Spike Detected",
                description=f"Failure rate increased from {avg_per_hour:.1f}/hr to {recent_count}/hr",
                confidence=ConfidenceLevel.HIGH if recent_count > avg_per_hour * 5 else ConfidenceLevel.MEDIUM,
                evidence=[
                    f"Recent hour: {recent_count} failures",
                    f"Average: {avg_per_hour:.1f} failures/hour",
                    f"Ratio: {recent_count/avg_per_hour:.1f}x",
                ],
                suggested_action="Investigate recent changes or external factors",
            ))
        
        return patterns
    
    def _detect_recurring(
        self,
        clusters: list[FailureCluster],
    ) -> list[DetectedPattern]:
        """Detect recurring failures."""
        patterns = []
        
        for cluster in clusters:
            if cluster.failure_count >= 5:  # At least 5 occurrences
                # Check if spread over time (not a burst)
                time_span = (cluster.last_seen - cluster.first_seen).total_seconds() / 3600
                
                if time_span >= 1:  # At least 1 hour span
                    patterns.append(DetectedPattern(
                        pattern_type=PatternType.RECURRING,
                        name=f"Recurring: {cluster.name}",
                        description=f"Same failure occurred {cluster.failure_count} times over {time_span:.1f} hours",
                        confidence=ConfidenceLevel.HIGH,
                        evidence=[
                            f"First seen: {cluster.first_seen}",
                            f"Last seen: {cluster.last_seen}",
                            f"Count: {cluster.failure_count}",
                            f"Fingerprint: {cluster.fingerprint}",
                        ],
                        related_clusters=[cluster.cluster_id],
                        affected_sources=[cluster.primary_source],
                        root_cause_hypothesis=f"Persistent issue in {cluster.primary_source.value}",
                        suggested_action=f"Review {cluster.primary_source.value} component for systemic issues",
                    ))
        
        return patterns
    
    def _detect_cascades(
        self,
        records: list[FailureRecord],
    ) -> list[DetectedPattern]:
        """Detect cascade failures (one failure triggering others)."""
        patterns = []
        
        # Group by trace
        by_trace: dict[str, list[FailureRecord]] = {}
        for r in records:
            if r.context and r.context.trace_id:
                if r.context.trace_id not in by_trace:
                    by_trace[r.context.trace_id] = []
                by_trace[r.context.trace_id].append(r)
        
        # Look for traces with many failures
        for trace_id, trace_failures in by_trace.items():
            if len(trace_failures) >= 3:  # 3+ failures in one trace
                # Sort by time
                trace_failures.sort(key=lambda r: r.occurred_at)
                
                # Different categories = cascade
                categories = set(r.category for r in trace_failures)
                if len(categories) > 1:
                    patterns.append(DetectedPattern(
                        pattern_type=PatternType.CASCADE,
                        name=f"Cascade in trace {trace_id[:8]}",
                        description=f"{len(trace_failures)} failures across {len(categories)} categories",
                        confidence=ConfidenceLevel.MEDIUM,
                        evidence=[
                            f"Trace: {trace_id}",
                            f"Failures: {len(trace_failures)}",
                            f"Categories: {[c.value for c in categories]}",
                            f"First: {trace_failures[0].category.value}",
                        ],
                        root_cause_hypothesis=f"Initial {trace_failures[0].category.value} failure caused cascade",
                        suggested_action="Review first failure in trace as potential root cause",
                    ))
        
        return patterns
    
    def _detect_degradation(
        self,
        records: list[FailureRecord],
        hours: int,
    ) -> list[DetectedPattern]:
        """Detect gradual degradation over time."""
        patterns = []
        
        if hours < 6 or len(records) < 10:
            return patterns
        
        # Compare first half vs second half
        half_point = datetime.utcnow() - timedelta(hours=hours/2)
        first_half = [r for r in records if r.occurred_at < half_point]
        second_half = [r for r in records if r.occurred_at >= half_point]
        
        if not first_half:
            return patterns
        
        # Gradual increase (50-200% increase)
        ratio = len(second_half) / len(first_half)
        if 1.5 <= ratio <= 3.0:
            patterns.append(DetectedPattern(
                pattern_type=PatternType.DEGRADATION,
                name="Gradual Degradation",
                description=f"Failure rate gradually increased {ratio:.1f}x over {hours} hours",
                confidence=ConfidenceLevel.MEDIUM,
                evidence=[
                    f"First {hours//2} hours: {len(first_half)} failures",
                    f"Last {hours//2} hours: {len(second_half)} failures",
                    f"Increase: {ratio:.1f}x",
                ],
                suggested_action="Monitor for continued degradation, investigate resource exhaustion",
            ))
        
        return patterns
    
    def _detect_time_based(
        self,
        records: list[FailureRecord],
    ) -> list[DetectedPattern]:
        """Detect time-based patterns (e.g., failures at specific hours)."""
        patterns = []
        
        if len(records) < 10:
            return patterns
        
        # Group by hour of day
        by_hour: dict[int, int] = {}
        for r in records:
            hour = r.occurred_at.hour
            by_hour[hour] = by_hour.get(hour, 0) + 1
        
        # Find peak hours (3x average)
        avg = sum(by_hour.values()) / 24
        peak_hours = [h for h, c in by_hour.items() if c > avg * 3]
        
        if peak_hours:
            patterns.append(DetectedPattern(
                pattern_type=PatternType.TIME_BASED,
                name="Time-Based Pattern",
                description=f"Failures concentrate at hours: {peak_hours}",
                confidence=ConfidenceLevel.LOW,  # Needs more data
                evidence=[
                    f"Peak hours: {peak_hours}",
                    f"Average: {avg:.1f}/hour",
                    f"Peak: {max(by_hour.values())}/hour",
                ],
                suggested_action="Investigate scheduled jobs or external factors at peak times",
            ))
        
        return patterns
    
    def _detect_component_specific(
        self,
        clusters: list[FailureCluster],
    ) -> list[DetectedPattern]:
        """Detect failures isolated to specific components."""
        patterns = []
        
        # Group clusters by source
        by_source: dict[FailureSource, list[FailureCluster]] = {}
        for cluster in clusters:
            if cluster.primary_source not in by_source:
                by_source[cluster.primary_source] = []
            by_source[cluster.primary_source].append(cluster)
        
        # Single source with multiple clusters = component issue
        for source, source_clusters in by_source.items():
            if len(source_clusters) >= 2:
                total_failures = sum(c.failure_count for c in source_clusters)
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.COMPONENT_SPECIFIC,
                    name=f"Component Issue: {source.value}",
                    description=f"{len(source_clusters)} failure clusters, {total_failures} total failures in {source.value}",
                    confidence=ConfidenceLevel.HIGH,
                    evidence=[
                        f"Source: {source.value}",
                        f"Clusters: {len(source_clusters)}",
                        f"Total failures: {total_failures}",
                    ],
                    affected_sources=[source],
                    related_clusters=[c.cluster_id for c in source_clusters],
                    root_cause_hypothesis=f"Systemic issue in {source.value} component",
                    suggested_action=f"Review {source.value} component for bugs or configuration issues",
                ))
        
        return patterns
```
```

---

## گام ۵: Failure Analyzer (Integration)

### پرامپت Codex

```
Create Failure Analyzer in src/aria/failures/analyzer.py:

```python
"""
Failure Analyzer.

Integrates classification, clustering, and pattern detection.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.artifacts.schemas.failure import FailureRecord, FailureCluster
from .classifier import FailureClassifier
from .store import get_failure_store
from .clusterer import get_clusterer
from .patterns import PatternDetector, DetectedPattern, RootCauseSuggestion

logger = get_logger(__name__)


class FailureAnalysisReport(BaseModel):
    """
    Complete failure analysis report.
    """
    report_id: str = Field(default_factory=lambda: f"report-{datetime.utcnow().timestamp()}")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    analysis_window_hours: int
    
    # Summary
    total_failures: int
    unique_fingerprints: int
    
    # Clusters
    clusters: list[FailureCluster] = Field(default_factory=list)
    top_cluster: FailureCluster | None = None
    
    # Patterns
    patterns: list[DetectedPattern] = Field(default_factory=list)
    
    # Root cause suggestions
    suggestions: list[RootCauseSuggestion] = Field(default_factory=list)
    
    # Health assessment
    health_score: float = 1.0  # 0-1, lower = worse
    health_summary: str = ""


class FailureAnalyzer:
    """
    Main entry point for failure analysis.
    
    Coordinates:
    - Classification
    - Storage
    - Clustering
    - Pattern detection
    - Root cause analysis
    
    Example:
        analyzer = get_analyzer()
        
        # Record a failure
        await analyzer.record_failure(
            error_message="Element not found",
            component="hand",
            context={"trace_id": "..."},
        )
        
        # Generate analysis
        report = await analyzer.analyze(hours=24)
        print(report.health_summary)
    """
    
    def __init__(self):
        self._classifier = FailureClassifier()
        self._store = get_failure_store()
        self._clusterer = get_clusterer()
        self._pattern_detector = PatternDetector()
    
    async def record_failure(
        self,
        error_message: str,
        stack_trace: str | None = None,
        context: dict[str, Any] | None = None,
        component: str | None = None,
    ) -> FailureRecord:
        """
        Record and classify a failure.
        
        Args:
            error_message: The error message
            stack_trace: Optional stack trace
            context: Additional context (trace_id, step_id, etc.)
            component: Source component
        
        Returns:
            Classified FailureRecord
        """
        # Classify
        record = self._classifier.classify(
            error_message=error_message,
            stack_trace=stack_trace,
            context=context,
            component=component,
        )
        
        # Store
        self._store.store(record)
        
        return record
    
    async def analyze(
        self,
        hours: int = 24,
    ) -> FailureAnalysisReport:
        """
        Generate comprehensive failure analysis.
        
        Args:
            hours: Analysis window
        
        Returns:
            FailureAnalysisReport with clusters, patterns, suggestions
        """
        # Get recent failures
        recent = self._store.get_recent(hours=hours, limit=10000)
        
        # Cluster
        clusters = self._clusterer.cluster_recent(hours=hours)
        
        # Detect patterns
        patterns = self._pattern_detector.detect_patterns(hours=hours)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(clusters, patterns)
        
        # Calculate health score
        health_score, health_summary = self._calculate_health(recent, clusters, patterns)
        
        report = FailureAnalysisReport(
            analysis_window_hours=hours,
            total_failures=len(recent),
            unique_fingerprints=len(set(r.fingerprint for r in recent)),
            clusters=clusters,
            top_cluster=clusters[0] if clusters else None,
            patterns=patterns,
            suggestions=suggestions,
            health_score=health_score,
            health_summary=health_summary,
        )
        
        # Emit event
        emit_event(
            "failure.analysis.completed",
            {
                "report_id": report.report_id,
                "total_failures": report.total_failures,
                "clusters": len(clusters),
                "patterns": len(patterns),
                "health_score": health_score,
            },
        )
        
        logger.info(
            "Failure analysis complete",
            failures=report.total_failures,
            clusters=len(clusters),
            patterns=len(patterns),
            health=f"{health_score:.2f}",
        )
        
        return report
    
    def _generate_suggestions(
        self,
        clusters: list[FailureCluster],
        patterns: list[DetectedPattern],
    ) -> list[RootCauseSuggestion]:
        """Generate root cause suggestions."""
        suggestions = []
        
        # From patterns
        for pattern in patterns:
            if pattern.root_cause_hypothesis:
                suggestions.append(RootCauseSuggestion(
                    suggestion_id=f"sug-{pattern.pattern_id}",
                    pattern_id=pattern.pattern_id,
                    hypothesis=pattern.root_cause_hypothesis,
                    likelihood=pattern.confidence,
                    supporting_evidence=pattern.evidence,
                    recommended_actions=[pattern.suggested_action] if pattern.suggested_action else [],
                ))
        
        # From top clusters
        for cluster in clusters[:3]:  # Top 3 clusters
            if cluster.failure_count >= 5:
                suggestions.append(RootCauseSuggestion(
                    suggestion_id=f"sug-cluster-{cluster.cluster_id}",
                    pattern_id="",
                    hypothesis=f"Recurring {cluster.primary_category.value} issue in {cluster.primary_source.value}",
                    likelihood=ConfidenceLevel.MEDIUM,
                    supporting_evidence=[
                        f"Occurred {cluster.failure_count} times",
                        f"Message: {cluster.representative_message[:100]}",
                    ],
                    recommended_actions=[
                        f"Review {cluster.primary_source.value} implementation",
                        "Check for environment or configuration changes",
                    ],
                ))
        
        return suggestions
    
    def _calculate_health(
        self,
        recent: list[FailureRecord],
        clusters: list[FailureCluster],
        patterns: list[DetectedPattern],
    ) -> tuple[float, str]:
        """Calculate overall health score and summary."""
        score = 1.0
        issues = []
        
        # Deduct for failure count
        if len(recent) > 100:
            score -= 0.2
            issues.append(f"High failure volume ({len(recent)})")
        elif len(recent) > 50:
            score -= 0.1
        
        # Deduct for clusters
        if len(clusters) > 10:
            score -= 0.2
            issues.append(f"Many failure clusters ({len(clusters)})")
        elif len(clusters) > 5:
            score -= 0.1
        
        # Deduct for critical patterns
        from .patterns import PatternType
        spike_patterns = [p for p in patterns if p.pattern_type == PatternType.SPIKE]
        if spike_patterns:
            score -= 0.3
            issues.append("Active failure spike detected")
        
        cascade_patterns = [p for p in patterns if p.pattern_type == PatternType.CASCADE]
        if cascade_patterns:
            score -= 0.2
            issues.append("Cascade failures detected")
        
        # Ensure score stays in bounds
        score = max(0.0, min(1.0, score))
        
        # Generate summary
        if score >= 0.8:
            summary = "System health is good. Few failures detected."
        elif score >= 0.5:
            summary = f"System health is degraded. Issues: {', '.join(issues)}"
        else:
            summary = f"System health is poor. Critical issues: {', '.join(issues)}"
        
        return score, summary


# Import for type hint
from .patterns import ConfidenceLevel


# Singleton
_analyzer: FailureAnalyzer | None = None


def get_analyzer() -> FailureAnalyzer:
    """Get the failure analyzer."""
    global _analyzer
    if _analyzer is None:
        _analyzer = FailureAnalyzer()
    return _analyzer
```
```

---

## گام ۶: API Endpoints

### پرامپت Codex

```
Create Failure API in src/aria/api/routes/failures.py:

```python
"""
Failure Taxonomy API endpoints.
"""

from fastapi import APIRouter, Query

from aria.failures import get_analyzer, get_failure_store, get_clusterer
from aria.core.artifacts.schemas.failure import FailureCategory, FailureSource

router = APIRouter()


@router.post("/failures")
async def record_failure(
    error_message: str,
    stack_trace: str | None = None,
    component: str | None = None,
    trace_id: str | None = None,
    step_id: str | None = None,
):
    """
    Record a new failure.
    """
    analyzer = get_analyzer()
    
    context = {}
    if trace_id:
        context["trace_id"] = trace_id
    if step_id:
        context["step_id"] = step_id
    
    record = await analyzer.record_failure(
        error_message=error_message,
        stack_trace=stack_trace,
        context=context,
        component=component,
    )
    
    return {
        "failure_id": record.failure_id,
        "category": record.category.value,
        "severity": record.severity.value,
        "source": record.source.value,
        "fingerprint": record.fingerprint,
    }


@router.get("/failures/analysis")
async def get_analysis(hours: int = Query(24, ge=1, le=168)):
    """
    Get failure analysis report.
    """
    analyzer = get_analyzer()
    report = await analyzer.analyze(hours=hours)
    
    return {
        "report_id": report.report_id,
        "window_hours": report.analysis_window_hours,
        "total_failures": report.total_failures,
        "unique_fingerprints": report.unique_fingerprints,
        "clusters": len(report.clusters),
        "patterns": len(report.patterns),
        "health_score": report.health_score,
        "health_summary": report.health_summary,
        "top_cluster": report.top_cluster.model_dump() if report.top_cluster else None,
        "suggestions": [s.model_dump() for s in report.suggestions[:5]],
    }


@router.get("/failures/clusters")
async def get_clusters(hours: int = Query(24, ge=1, le=168)):
    """
    Get failure clusters.
    """
    clusterer = get_clusterer()
    clusters = clusterer.cluster_recent(hours=hours)
    
    return {
        "clusters": [c.model_dump() for c in clusters],
    }


@router.get("/failures/recent")
async def get_recent_failures(
    hours: int = Query(24, ge=1, le=168),
    limit: int = Query(50, ge=1, le=500),
    category: FailureCategory | None = None,
    source: FailureSource | None = None,
):
    """
    Get recent failures with optional filtering.
    """
    store = get_failure_store()
    
    if category:
        from datetime import datetime, timedelta
        since = datetime.utcnow() - timedelta(hours=hours)
        records = store.get_by_category(category, since=since)
    elif source:
        from datetime import datetime, timedelta
        since = datetime.utcnow() - timedelta(hours=hours)
        records = store.get_by_source(source, since=since)
    else:
        records = store.get_recent(hours=hours, limit=limit)
    
    return {
        "failures": [
            {
                "failure_id": r.failure_id,
                "error_message": r.error_message[:200],
                "category": r.category.value,
                "severity": r.severity.value,
                "source": r.source.value,
                "occurred_at": r.occurred_at.isoformat(),
                "fingerprint": r.fingerprint,
            }
            for r in records[:limit]
        ],
    }


@router.get("/failures/{failure_id}")
async def get_failure(failure_id: str):
    """
    Get details of a specific failure.
    """
    store = get_failure_store()
    record = store.get(failure_id)
    
    if not record:
        return {"error": "Failure not found"}
    
    return record.model_dump()
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۹

- [ ] FailureClassifier با category/severity/source detection
- [ ] Fingerprint generation برای clustering
- [ ] FailureStore با indexing و filtering
- [ ] FailureClusterer با fingerprint-based clustering
- [ ] PatternDetector با ۶ نوع pattern
- [ ] FailureAnalyzer برای integration
- [ ] FailureAnalysisReport با health score
- [ ] RootCauseSuggestion generation
- [ ] API endpoint `/failures` POST کار می‌کند
- [ ] API endpoint `/failures/analysis` کار می‌کند
- [ ] API endpoint `/failures/clusters` کار می‌کند
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/failures/
├── __init__.py
├── classifier.py        # FailureClassifier
├── store.py             # FailureStore
├── clusterer.py         # FailureClusterer
├── patterns.py          # PatternDetector
└── analyzer.py          # FailureAnalyzer

src/aria/api/routes/
└── failures.py          # API endpoints
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 19 | Phase 14 (Failure Schema) | Phase 20 (Teacher) |
| | Phase 18 (Replay) | Phase 25 (Learning Guardrails) |

---

## ➡️ فاز بعدی

[Phase 20: Teacher Feedback System](phase-20-teacher-feedback.md) 🆕
