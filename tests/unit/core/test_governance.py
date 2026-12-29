"""Tests for Data Governance & Compliance."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from aria.governance.compliance import ComplianceMapper
from aria.governance.deletion import DeletionEngine
from aria.governance.retention import RetentionManager
from aria.governance.schema import (
    RETENTION_POLICIES,
    DataCategory,
    DeletionType,
)
from aria.governance.user_controls import UserDataControls


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------


def test_retention_policies_all_categories() -> None:
    for cat in DataCategory:
        assert cat in RETENTION_POLICIES


def test_user_provided_hard_delete() -> None:
    p = RETENTION_POLICIES[DataCategory.USER_PROVIDED]
    assert p.deletion_type == DeletionType.HARD_DELETE


def test_logs_redaction() -> None:
    p = RETENTION_POLICIES[DataCategory.LOGS_AUDIT]
    assert p.deletion_type == DeletionType.REDACTION
    assert p.retention_window_days == 365


def test_memory_logical_delete() -> None:
    p = RETENTION_POLICIES[DataCategory.MEMORY_LEARNED]
    assert p.deletion_type == DeletionType.LOGICAL_DELETE


# ---------------------------------------------------------------------------
# Retention
# ---------------------------------------------------------------------------


def test_retention_expired() -> None:
    mgr = RetentionManager()
    old = datetime.now(UTC) - timedelta(days=60)
    assert mgr.check_expiry(DataCategory.EXECUTION_ARTIFACTS, old) is True  # 30-day window


def test_retention_not_expired() -> None:
    mgr = RetentionManager()
    recent = datetime.now(UTC) - timedelta(days=5)
    assert mgr.check_expiry(DataCategory.EXECUTION_ARTIFACTS, recent) is False


def test_retention_active_not_expired() -> None:
    mgr = RetentionManager()
    old = datetime.now(UTC) - timedelta(days=999)
    assert mgr.check_expiry(DataCategory.USER_PROVIDED, old, {"is_active": True}) is False


def test_retention_triggers() -> None:
    mgr = RetentionManager()
    triggers = mgr.get_triggers(DataCategory.CREDENTIALS_SECRETS)
    assert "ttl_expiry" in triggers


# ---------------------------------------------------------------------------
# Deletion
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_deletion_user_data() -> None:
    eng = DeletionEngine()
    rec = await eng.delete_data(DataCategory.USER_PROVIDED, ["doc-1"], "user_deletion_request", "user:u1")
    assert rec.deletion_type == DeletionType.HARD_DELETE
    assert rec.trigger == "user_deletion_request"


@pytest.mark.asyncio
async def test_deletion_credentials() -> None:
    eng = DeletionEngine()
    rec = await eng.delete_data(DataCategory.CREDENTIALS_SECRETS, ["cred-1"], "ttl_expiry")
    assert rec.deletion_type == DeletionType.HARD_DELETE


@pytest.mark.asyncio
async def test_deletion_memory() -> None:
    eng = DeletionEngine()
    rec = await eng.delete_data(DataCategory.MEMORY_LEARNED, ["skill-1"], "forgetting_decision")
    assert rec.deletion_type == DeletionType.LOGICAL_DELETE


@pytest.mark.asyncio
async def test_deletion_logs_redaction() -> None:
    eng = DeletionEngine()
    rec = await eng.delete_data(DataCategory.LOGS_AUDIT, ["log-1"], "legal_expiry_window")
    assert rec.deletion_type == DeletionType.REDACTION


@pytest.mark.asyncio
async def test_deletion_invalid_trigger() -> None:
    eng = DeletionEngine()
    with pytest.raises(ValueError, match="Invalid trigger"):
        await eng.delete_data(DataCategory.USER_PROVIDED, ["x"], "invalid_trigger")


# ---------------------------------------------------------------------------
# Compliance
# ---------------------------------------------------------------------------


def test_compliance_mapping() -> None:
    mapper = ComplianceMapper()
    art17 = mapper.get_for_article("Art.17")
    assert art17["requirement"] == "Right to Erasure"


def test_compliance_all() -> None:
    mapper = ComplianceMapper()
    all_m = mapper.get_all()
    assert len(all_m) >= 9


def test_compliance_components() -> None:
    mapper = ComplianceMapper()
    components = mapper.get_components_needed()
    assert "DeletionEngine" in components


# ---------------------------------------------------------------------------
# User Controls
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_user_deletion_request() -> None:
    ctrl = UserDataControls()
    result = await ctrl.request_deletion("u1", [DataCategory.USER_PROVIDED])
    assert "user_provided" in result


@pytest.mark.asyncio
async def test_user_purge_memory() -> None:
    ctrl = UserDataControls()
    result = await ctrl.purge_memory("u1")
    assert "memory_learned" in result


@pytest.mark.asyncio
async def test_user_revoke_credentials() -> None:
    ctrl = UserDataControls()
    result = await ctrl.revoke_credentials("u1")
    assert "credentials_secrets" in result
