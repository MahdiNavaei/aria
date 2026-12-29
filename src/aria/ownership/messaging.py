"""User-facing failure messages — non-technical, non-defensive."""

from __future__ import annotations

from typing import Any

from aria.ownership.schema import OWNERSHIP_MATRIX, OwnershipLayer

_SANITIZE = {
    "LLM": "ARIA",
    "model": "ARIA",
    "API": "system",
    "endpoint": "service",
    "exception": "issue",
    "stack trace": "details",
}


class FailureMessenger:
    """Generate user-friendly failure messages based on ownership."""

    def generate(self, owner: OwnershipLayer, context: dict[str, Any]) -> str:
        tpl = OWNERSHIP_MATRIX[owner].user_message_template
        details = context.get("user_friendly_details", context.get("message", ""))
        reason = context.get("user_friendly_reason", context.get("reason", ""))
        try:
            msg = tpl.format(details=details, reason=reason)
        except KeyError:
            msg = tpl
        return self._sanitize(msg)

    @staticmethod
    def _sanitize(msg: str) -> str:
        for tech, friendly in _SANITIZE.items():
            msg = msg.replace(tech, friendly)
        return msg


_messenger: FailureMessenger | None = None


def get_failure_messenger() -> FailureMessenger:
    global _messenger  # noqa: PLW0603
    if _messenger is None:
        _messenger = FailureMessenger()
    return _messenger
