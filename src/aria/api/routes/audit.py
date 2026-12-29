"""Audit trail API endpoints for compliance reporting.

Based on AudAgent pattern - provides query and export capabilities
for the audit trail maintained by AuditLogger.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/audit/trail")
async def get_audit_trail(
    hours: int = Query(24, ge=1, le=720),
    audit_type: str | None = Query(None, description="Filter: ownership, forgetting, deletion, compliance"),
) -> dict[str, Any]:
    """Get recent audit entries for compliance review."""
    from aria.utils.audit import get_audit_logger  # noqa: PLC0415

    audit = get_audit_logger()
    entries = audit.get_audit_trail(hours=hours, audit_type=audit_type)
    return {
        "count": len(entries),
        "hours": hours,
        "filter": audit_type,
        "entries": entries,
    }


@router.get("/audit/summary")
async def get_audit_summary() -> dict[str, Any]:
    """Get audit summary statistics for dashboard."""
    from aria.utils.audit import get_audit_logger  # noqa: PLC0415

    audit = get_audit_logger()
    all_entries = audit.get_audit_trail(hours=168)  # Last 7 days

    # Count by type
    by_type: dict[str, int] = {}
    for entry in all_entries:
        t = entry.get("type", "unknown")
        by_type[t] = by_type.get(t, 0) + 1

    return {
        "total_entries_7d": len(all_entries),
        "by_type": by_type,
        "deletions": by_type.get("deletion", 0),
        "forgettings": by_type.get("forgetting", 0),
        "ownership_assignments": by_type.get("ownership", 0),
        "compliance_actions": by_type.get("compliance", 0),
    }


@router.get("/audit/export")
async def export_audit(
    hours: int = Query(24, ge=1, le=720),
) -> JSONResponse:
    """Export audit trail as downloadable JSON for compliance reporting."""
    from aria.utils.audit import get_audit_logger  # noqa: PLC0415

    audit = get_audit_logger()
    entries = audit.get_audit_trail(hours=hours)

    return JSONResponse(
        content={
            "export_type": "compliance_audit",
            "period_hours": hours,
            "entry_count": len(entries),
            "entries": entries,
        },
        headers={
            "Content-Disposition": f"attachment; filename=aria_audit_trail_{hours}h.json",
        },
    )
