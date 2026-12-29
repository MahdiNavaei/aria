"""Event validation before publish (size, required fields, PII checks)."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ValidationResult(BaseModel):
    """Validation output for one event payload."""

    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class EventValidator:
    """Validate event payloads against ARIA observability constraints."""

    MAX_PAYLOAD_KB = 256
    REQUIRED_BASE_FIELDS = (
        "schema_version",
        "event_id",
        "event_type",
        "produced_at",
        "created_at",
        "session_id",
        "trace_id",
        "run_id",
        "correlation_id",
        "causation_id",
        "event_key",
        "agent_role",
        "producer",
        "retry_count",
        "trace_context",
    )
    CANONICAL_IDENTIFIER_FIELDS = (
        "operation_id",
        "action_id",
        "idempotency_key",
    )

    PII_PATTERNS = (
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "email"),
        (r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b", "phone"),
        (r"\b\d{10}\b", "national_id"),
        (r"password[\"']?\s*[:=]\s*[\"']?[^\"']+", "password"),
    )

    def __init__(self, *, require_canonical_identifiers: bool = False) -> None:
        self.require_canonical_identifiers = require_canonical_identifiers
        self._pii_regexes = [
            (re.compile(pattern, re.IGNORECASE), name)
            for pattern, name in self.PII_PATTERNS
        ]

    def validate_event(self, event: dict[str, Any]) -> ValidationResult:
        """Validate one event dictionary."""
        errors: list[str] = []
        warnings: list[str] = []

        ok_size, size_error = self.check_payload_size(event)
        if not ok_size and size_error:
            errors.append(size_error)

        ok_fields, missing_fields = self.check_required_fields(event)
        if not ok_fields:
            errors.extend(missing_fields)

        ok_pii, pii_errors = self.check_pii_exclusion(event)
        if not ok_pii:
            errors.extend(pii_errors)

        ok_format, format_warnings = self.check_format(event)
        if not ok_format:
            warnings.extend(format_warnings)

        return ValidationResult(valid=not errors, errors=errors, warnings=warnings)

    def check_payload_size(
        self,
        event: dict[str, Any],
        max_kb: int | None = None,
    ) -> tuple[bool, str | None]:
        """Check payload serialized size."""
        cap_kb = max_kb or self.MAX_PAYLOAD_KB
        try:
            raw = json.dumps(event, default=str, ensure_ascii=False)
            size_kb = len(raw.encode("utf-8")) / 1024
        except Exception as exc:  # noqa: BLE001
            return False, f"Cannot serialize event payload: {exc}"

        if size_kb > cap_kb:
            return False, f"Payload too large: {size_kb:.1f}KB > {cap_kb}KB"
        return True, None

    def check_required_fields(self, event: dict[str, Any]) -> tuple[bool, list[str]]:
        """Check base required envelope fields."""
        required_fields = list(self.REQUIRED_BASE_FIELDS)
        if self.require_canonical_identifiers:
            required_fields.extend(self.CANONICAL_IDENTIFIER_FIELDS)
        missing = [
            f"Missing required field: {field}"
            for field in required_fields
            if field not in event
        ]
        return len(missing) == 0, missing

    def check_pii_exclusion(self, event: dict[str, Any]) -> tuple[bool, list[str]]:
        """Find raw PII patterns in payload recursively."""
        errors: list[str] = []

        def _scan(value: Any, path: str) -> None:
            if isinstance(value, str):
                for regex, pii_name in self._pii_regexes:
                    if regex.search(value):
                        errors.append(f"PII detected ({pii_name}) at {path}")
            elif isinstance(value, dict):
                for key, nested in value.items():
                    _scan(nested, f"{path}.{key}")
            elif isinstance(value, list):
                for idx, nested in enumerate(value):
                    _scan(nested, f"{path}[{idx}]")

        _scan(event, "root")
        return len(errors) == 0, errors

    @staticmethod
    def check_format(event: dict[str, Any]) -> tuple[bool, list[str]]:
        """Check format conventions and emit warnings."""
        warnings: list[str] = []

        for field in ("produced_at", "timestamp", "created_at"):
            value = event.get(field)
            if isinstance(value, str):
                try:
                    datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    warnings.append(f"Field {field} is not ISO-8601 format")

        for field in ("screenshot_ref", "dom_snapshot_ref", "observation_ref"):
            value = event.get(field)
            if not value:
                continue
            if isinstance(value, str) and not value.startswith(("s3://", "file://", "ref:")):
                warnings.append(f"Field {field} should use ref scheme")

        return len(warnings) == 0, warnings


_validator: EventValidator | None = None


def get_event_validator() -> EventValidator:
    """Return singleton event validator."""
    global _validator  # noqa: PLW0603
    if _validator is None:
        _validator = EventValidator()
    return _validator


def validate_event(event: dict[str, Any]) -> ValidationResult:
    """Validate one event dictionary with singleton validator."""
    return get_event_validator().validate_event(event)
