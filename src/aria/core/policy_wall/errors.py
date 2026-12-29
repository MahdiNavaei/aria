"""Policy wall exceptions."""

from __future__ import annotations


class PolicyEvaluationError(RuntimeError):
    """Raised when policy evaluation cannot complete safely."""

