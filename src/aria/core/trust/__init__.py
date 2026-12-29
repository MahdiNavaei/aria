"""Trust Envelope — runtime confidence control and RBAC."""

from __future__ import annotations

from aria.core.trust.constraints import ExecutionConstraints, LearningConstraints
from aria.core.trust.envelope import TrustEnvelope, TrustLevel, get_trust_envelope
from aria.core.trust.signals import SignalType, TrustSignal, collect_signals

__all__ = [
    "ExecutionConstraints",
    "LearningConstraints",
    "SignalType",
    "TrustEnvelope",
    "TrustLevel",
    "TrustSignal",
    "collect_signals",
    "get_trust_envelope",
]
