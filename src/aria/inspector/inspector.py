"""Why NOT? Inspector core — aggregates reasons from all sources."""

from __future__ import annotations

from typing import Any

from aria.core.trust.envelope import get_trust_envelope
from aria.inspector.response import NotReason, ReasonType, Severity, Suggestion, WhyNotResponse
from aria.routing.records import get_record_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class WhyNotInspector:
    """Answers: 'Why was this action not executed?'"""

    def __init__(self) -> None:
        self._record_store = get_record_store()
        self._trust_envelope = get_trust_envelope()

    async def inspect(
        self,
        action: str,
        trace_id: str | None = None,
        step_id: str | None = None,
        intent_id: str | None = None,
    ) -> WhyNotResponse:
        response = WhyNotResponse(action=action, trace_id=trace_id, step_id=step_id, intent_id=intent_id, status="NOT_EXECUTED")

        await self._collect_etac_reasons(response, action, trace_id, intent_id)
        await self._collect_trust_reasons(response, action)
        await self._collect_safety_reasons(response, action)
        await self._collect_skill_reasons(response, action)
        self._generate_suggestions(response)
        response.generate_summary()

        logger.info(
            "Why NOT? inspection",
            action=action,
            reasons=len(response.reasons),
            primary=response.primary_reason.reason_type.value if response.primary_reason else None,
        )
        return response

    async def inspect_trace(self, trace_id: str) -> list[WhyNotResponse]:
        responses: list[WhyNotResponse] = []
        for record in self._record_store.get_for_trace(trace_id):
            if not record.selected_tool:
                responses.append(await self.inspect(action=record.intent_goal, trace_id=trace_id, intent_id=record.intent_id))
        return responses

    # ------------------------------------------------------------------
    # Reason collectors
    # ------------------------------------------------------------------

    async def _collect_etac_reasons(self, response: WhyNotResponse, action: str, trace_id: str | None, intent_id: str | None = None) -> None:
        if not trace_id:
            return
        tool = self._action_to_tool(action)
        for record in self._record_store.get_for_trace(trace_id):
            if tool and tool in record.rejections:
                for rej in record.rejections[tool]:
                    response.add_reason(NotReason(
                        reason_type=self._map_constraint(rej.get("constraint_type", "")),
                        severity=Severity.WARNING,
                        message=rej.get("message", "Tool rejected by ETAC"),
                        code=f"ETAC_{rej.get('constraint_type', 'UNKNOWN')}",
                        component="etac",
                        details=rej.get("details", {}),
                    ))

    async def _collect_trust_reasons(self, response: WhyNotResponse, action: str) -> None:
        level = self._trust_envelope.level
        constraints = self._trust_envelope.get_constraints()

        if constraints.is_capability_blocked(action):
            response.add_reason(NotReason(
                reason_type=ReasonType.TRUST,
                severity=Severity.ERROR,
                message=f"'{action}' blocked at trust level {level.value}",
                code=f"TRUST_{level.value.upper()}_BLOCKED",
                component="trust_envelope",
                details={"trust_level": level.value},
            ))
        if constraints.should_ask_human(action):
            response.add_reason(NotReason(
                reason_type=ReasonType.TRUST,
                severity=Severity.WARNING,
                message=f"'{action}' requires human confirmation at trust level {level.value}",
                code="TRUST_REQUIRES_HUMAN",
                component="trust_envelope",
                details={"trust_level": level.value},
            ))

    async def _collect_safety_reasons(self, response: WhyNotResponse, action: str) -> None:
        blocked = [("payment.", "SAFETY_NO_PAYMENT"), ("account.delete", "SAFETY_NO_DELETE"), (".destructive", "SAFETY_NO_DESTRUCTIVE")]
        for pattern, code in blocked:
            if pattern in action:
                response.add_reason(NotReason(
                    reason_type=ReasonType.SAFETY,
                    severity=Severity.ERROR,
                    message=f"'{action}' blocked by safety policy",
                    code=code,
                    component="safety_gate",
                    details={"pattern": pattern},
                ))

    # ------------------------------------------------------------------
    # Suggestions
    # ------------------------------------------------------------------

    def _generate_suggestions(self, response: WhyNotResponse) -> None:
        for reason in response.reasons:
            for s in self._suggestions_for(reason):
                response.add_suggestion(s)

    @staticmethod
    def _suggestions_for(reason: NotReason) -> list[Suggestion]:
        out: list[Suggestion] = []
        if reason.reason_type == ReasonType.TRUST:
            if "BLOCKED" in (reason.code or ""):
                out.append(Suggestion(action="wait_for_trust_recovery", description="Wait for trust recovery", priority=2))
                out.append(Suggestion(action="manual_trust_boost", description="Confirm trust via human oversight", priority=1))
            if "REQUIRES_HUMAN" in (reason.code or ""):
                out.append(Suggestion(action="request_human_confirmation", description="Request human confirmation", priority=1, auto_applicable=True))
        elif reason.reason_type == ReasonType.UIREF:
            out.append(Suggestion(action="refresh_observation", description="Re-analyze the UI", priority=1, auto_applicable=True))
            out.append(Suggestion(action="add_alternative_locator", description="Add alternative locators", priority=2))
        elif reason.reason_type == ReasonType.PRECONDITION:
            out.append(Suggestion(action="check_prerequisites", description="Verify prerequisites", priority=1))
        elif reason.reason_type == ReasonType.SAFETY:
            out.append(Suggestion(action="review_safety_policy", description="Review safety policies", priority=1))
        return out

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _action_to_tool(action: str) -> str | None:
        if action.startswith("eye."):
            return "eye"
        if action.startswith(("hand.", "web.", "desktop.")):
            return "hand"
        if action.startswith("coder."):
            return "coder"
        if action.startswith("memory."):
            return "memory"
        return None

    async def _collect_skill_reasons(
        self,
        response: WhyNotResponse,
        action: str,
    ) -> None:
        """Check if the action failed due to missing or low-confidence skills."""
        try:
            from aria.core.artifacts.store import get_artifact_store, ArtifactStatus  # noqa: PLC0415

            store = get_artifact_store()
            # Check if there's a skill artifact for this capability
            tool = self._action_to_tool(action)
            if not tool:
                return

            store._load_index()
            index = getattr(store, "_index", None) or {}
            matching = [
                m for m in index.values()
                if m.artifact_type.value == "skill"
                and (tool in str(m.tags) or action in m.name)
            ]

            if not matching:
                response.add_reason(NotReason(
                    reason_type=ReasonType.SKILL,
                    severity=Severity.INFO,
                    message=f"No learned skill found for '{action}'",
                    code="SKILL_MISSING",
                    component="skill_registry",
                    details={"action": action},
                ))
            else:
                for skill_meta in matching:
                    if skill_meta.status == ArtifactStatus.QUARANTINED:
                        response.add_reason(NotReason(
                            reason_type=ReasonType.SKILL,
                            severity=Severity.WARNING,
                            message=f"Skill '{skill_meta.name}' is quarantined (low confidence)",
                            code="SKILL_QUARANTINED",
                            component="skill_registry",
                            details={"skill": skill_meta.name, "status": skill_meta.status.value},
                        ))
                    elif skill_meta.use_count > 0:
                        success_rate = skill_meta.success_count / max(1, skill_meta.use_count)
                        if success_rate < 0.5:
                            response.add_reason(NotReason(
                                reason_type=ReasonType.SKILL,
                                severity=Severity.WARNING,
                                message=f"Skill '{skill_meta.name}' has low success rate ({success_rate:.0%})",
                                code="SKILL_LOW_SUCCESS",
                                component="skill_registry",
                                details={"skill": skill_meta.name, "success_rate": success_rate},
                            ))
        except Exception as exc:
            logger.debug("Skill reason collection failed", error=str(exc))

    @staticmethod
    def _map_constraint(ct: str) -> ReasonType:
        return {"TRUST_LEVEL": ReasonType.TRUST, "PRECONDITION": ReasonType.PRECONDITION, "UI_UNKNOWN": ReasonType.UIREF, "SAFETY": ReasonType.SAFETY}.get(ct, ReasonType.UNKNOWN)


_inspector: WhyNotInspector | None = None


def get_inspector() -> WhyNotInspector:
    global _inspector  # noqa: PLW0603
    if _inspector is None:
        _inspector = WhyNotInspector()
    return _inspector
