---
title: "Phase 23: Data Governance & Compliance — حاکمیت داده و انطباق"
version: v1.0
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-22"]
enables: ["phase-24"]
is_new: true
---

# فاز ۲۳: Data Governance & Compliance 🆕

> **یادداشت مسیر (به‌روزشده):** مسیر canonical پیاده‌سازی این فاز `src/aria/governance/` است. ارجاع‌های `src/aria/core/data_governance` در این سند حالت legacy دارند.

## 🎯 هدف فاز

پیاده‌سازی **Data Governance & Compliance System** — سیستم کامل برای:
- **Data Retention & Deletion Policy** — سیاست نگهداری و حذف داده
- **Compliance Mapping (GDPR-style)** — نگاشت الزامات compliance
- **Retention QA Matrix** — تست‌های validation حذف داده
- **User Rights & Controls** — کنترل‌های کاربر برای داده‌هایش

هدف این است که:
- حداقل‌سازی retention غیرضروری
- جلوگیری از silent data hoarding
- حفظ اعتماد کاربر
- اجتناب از ریسک قانونی و عملیاتی

> 🎯 **اهمیت:** داده‌ای که lifetime واضحی ندارد، یک liability است. Trust با جمع‌آوری data ساخته نمی‌شود، بلکه با رها کردن safe data ساخته می‌شود.

## 🧠 مفهوم کلیدی

### اصول کلیدی

```
✅ Data Minimization: فقط داده‌ای که لازم است نگه دار
✅ Explicit Lifetime: هر دسته داده یک retention window دارد
✅ Deletion is First-Class: حذف intentional، logged، verifiable است
✅ Separation of Concerns: حذف data نباید system integrity را بشکند
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│              Data Governance & Compliance System                │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │  Data Request    │   (Create, Read, Update, Delete)          │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌─────────────────────────────────────┐                         │
│  │      Data Classifier                 │                         │
│  │  • Classify data category            │                         │
│  │  • Determine retention policy        │                         │
│  │  • Check deletion eligibility         │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Retention Manager               │                         │
│  │  • Track retention windows           │                         │
│  │  • Trigger deletion                  │                         │
│  │  • Preserve audit integrity          │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Deletion Engine                 │                         │
│  │  • Hard delete (credentials)         │                         │
│  │  • Logical delete (memory/skills)    │                         │
│  │  • Redaction (audit logs)            │                         │
│  └─────────────────┬───────────────────┘                         │
│                    │                                              │
│                    ▼                                              │
│  ┌─────────────────────────────────────┐                         │
│  │      Audit Logger                    │                         │
│  │  • Log all deletion actions          │                         │
│  │  • Preserve audit trail              │                         │
│  └─────────────────────────────────────┘                         │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۲۲ تکمیل شده باشد
python -c "from aria.core.knowledge_decay import get_knowledge_decay_manager; print('Decay OK')"
```

### ایجاد ساختار فولدرها

```bash
mkdir -p src/aria/core/data_governance
touch src/aria/core/data_governance/__init__.py
touch src/aria/core/data_governance/classification.py
touch src/aria/core/data_governance/retention.py
touch src/aria/core/data_governance/deletion.py
touch src/aria/core/data_governance/compliance.py
touch src/aria/core/data_governance/schema.py
```

---

## بخش ۱: Data Classification

### گام ۱: Data Categories Schema

### توضیحات

تعریف 6 دسته داده با قوانین retention و deletion متمایز.

### پرامپت Codex

