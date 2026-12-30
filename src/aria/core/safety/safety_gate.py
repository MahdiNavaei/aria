"""Safety Gate for ARIA."""

from __future__ import annotations

from enum import Enum
from typing import Any, NamedTuple
from urllib.parse import urlparse

from aria.config import get_settings
from aria.core.safety.captcha_handler import CaptchaDetection, get_captcha_handler
from aria.core.safety.domain_policy import DomainAction, DomainCheckResult, get_domain_policy
from aria.core.safety.pii_handler import get_pii_handler
from aria.core.safety.rate_limiter import RateLimitResult, get_rate_limiter
from aria.core.safety.risk_detector import RiskAction, RiskAssessment, get_risk_detector
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SafetyDecision(str, Enum):
    """Final safety decision."""

    ALLOW = "allow"
    REQUIRE_HUMAN = "require_human"
    BLOCK = "block"
    RATE_LIMITED = "rate_limited"


class SafetyCheckResult(NamedTuple):
    """Result of complete safety check."""

    decision: SafetyDecision
    reason: str
    domain_check: DomainCheckResult | None
    risk_assessment: RiskAssessment | None
    rate_limit: RateLimitResult | None
    captcha_detection: CaptchaDetection | None
    hitl_request: dict | None


class SafetyGate:
    """Central safety gate for ARIA."""

    READ_ONLY_CAPABILITIES = {
        "web.extract",
        "web.screenshot",
        "web.get_text",
        "web.scroll",
        "web.wait",
    }

    def __init__(self) -> None:
        settings = get_settings()
        self._runtime_scope = current_task_scope()
        self.domain_policy = get_domain_policy()
        self.risk_detector = get_risk_detector()
        self.rate_limiter = get_rate_limiter()
        self.captcha_handler = get_captcha_handler()
        self.pii_handler = get_pii_handler()
        self._enabled = settings.safety.enabled

    def _scope_matches(self) -> bool:
        scope = current_task_scope()
        return scope is self._runtime_scope and (scope is None or active_task_scope(scope.session_id) is scope)

    @staticmethod
    def _context_user_preferences(context: dict[str, Any]) -> dict[str, Any]:
        prefs = context.get("user_preferences")
        if isinstance(prefs, dict):
            return prefs
        meta = context.get("metadata")
        if isinstance(meta, dict):
            nested = meta.get("user_preferences")
            if isinstance(nested, dict):
                return nested
        return {}

    @staticmethod
    def _context_bool(context: dict[str, Any], key: str) -> bool:
        value = context.get(key)
        if isinstance(value, bool):
            return value
        meta = context.get("metadata")
        if isinstance(meta, dict):
            nested = meta.get(key)
            if isinstance(nested, bool):
                return nested
        return False

    @staticmethod
    def _normalize_host(value: str) -> str:
        host = str(value or "").strip().lower()
        if not host:
            return ""
        host = host.replace("www.", "")
        return host

    def _is_user_approved_domain(self, url: str, context: dict[str, Any]) -> bool:
        # Goal-derived host hints cannot override an authenticated task's
        # explicit domain deny or require-human verdict.
        if current_task_scope() is not None:
            return False
        try:
            current_host = self._normalize_host(urlparse(url).netloc)
        except Exception:
            return False
        if not current_host:
            return False

        approved_raw = context.get("approved_domains")
        if not isinstance(approved_raw, list):
            meta = context.get("metadata")
            if isinstance(meta, dict):
                approved_raw = meta.get("approved_domains")
        approved = [
            self._normalize_host(str(item))
            for item in (approved_raw or [])
            if str(item).strip()
        ]
        if not approved:
            return False
        for host in approved:
            if current_host == host or current_host.endswith(f".{host}"):
                return True
        return False

    def _can_auto_confirm(self, context: dict[str, Any]) -> bool:
        if current_task_scope() is not None:
            return False
        prefs = self._context_user_preferences(context)
        auto_approve = bool(prefs.get("auto_approve", False))
        if auto_approve:
            return True
        if self._context_bool(context, "automation_mode"):
            return True
        # Scoped HITL approvals are injected into metadata by ExecutorNode and
        # should satisfy downstream confirm-only risk gates for the same step.
        if self._context_bool(context, "phase2_approved"):
            return True
        if self._context_bool(context, "judge_approved"):
            return True
        if self._context_bool(context, "recent_human_approval"):
            return True
        return False

    async def check_action(
        self,
        *,
        action_type: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> bool:
        """Perform a side-effect-free routing-time safety availability check.

        A confirmation requirement is routable because execution still enforces
        HITL. Blocked and require-human actions are not routable without richer
        ETAC approval context.
        """
        if not self._scope_matches():
            return False
        if not self._enabled:
            return True

        capability_map = {
            "hand.navigate": "web.navigate",
            "hand.click": "web.click",
            "hand.fill": "web.fill",
        }
        capability = capability_map.get(str(action_type), str(action_type))
        if capability.startswith("eye.") or capability.startswith("memory."):
            capability = "web.get_text"
        elif capability.startswith("coder."):
            capability = "ml.generate_cover_letter"

        url = context.get("url") or parameters.get("url")
        if url:
            domain_check = self.domain_policy.check(str(url), str(context.get("domain") or "job_apply"))
            if domain_check.action in {DomainAction.BLOCK, DomainAction.REQUIRE_HUMAN}:
                return False
            if domain_check.action == DomainAction.READ_ONLY and capability not in self.READ_ONLY_CAPABILITIES:
                return False

        assessment = self.risk_detector.assess(
            capability,
            {
                "parameters": parameters,
                "url": url,
                "domain": context.get("domain"),
                "has_observation": context.get("has_observation", True),
                "user_preferences": self._context_user_preferences(context),
            },
        )
        return assessment.action in {RiskAction.ALLOW, RiskAction.LOG, RiskAction.CONFIRM}

    async def pre_check(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> SafetyCheckResult:
        """Perform all pre-execution safety checks."""
        if not self._scope_matches():
            return SafetyCheckResult(SafetyDecision.BLOCK, "Invalid runtime scope", None, None, None, None, None)
        scope = current_task_scope()
        if scope is not None and ((context.get("session_id") not in (None, scope.session_id))
                                  or (context.get("user_id") not in (None, scope.user_id))):
            return SafetyCheckResult(SafetyDecision.BLOCK, "Invalid runtime principal", None, None, None, None, None)
        if not self._enabled:
            return SafetyCheckResult(
                decision=SafetyDecision.ALLOW,
                reason="Safety checks disabled",
                domain_check=None,
                risk_assessment=None,
                rate_limit=None,
                captcha_detection=None,
                hitl_request=None,
            )

        user_id = scope.user_id if scope is not None else context.get("user_id", "unknown")
        session_id = scope.session_id if scope is not None else context.get("session_id", "unknown")
        url = context.get("url") or parameters.get("url")
        domain_context = context.get("domain", "job_apply")

        domain_check = None
        if url:
            domain_check = self.domain_policy.check(url, domain_context)

            if domain_check.action == DomainAction.REQUIRE_HUMAN:
                # User-requested domains (extracted from the goal) must not block automation.
                if self._is_user_approved_domain(url, context):
                    logger.info(
                        "Auto-approving user-requested domain despite REQUIRE_HUMAN policy",
                        url=url,
                        domain=domain_context,
                    )
                else:
                    hitl_request = {
                        "request_id": f"domain_{session_id}",
                        "reason": "domain_requires_human",
                        "context": {
                            "url": url,
                            "domain": domain_check.domain,
                            "matched_rule": domain_check.matched_rule,
                        },
                        "timeout_seconds": 300,
                    }
                    return SafetyCheckResult(
                        decision=SafetyDecision.REQUIRE_HUMAN,
                        reason=domain_check.reason,
                        domain_check=domain_check,
                        risk_assessment=None,
                        rate_limit=None,
                        captcha_detection=None,
                        hitl_request=hitl_request,
                    )

            if not domain_check.allowed and not self._is_user_approved_domain(url, context):
                logger.warning(
                    "Domain blocked by policy",
                    url=url,
                    reason=domain_check.reason,
                )
                return SafetyCheckResult(
                    decision=SafetyDecision.BLOCK,
                    reason=domain_check.reason,
                    domain_check=domain_check,
                    risk_assessment=None,
                    rate_limit=None,
                    captcha_detection=None,
                    hitl_request=None,
                )
            if not domain_check.allowed and self._is_user_approved_domain(url, context):
                logger.info(
                    "Allowing user-requested domain for this task",
                    url=url,
                    domain=domain_context,
                )

            if (
                domain_check.action == DomainAction.READ_ONLY
                and capability not in self.READ_ONLY_CAPABILITIES
            ):
                return SafetyCheckResult(
                    decision=SafetyDecision.BLOCK,
                    reason=(
                        f"Domain is read-only, capability '{capability}' not allowed"
                    ),
                    domain_check=domain_check,
                    risk_assessment=None,
                    rate_limit=None,
                    captcha_detection=None,
                    hitl_request=None,
                )

        risk_assessment = self.risk_detector.assess(
            capability,
            {
                "parameters": parameters,
                "url": url,
                "domain": domain_context,
                "user_preferences": self._context_user_preferences(context),
                "has_observation": context.get("has_observation", False),
            },
        )

        rate_action = self._get_rate_action(capability)
        try:
            rate_limit = await self.rate_limiter.check(user_id, rate_action)
        except Exception:  # noqa: BLE001
            return SafetyCheckResult(SafetyDecision.BLOCK, "Rate quota check unavailable",
                                     domain_check, risk_assessment, None, None, None)

        if not rate_limit.allowed:
            logger.warning("Rate limit exceeded", user_id=user_id, action=rate_action)
            return SafetyCheckResult(
                decision=SafetyDecision.RATE_LIMITED,
                reason=(
                    f"Rate limit exceeded. Retry after {rate_limit.retry_after or 0:.0f} seconds."
                ),
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=None,
                hitl_request=None,
            )

        captcha_detection = None
        if context.get("page_source") or context.get("elements"):
            captcha_detection = await self.captcha_handler.detect_captcha(
                page_source=context.get("page_source"),
                elements=context.get("elements"),
                screenshot_ref=context.get("screenshot_ref"),
            )

            if captcha_detection.detected:
                captcha_result = await self.captcha_handler.handle_captcha(
                    captcha_detection,
                    session_id,
                    context,
                )

                if captcha_result.get("action") == "require_human":
                    return SafetyCheckResult(
                        decision=SafetyDecision.REQUIRE_HUMAN,
                        reason=captcha_result.get("reason", "captcha detected"),
                        domain_check=domain_check,
                        risk_assessment=risk_assessment,
                        rate_limit=rate_limit,
                        captcha_detection=captcha_detection,
                        hitl_request=captcha_result.get("hitl_request"),
                    )

        if risk_assessment.action == RiskAction.BLOCK:
            return SafetyCheckResult(
                decision=SafetyDecision.BLOCK,
                reason=risk_assessment.reason,
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=captcha_detection,
                hitl_request=None,
            )

        if risk_assessment.action == RiskAction.REQUIRE_HUMAN:
            hitl_request = {
                "request_id": f"risk_{session_id}_{capability}",
                "reason": "high_risk_action",
                "context": {
                    "capability": capability,
                    "parameters": self.pii_handler.mask_dict(parameters),
                    "risk_level": risk_assessment.level.value,
                    "risk_factors": risk_assessment.factors,
                },
                "timeout_seconds": 300,
            }

            return SafetyCheckResult(
                decision=SafetyDecision.REQUIRE_HUMAN,
                reason=risk_assessment.reason,
                domain_check=domain_check,
                risk_assessment=risk_assessment,
                rate_limit=rate_limit,
                captcha_detection=captcha_detection,
                hitl_request=hitl_request,
            )

        if risk_assessment.action == RiskAction.CONFIRM:
            if not self._can_auto_confirm(context):
                hitl_request = {
                    "request_id": f"risk_{session_id}_{capability}",
                    "reason": "risk_confirmation_required",
                    "context": {
                        "capability": capability,
                        "parameters": self.pii_handler.mask_dict(parameters),
                        "risk_level": risk_assessment.level.value,
                        "risk_factors": risk_assessment.factors,
                    },
                    "timeout_seconds": 300,
                }
                return SafetyCheckResult(
                    decision=SafetyDecision.REQUIRE_HUMAN,
                    reason=risk_assessment.reason,
                    domain_check=domain_check,
                    risk_assessment=risk_assessment,
                    rate_limit=rate_limit,
                    captcha_detection=captcha_detection,
                    hitl_request=hitl_request,
                )
            logger.info(
                "Confirmation gate satisfied by configured approval context",
                capability=capability,
                user_id=user_id,
                phase2_approved=self._context_bool(context, "phase2_approved"),
                recent_human_approval=self._context_bool(context, "recent_human_approval"),
                judge_approved=self._context_bool(context, "judge_approved"),
                automation_mode=self._context_bool(context, "automation_mode"),
                auto_approve=bool(self._context_user_preferences(context).get("auto_approve", False)),
            )

        try:
            rate_limit = await self.rate_limiter.consume(user_id, rate_action)
        except Exception:  # noqa: BLE001
            return SafetyCheckResult(SafetyDecision.BLOCK, "Rate quota reservation unavailable",
                                     domain_check, risk_assessment, None, captcha_detection, None)
        if not rate_limit.allowed:
            return SafetyCheckResult(SafetyDecision.RATE_LIMITED, "Rate quota exhausted",
                                     domain_check, risk_assessment, rate_limit, captcha_detection, None)
        self.risk_detector.record_action(capability, context)

        return SafetyCheckResult(
            decision=SafetyDecision.ALLOW,
            reason="All safety checks passed",
            domain_check=domain_check,
            risk_assessment=risk_assessment,
            rate_limit=rate_limit,
            captcha_detection=captcha_detection,
            hitl_request=None,
        )

    async def check_reviewed_fill(self, proof: Any) -> SafetyCheckResult:
        """Non-consuming, exact reviewed-fill safety assessment.

        The action still requires independent permission, firewall, sandbox,
        trust, kill switch, effect/approval CAS and final retained dispatch.
        No raw input or page source is returned, recorded, or emitted here.
        """
        from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness  # noqa: PLC0415

        def blocked(reason: str) -> SafetyCheckResult:
            return SafetyCheckResult(SafetyDecision.BLOCK, reason, None, None, None, None, None)

        if not self._scope_matches() or not self._enabled or type(proof) is not ReviewedFillReadiness:
            return blocked("Exact review safety check unavailable")
        try:
            context = await proof.boundary_context()
            private_parameters = await proof.inspect_risk_parameters()
            source = await proof.inspect_page_source()
            if context is None or private_parameters is None or source is None:
                return blocked("Exact review observation unavailable")
            url = context["observed_url"]
            domain_check = self.domain_policy.check(url, context["domain"])
            if not domain_check.allowed or domain_check.action != DomainAction.ALLOW:
                return blocked("Reviewed destination requires independent domain authorization")
            assessment = self.risk_detector.assess("web.fill", {
                "parameters": private_parameters, "url": url, "domain": context["domain"],
                "has_observation": True,
            })
            if assessment.action in {RiskAction.BLOCK, RiskAction.REQUIRE_HUMAN}:
                return blocked("Reviewed fill has independent elevated risk")
            limit = await self.rate_limiter.check(context["user_id"], self._get_rate_action("web.fill"))
            if not limit.allowed:
                return SafetyCheckResult(SafetyDecision.RATE_LIMITED, "Reviewed fill rate limited",
                                         domain_check, assessment, limit, None, None)
            detection = await self.captcha_handler.detect_captcha(page_source=source)
            if detection.detected:
                return SafetyCheckResult(SafetyDecision.REQUIRE_HUMAN, "Captcha requires separate human intervention",
                                         domain_check, assessment, limit, None, None)
            if not await proof.validate_current():
                return blocked("Exact review is no longer ready")
            # Advisory only: no rate consumption or risk event/record. The final
            # executor must account for the actual action exactly once.
            return SafetyCheckResult(SafetyDecision.ALLOW, "Reviewed fill safety check passed",
                                     domain_check, assessment, limit, None, None)
        except Exception:  # noqa: BLE001
            return blocked("Exact review safety check failed")

    async def post_check(
        self,
        capability: str,
        result: dict[str, Any],
        context: dict[str, Any],
    ) -> dict:
        """Perform post-execution safety checks."""
        warnings: list[dict[str, Any]] = []

        if isinstance(result, dict):
            if get_settings().safety.pii.detect:
                result_str = str(result)
                pii_matches = self.pii_handler.detect(result_str)
                if pii_matches:
                    warnings.append(
                        {
                            "type": "pii_detected",
                            "count": len(pii_matches),
                            "types": list(
                                {match.pii_type.value for match in pii_matches}
                            ),
                        },
                    )

        new_url = result.get("url") or result.get("current_url")
        expected_url = context.get("expected_url")

        if new_url and expected_url:
            if not new_url.startswith(expected_url.split("?")[0]):
                domain_check = self.domain_policy.check(
                    new_url,
                    context.get("domain", "job_apply"),
                )
                if not domain_check.allowed:
                    warnings.append(
                        {
                            "type": "unexpected_navigation_blocked",
                            "url": new_url,
                            "reason": domain_check.reason,
                        },
                    )

        if warnings:
            logger.warning(
                "Post-check warnings",
                capability=capability,
                warnings=warnings,
            )

        return {"warnings": warnings}

    def _get_rate_action(self, capability: str) -> str:
        if "submit" in capability.lower():
            return "submit"
        if "apply" in capability.lower():
            return "apply"
        if "login" in capability.lower():
            return "login"
        return "default"

    def disable(self) -> None:
        """Disable safety checks (for testing only)."""
        logger.warning("Safety checks DISABLED")
        self._enabled = False

    def enable(self) -> None:
        """Enable safety checks."""
        logger.info("Safety checks enabled")
        self._enabled = True


_safety_gate: SafetyGate | None = None


def get_safety_gate() -> SafetyGate:
    """Get safety gate singleton."""
    global _safety_gate
    scope = current_task_scope()
    if scope is not None:
        if active_task_scope(scope.session_id) is not scope:
            raise RuntimeError("task_runtime_scope_invalid")
        return scope.service("safety_gate", SafetyGate)
    if _safety_gate is None:
        _safety_gate = SafetyGate()
    return _safety_gate
