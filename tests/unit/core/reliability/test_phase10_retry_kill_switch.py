from __future__ import annotations

from aria.core.config import get_feature_flag_manager
from aria.core.reliability.retry_stream import classify_retry_route


def test_phase10_retry_escalation_kill_switch_routes_to_dlq() -> None:
    manager = get_feature_flag_manager()
    manager.set_flag("PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION", enabled=True)
    try:
        decision = classify_retry_route(failure_class="NETWORK", retry_attempt=1)
        assert str(decision.route) == "dlq"
        assert decision.reason == "phase10_retry_escalation_disabled"
    finally:
        manager.set_flag("PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION", enabled=False)
