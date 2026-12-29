"""Redaction and outbound payload minimization for teacher/judge adapters."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from aria.core.security.redaction import get_shared_redactor


_DEFAULT_TOKEN_PATTERNS = (
    r"(?i)\b(api[_-]?key|token|secret|password)\s*[:=]\s*\S+",
    r"\bsk-[A-Za-z0-9]{12,}\b",
)
_DEFAULT_EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
_DEFAULT_PHONE_PATTERN = r"\b(?:\+?\d{1,3}[ -]?)?(?:\d[ -]?){9,12}\b"
_DEFAULT_ADDRESS_PATTERN = r"\b\d{1,6}\s+[A-Za-z0-9.\- ]+\s+(?:Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Drive|Dr)\b"
_DEFAULT_FORBIDDEN_RAW_KEYS = {
    "raw_html",
    "raw_text",
    "resume_text",
    "resume_raw",
    "page_content",
    "page_html",
    "full_dom",
    "screenshot_base64",
}
_REDACTED_FIELD_PREFIX = "redacted_"


@dataclass(frozen=True, slots=True)
class OutboundRedactionPolicy:
    """Configuration for outbound redaction and truncation."""

    max_chars: int = 3_500
    max_string_chars: int = 500
    max_items_per_list: int = 12


class OutboundRedactor:
    """Apply minimum-necessary redaction before external model calls."""

    def __init__(self, policy: OutboundRedactionPolicy | None = None) -> None:
        self._policy = policy or OutboundRedactionPolicy()
        self._token_patterns, self._email_pattern, self._phone_pattern, self._address_pattern, self._forbidden_raw_keys = (
            self._load_rules()
        )

    @staticmethod
    def _project_root() -> Path:
        return Path(__file__).resolve().parents[4]

    def _load_rules(
        self,
    ) -> tuple[tuple[re.Pattern[str], ...], re.Pattern[str], re.Pattern[str], re.Pattern[str], set[str]]:
        rule_path = self._project_root() / "contracts" / "teacher_judge" / "redaction_rules.yml"
        if not rule_path.exists():
            token_patterns = tuple(re.compile(pat) for pat in _DEFAULT_TOKEN_PATTERNS)
            return (
                token_patterns,
                re.compile(_DEFAULT_EMAIL_PATTERN),
                re.compile(_DEFAULT_PHONE_PATTERN),
                re.compile(_DEFAULT_ADDRESS_PATTERN, re.IGNORECASE),
                set(_DEFAULT_FORBIDDEN_RAW_KEYS),
            )
        data = yaml.safe_load(rule_path.read_text(encoding="utf-8")) or {}
        raw_keys = {
            str(item).strip().lower()
            for item in data.get("forbidden_raw_keys", [])
            if str(item).strip()
        } or set(_DEFAULT_FORBIDDEN_RAW_KEYS)
        pii_map = {
            str(item.get("name") or "").strip().lower(): str(item.get("pattern") or "").strip()
            for item in data.get("pii_patterns", [])
            if isinstance(item, dict)
        }
        token_list = [
            str(item).strip()
            for item in data.get("secret_patterns", [])
            if str(item).strip()
        ] or list(_DEFAULT_TOKEN_PATTERNS)
        token_patterns = tuple(re.compile(pat) for pat in token_list)
        email_pattern = re.compile(pii_map.get("email") or _DEFAULT_EMAIL_PATTERN)
        phone_pattern = re.compile(pii_map.get("phone") or _DEFAULT_PHONE_PATTERN)
        address_pattern = re.compile(
            pii_map.get("address") or _DEFAULT_ADDRESS_PATTERN,
            re.IGNORECASE,
        )
        return token_patterns, email_pattern, phone_pattern, address_pattern, raw_keys

    def redact_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Return redacted payload with bounded size."""
        redacted = self._redact_value(value=dict(payload or {}), key="")
        bounded = self._enforce_max_size(redacted)
        return bounded

    def sanitize_text(self, value: str) -> str:
        """Redact common secrets/PII markers in text."""
        text = str(value or "")
        text = self._email_pattern.sub("[REDACTED_EMAIL]", text)
        text = self._phone_pattern.sub("[REDACTED_PHONE]", text)
        text = self._address_pattern.sub("[REDACTED_ADDRESS]", text)
        for pattern in self._token_patterns:
            text = pattern.sub("[REDACTED_SECRET]", text)
        redactor = get_shared_redactor()
        text, _ = redactor.redact_text(text)
        if len(text) > self._policy.max_string_chars:
            original_length = len(text)
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
            text = (
                f"{text[: self._policy.max_string_chars]}"
                f"...<truncated:{original_length} chars,digest:{digest}>"
            )
        return text

    def contains_forbidden_raw(self, payload: dict[str, Any]) -> bool:
        """Return true when payload still includes forbidden raw fields."""
        for key, value in payload.items():
            lowered = str(key or "").strip().lower()
            if lowered in self._forbidden_raw_keys:
                return True
            if isinstance(value, dict) and self.contains_forbidden_raw(value):
                return True
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and self.contains_forbidden_raw(item):
                        return True
        return False

    def _redact_value(self, *, value: Any, key: str) -> Any:
        lowered = str(key or "").strip().lower()
        if lowered in {"token", "password", "secret", "api_key", "access_token", "authorization"}:
            digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:12]
            return f"[REDACTED_SECRET_FIELD:{lowered}:digest:{digest}]"
        if lowered in self._forbidden_raw_keys:
            digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:12]
            return f"[REDACTED_RAW_FIELD:{lowered}:digest:{digest}]"

        if isinstance(value, dict):
            cleaned: dict[str, Any] = {}
            for item_key, item_value in value.items():
                normalized = str(item_key)
                lowered_key = normalized.strip().lower()
                if lowered_key in self._forbidden_raw_keys:
                    replacement_key = f"{_REDACTED_FIELD_PREFIX}{normalized}"
                    cleaned[replacement_key] = self._redact_value(
                        value=item_value,
                        key=normalized,
                    )
                    continue
                cleaned[normalized] = self._redact_value(value=item_value, key=normalized)
            return cleaned
        if isinstance(value, list):
            clipped = value[: self._policy.max_items_per_list]
            return [self._redact_value(value=item, key=key) for item in clipped]
        if isinstance(value, str):
            return self.sanitize_text(value)
        return value

    def _enforce_max_size(self, payload: dict[str, Any]) -> dict[str, Any]:
        serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        if len(serialized) <= self._policy.max_chars:
            return payload

        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        clipped = serialized[: self._policy.max_chars]
        return {
            "redacted_digest": digest,
            "truncated": True,
            "payload_preview": clipped,
        }