```
Create Data Classification Schema in src/aria/core/data_governance/schema.py:

```python
# src/aria/core/data_governance/schema.py
"""
Data Governance & Compliance Schema.

Defines data categories, retention policies, and deletion rules.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DataCategory(str, Enum):
    """Six data categories in ARIA."""
    USER_PROVIDED = "user_provided"
    CREDENTIALS_SECRETS = "credentials_secrets"
    EXECUTION_ARTIFACTS = "execution_artifacts"
    MEMORY_LEARNED = "memory_learned"
    LOGS_AUDIT = "logs_audit"
    SYSTEM_METADATA = "system_metadata"


class DeletionType(str, Enum):
    """Types of deletion."""
    HARD_DELETE = "hard_delete"  # Physically removed
    LOGICAL_DELETE = "logical_delete"  # Removed from active use
    REDACTION = "redaction"  # Personal data removed, structure preserved


class RetentionPolicy(BaseModel):
    """Retention policy for a data category."""
    category: DataCategory
    retention_window_days: Optional[int] = Field(None, description="Retention window in days")
    retention_while_active: bool = Field(False, description="Retain while active")
    deletion_type: DeletionType = Field(..., description="Type of deletion")
    deletion_triggers: List[str] = Field(..., description="Triggers for deletion")
    audit_required: bool = Field(default=True)


class DeletionRecord(BaseModel):
    """Record of a deletion action."""
    deletion_id: str = Field(..., description="Unique deletion identifier")
    data_category: DataCategory = Field(..., description="Category of deleted data")
    trigger: str = Field(..., description="Deletion trigger")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    operator: str = Field(..., description="System or user")
    data_ids: List[str] = Field(..., description="IDs of deleted data")
    deletion_type: DeletionType = Field(..., description="Type of deletion")
    audit_log_id: Optional[str] = Field(None, description="Audit log reference")


# Retention policies for each category
RETENTION_POLICIES: Dict[DataCategory, RetentionPolicy] = {
    DataCategory.USER_PROVIDED: RetentionPolicy(
        category=DataCategory.USER_PROVIDED,
        retention_while_active=True,
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["user_deletion_request", "account_closure", "explicit_replacement"],
        audit_required=True
    ),
    DataCategory.CREDENTIALS_SECRETS: RetentionPolicy(
        category=DataCategory.CREDENTIALS_SECRETS,
        retention_window_days=None,  # TTL-based
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["ttl_expiry", "manual_revoke", "suspected_compromise"],
        audit_required=True
    ),
    DataCategory.EXECUTION_ARTIFACTS: RetentionPolicy(
        category=DataCategory.EXECUTION_ARTIFACTS,
        retention_window_days=30,
        deletion_type=DeletionType.LOGICAL_DELETE,
        deletion_triggers=["task_completion_grace_period", "user_purge", "storage_pressure"],
        audit_required=True
    ),
    DataCategory.MEMORY_LEARNED: RetentionPolicy(
        category=DataCategory.MEMORY_LEARNED,
        retention_while_active=True,  # Governed by Knowledge Decay Policy
        deletion_type=DeletionType.LOGICAL_DELETE,
        deletion_triggers=["forgetting_decision", "user_triggered_purge", "model_deprecation"],
        audit_required=True
    ),
    DataCategory.LOGS_AUDIT: RetentionPolicy(
        category=DataCategory.LOGS_AUDIT,
        retention_window_days=365,  # Long-lived for compliance
        deletion_type=DeletionType.REDACTION,
        deletion_triggers=["legal_expiry_window", "explicit_compliance_rule"],
        audit_required=True
    ),
    DataCategory.SYSTEM_METADATA: RetentionPolicy(
        category=DataCategory.SYSTEM_METADATA,
        retention_window_days=None,  # Long-lived
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["version_deprecation", "environment_teardown"],
        audit_required=False
    ),
}
```

---

## بخش ۲: Retention Manager

### گام ۲: Retention Tracking

### توضیحات

پیاده‌سازی manager که retention windows را track می‌کند و deletion triggers را activate می‌کند.

### پرامپت Codex

```
Create Retention Manager in src/aria/core/data_governance/retention.py:

```python
# src/aria/core/data_governance/retention.py
"""
Data Retention Manager.

Tracks retention windows and triggers deletion.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from aria.core.data_governance.schema import (
    DataCategory,
    RetentionPolicy,
    RETENTION_POLICIES
)


