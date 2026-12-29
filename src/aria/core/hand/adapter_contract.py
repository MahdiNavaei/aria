"""Adapter evidence/contract enforcement helpers."""

from __future__ import annotations

from typing import Any

from aria.config import get_settings
from aria.core.hand.evidence_pack import ensure_evidence_pack
from aria.core.schemas.execution import ExecutionResult


class AdapterContractViolation(ValueError):
    """Raised when adapter execution result violates contract."""


_EXTERNAL_PREFIXES = ("web.", "desktop.", "cursor.", "ml.")


def is_external_action(capability: str) -> bool:
    value = str(capability or "").strip().lower()
    return value.startswith(_EXTERNAL_PREFIXES)


def ensure_adapter_result_contract(
    *,
    capability: str,
    result: ExecutionResult,
) -> None:
    """Ensure execution result includes required evidence for external actions."""

    cfg = get_settings().tooling_execution.evidence
    if not cfg.required_for_external_actions:
        return
    if not is_external_action(capability):
        return

    payload: dict[str, Any] = result.result if isinstance(result.result, dict) else {}
    evidence = payload.get("evidence_pack")
    if evidence is None:
        raise AdapterContractViolation("missing:evidence_pack")
    ensure_evidence_pack(evidence)