class RetentionManager:
    """Manages data retention."""
    
    def __init__(self):
        self.policies = RETENTION_POLICIES
    
    def check_retention_expiry(
        self,
        category: DataCategory,
        created_at: datetime,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Check if retention period has expired.
        
        Args:
            category: Data category
            created_at: When data was created
            context: Additional context
            
        Returns:
            True if retention expired
        """
        context = context or {}
        policy = self.policies.get(category)
        
        if not policy:
            return False
        
        # If retention_while_active, check if still active
        if policy.retention_while_active:
            is_active = context.get("is_active", False)
            if is_active:
                return False
        
        # Check retention window
        if policy.retention_window_days:
            age = datetime.utcnow() - created_at
            if age > timedelta(days=policy.retention_window_days):
                return True
        
        return False
    
    def get_deletion_triggers(
        self,
        category: DataCategory
    ) -> List[str]:
        """Get applicable deletion triggers for category."""
        policy = self.policies.get(category)
        if not policy:
            return []
        return policy.deletion_triggers


def get_retention_manager() -> RetentionManager:
    """Get singleton retention manager."""
    return RetentionManager()
```

---

## بخش ۳: Deletion Engine

### گام ۳: Deletion System

### توضیحات

پیاده‌سازی engine که deletion را execute می‌کند (Hard, Logical, Redaction).

### پرامپت Codex

```
Create Deletion Engine in src/aria/core/data_governance/deletion.py:

```python
# src/aria/core/data_governance/deletion.py
"""
Data Deletion Engine.

Executes deletion actions (hard, logical, redaction).
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from aria.core.data_governance.schema import (
    DataCategory,
    DeletionType,
    DeletionRecord,
    RETENTION_POLICIES
)
from aria.core.data_governance.retention import RetentionManager


class DeletionEngine:
    """Engine for executing data deletion."""
    
    def __init__(self, retention_manager: Optional[RetentionManager] = None):
        self.retention_manager = retention_manager or RetentionManager()
        self.policies = RETENTION_POLICIES
    
    async def delete_data(
        self,
        category: DataCategory,
        data_ids: List[str],
        trigger: str,
        operator: str = "system",
        context: Optional[Dict[str, Any]] = None
    ) -> DeletionRecord:
        """
        Delete data based on category and trigger.
        
        Args:
            category: Data category
            data_ids: IDs of data to delete
            trigger: Deletion trigger
            operator: Who triggered deletion (system/user)
            context: Additional context
            
        Returns:
            DeletionRecord
        """
        context = context or {}
        policy = self.policies.get(category)
        
        if not policy:
            raise ValueError(f"No policy for category: {category}")
        
        # Check if trigger is valid
        if trigger not in policy.deletion_triggers:
            raise ValueError(f"Invalid trigger {trigger} for category {category}")
        
        # Execute deletion based on type
        if policy.deletion_type == DeletionType.HARD_DELETE:
            await self._hard_delete(category, data_ids, context)
        elif policy.deletion_type == DeletionType.LOGICAL_DELETE:
            await self._logical_delete(category, data_ids, context)
        elif policy.deletion_type == DeletionType.REDACTION:
            await self._redact(category, data_ids, context)
        
        # Create deletion record
        deletion_record = DeletionRecord(
            deletion_id=f"del-{datetime.utcnow().timestamp()}",
            data_category=category,
            trigger=trigger,
            operator=operator,
            data_ids=data_ids,
            deletion_type=policy.deletion_type
        )
        
        # Log deletion
        if policy.audit_required:
            await self._log_deletion(deletion_record)
        
        return deletion_record
    
    async def _hard_delete(
        self,
        category: DataCategory,
        data_ids: List[str],
        context: Dict[str, Any]
    ):
        """Hard delete: physically remove data."""
        if category == DataCategory.USER_PROVIDED:
            # Remove from primary storage
            await self._remove_user_data(data_ids)
        elif category == DataCategory.CREDENTIALS_SECRETS:
            # Secure wipe
            await self._wipe_credentials(data_ids)
        elif category == DataCategory.SYSTEM_METADATA:
            # Safe to delete
            await self._remove_metadata(data_ids)
    
    async def _logical_delete(
        self,
        category: DataCategory,
        data_ids: List[str],
        context: Dict[str, Any]
    ):
        """Logical delete: remove from active use, preserve metadata."""
        if category == DataCategory.EXECUTION_ARTIFACTS:
            # Remove binary data, keep metadata
            await self._remove_artifact_binaries(data_ids)
        elif category == DataCategory.MEMORY_LEARNED:
            # Remove from retrieval & execution
            await self._remove_from_retrieval(data_ids)
    
    async def _redact(
        self,
        category: DataCategory,
        data_ids: List[str],
        context: Dict[str, Any]
    ):
        """Redaction: remove personal data, preserve structure."""
        if category == DataCategory.LOGS_AUDIT:
            # Redact personal identifiers
            await self._redact_audit_logs(data_ids)
    
    async def _remove_user_data(self, data_ids: List[str]):
        """Remove user-provided data."""
        # Implementation: remove from storage
        pass
    
    async def _wipe_credentials(self, data_ids: List[str]):
        """Secure wipe credentials."""
        # Implementation: secure wipe
        pass
    
    async def _remove_artifact_binaries(self, data_ids: List[str]):
        """Remove artifact binaries, keep metadata."""
        # Implementation: remove binaries
        pass
    
    async def _remove_from_retrieval(self, data_ids: List[str]):
        """Remove from retrieval & execution."""
        # Implementation: mark as non-retrievable
        pass
    
    async def _redact_audit_logs(self, data_ids: List[str]):
        """Redact personal identifiers from audit logs."""
        # Implementation: redact PII
        pass
    
    async def _remove_metadata(self, data_ids: List[str]):
        """Remove system metadata."""
        # Implementation: remove metadata
        pass
    
    async def _log_deletion(self, record: DeletionRecord):
        """Log deletion for audit."""
        from aria.core.observability import get_audit_logger
        logger = get_audit_logger()
        await logger.log_deletion(record)


def get_deletion_engine() -> DeletionEngine:
    """Get singleton deletion engine."""
    return DeletionEngine()
```

---

## بخش ۴: Compliance Mapping

### گام ۴: GDPR-Style Compliance

### توضیحات

پیاده‌سازی mapping برای الزامات GDPR-style compliance (engineering view).

### پرامپت Codex

```
Create Compliance Mapping in src/aria/core/data_governance/compliance.py:

```python
# src/aria/core/data_governance/compliance.py
"""
Compliance Mapping (GDPR-Style).

Engineering-aligned compliance without legal overreach.
"""

from typing import Dict, Any
from aria.core.data_governance.schema import DataCategory


class ComplianceMapper:
    """Maps GDPR-style requirements to ARIA implementation."""
    
    # GDPR Article → ARIA Implementation mapping
    GDPR_MAPPING: Dict[str, Dict[str, Any]] = {
        "Art.5": {
            "requirement": "Data Minimization",
            "implementation": "Retention windows explicit",
            "aria_component": "RetentionManager"
        },
        "Art.6": {
            "requirement": "Lawful Basis for Processing",
            "implementation": "Consent/HITL + Purpose tags",
            "aria_component": "UIContractValidator"
        },
        "Art.12-14": {
            "requirement": "Transparency",
            "implementation": "Data Transparency Page",
            "aria_component": "DataTransparencyUI"
        },
        "Art.15": {
            "requirement": "Right of Access",
            "implementation": "Export summary data",
            "aria_component": "DataExportService"
        },
        "Art.16": {
            "requirement": "Right to Rectification",
            "implementation": "UI edit/reset",
            "aria_component": "UserContextManager"
        },
        "Art.17": {
            "requirement": "Right to Erasure",
            "implementation": "Hard/Logical Delete",
            "aria_component": "DeletionEngine"
        },
        "Art.18": {
            "requirement": "Right to Restriction",
            "implementation": "Quarantine",
            "aria_component": "QuarantineManager"
        },
        "Art.20": {
            "requirement": "Data Portability",
            "implementation": "Export readable format",
            "aria_component": "DataExportService"
        },
        "Art.25": {
            "requirement": "Privacy by Design",
            "implementation": "TTL, Forgetting",
            "aria_component": "KnowledgeDecayManager"
        },
        "Art.30": {
            "requirement": "Records of Processing",
            "implementation": "Audit logs",
            "aria_component": "AuditLogger"
        },
        "Art.32": {
            "requirement": "Security",
            "implementation": "Secrets mgmt + encryption",
            "aria_component": "SecretsManager"
        },
    }
    
    def get_implementation_for_article(self, article: str) -> Dict[str, Any]:
        """Get ARIA implementation for GDPR article."""
        return self.GDPR_MAPPING.get(article, {})
    
    def get_all_implementations(self) -> Dict[str, Dict[str, Any]]:
        """Get all GDPR → ARIA mappings."""
        return self.GDPR_MAPPING


def get_compliance_mapper() -> ComplianceMapper:
    """Get singleton compliance mapper."""
    return ComplianceMapper()
```

---

## بخش ۵: User Rights & Controls

### گام ۵: User Data Controls

### توضیحات

پیاده‌سازی کنترل‌های کاربر برای داده‌هایش.

### پرامپت Codex

```
Add User Data Controls to src/aria/core/data_governance/user_controls.py:

```python
# src/aria/core/data_governance/user_controls.py
"""
User Rights & Controls.

User-facing controls for their data.
"""

from typing import List, Dict, Any
from aria.core.data_governance.schema import DataCategory
from aria.core.data_governance.deletion import DeletionEngine


class UserDataControls:
    """User-facing data controls."""
    
    def __init__(self, deletion_engine: Optional[DeletionEngine] = None):
        self.deletion_engine = deletion_engine or DeletionEngine()
    
    async def request_data_deletion(
        self,
        user_id: str,
        categories: List[DataCategory]
    ) -> Dict[str, Any]:
        """
        User requests deletion of their data.
        
        Args:
            user_id: User identifier
            categories: Categories to delete
            
        Returns:
            Deletion results
        """
        results = {}
        
        for category in categories:
            # Get user's data IDs for this category
            data_ids = await self._get_user_data_ids(user_id, category)
            
            # Delete data
            deletion_record = await self.deletion_engine.delete_data(
                category=category,
                data_ids=data_ids,
                trigger="user_deletion_request",
                operator=f"user:{user_id}"
            )
            
            results[category.value] = {
                "deleted_count": len(data_ids),
                "deletion_id": deletion_record.deletion_id
            }
        
        return results
    
    async def request_memory_purge(self, user_id: str) -> Dict[str, Any]:
        """User requests memory purge."""
        return await self.request_data_deletion(
            user_id,
            [DataCategory.MEMORY_LEARNED]
        )
    
    async def revoke_credentials(self, user_id: str) -> Dict[str, Any]:
        """User revokes credentials."""
        return await self.request_data_deletion(
            user_id,
            [DataCategory.CREDENTIALS_SECRETS]
        )
    
    async def _get_user_data_ids(
        self,
        user_id: str,
        category: DataCategory
    ) -> List[str]:
        """Get user's data IDs for a category."""
        # Implementation: query data store
        return []


def get_user_data_controls() -> UserDataControls:
    """Get singleton user data controls."""
    return UserDataControls()
```

---

## بخش ۶: Configuration

### گام ۶: Configuration File

### توضیحات

افزودن تنظیمات برای Data Governance.

### پرامپت Codex

```
Create configuration file config/data_governance.yaml:

```yaml
# config/data_governance.yaml
data_governance:
  # Enable data governance
  enabled: true
  
  # Retention settings per category
  retention:
    user_provided:
      while_active: true
      auto_expiry_days: null
    
    credentials_secrets:
      ttl_based: true
      default_ttl_hours: 24
    
    execution_artifacts:
      retention_days: 30
      grace_period_days: 7
    
    memory_learned:
      governed_by_decay_policy: true
    
    logs_audit:
      retention_days: 365
      redaction_on_user_delete: true
    
    system_metadata:
      retention_days: null  # Long-lived
  
  # Deletion settings
  deletion:
    hard_delete_enabled: true
    logical_delete_enabled: true
    redaction_enabled: true
    secure_wipe_enabled: true
  
  # User controls
  user_controls:
    allow_data_deletion: true
    allow_memory_purge: true
    allow_credential_revoke: true
    require_confirmation: true
  
  # Audit
  audit:
    log_all_deletions: true
    retention_days: 90
```

---

## بخش ۷: Test Matrix

### گام ۷: Retention QA Matrix

### توضیحات

ایجاد test matrix برای validation deletion behavior.

### پرامپت Codex

```
Create test file tests/test_data_governance.py:

```python
# tests/test_data_governance.py
"""
Data Governance & Compliance Test Matrix.

Validates retention, deletion, and compliance behavior.
"""

import pytest
from aria.core.data_governance import (
    get_deletion_engine,
    get_retention_manager,
    get_user_data_controls,
    DataCategory,
    DeletionType
)


class TestUserDataDeletion:
    """Test user data deletion."""
    
    def test_user_delete_hard_deletes(self):
        """RD-UD-01: User delete performs hard delete."""
        engine = get_deletion_engine()
        
        deletion_record = await engine.delete_data(
            category=DataCategory.USER_PROVIDED,
            data_ids=["doc-001"],
            trigger="user_deletion_request",
            operator="user:123"
        )
        
        assert deletion_record.deletion_type == DeletionType.HARD_DELETE
        assert deletion_record.trigger == "user_deletion_request"
    
    def test_replace_doc_removes_old(self):
        """RD-UD-02: Replace document removes old."""
        engine = get_deletion_engine()
        
        deletion_record = await engine.delete_data(
            category=DataCategory.USER_PROVIDED,
            data_ids=["old-doc-001"],
            trigger="explicit_replacement",
            operator="user:123"
        )
        
        assert deletion_record.deletion_type == DeletionType.HARD_DELETE


class TestCredentialsDeletion:
    """Test credentials deletion."""
    
    def test_ttl_expiry_revokes(self):
        """RD-CR-01: TTL expiry immediately revokes."""
        engine = get_deletion_engine()
        
        deletion_record = await engine.delete_data(
            category=DataCategory.CREDENTIALS_SECRETS,
            data_ids=["cred-001"],
            trigger="ttl_expiry",
            operator="system"
        )
        
        assert deletion_record.deletion_type == DeletionType.HARD_DELETE


class TestMemoryDeletion:
    """Test memory/skills deletion."""
    
    def test_forget_makes_non_retrievable(self):
        """RD-MEM-01: Forget makes non-retrievable."""
        engine = get_deletion_engine()
        
        deletion_record = await engine.delete_data(
            category=DataCategory.MEMORY_LEARNED,
            data_ids=["skill-001"],
            trigger="forgetting_decision",
            operator="system"
        )
        
        assert deletion_record.deletion_type == DeletionType.LOGICAL_DELETE


class TestAuditLogDeletion:
    """Test audit log deletion."""
    
    def test_user_delete_redacts_only(self):
        """RD-LOG-01: User delete redacts only."""
        engine = get_deletion_engine()
        
        deletion_record = await engine.delete_data(
            category=DataCategory.LOGS_AUDIT,
            data_ids=["log-001"],
            trigger="user_deletion_request",
            operator="user:123"
        )
        
        assert deletion_record.deletion_type == DeletionType.REDACTION
```

---

## چک‌لیست تکمیل فاز

- [ ] Schema کامل برای 6 دسته داده
- [ ] Retention Manager با window tracking
- [ ] Deletion Engine با 3 نوع deletion
- [ ] Compliance Mapping برای GDPR-style
- [ ] User Data Controls
- [ ] Configuration file
- [ ] Test Matrix کامل
- [ ] Unit tests
- [ ] Integration tests

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 23 | Phase 22 (Knowledge Decay) | Phase 24 (UI Design Spec) |

---

## ➡️ فاز بعدی

[Phase 24: UI Design Spec & Architecture RFC →](phase-24-ui-design-spec.md)
