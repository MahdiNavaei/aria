"""Governance gates for learning artifact promotion."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aria.config import ARIASettings, get_settings
from aria.core.learning_artifacts.models import ArtifactType, LearningArtifact, RiskLevel


@dataclass(slots=True)
class GovernanceDecision:
    """Gate decision output."""

    allowed: bool
    reason_code: str
    message: str
    details: dict[str, Any]


def protected_learning_environment(env: object) -> bool:
    """Only explicitly local/development/test environments permit unsigned drills."""
    return str(env or "").strip().lower() not in {"local", "dev", "development", "test", "testing"}


def production_auto_apply_guard(settings_obj: ARIASettings | None = None) -> GovernanceDecision:
    """Require manual learning application in every protected environment."""

    settings = settings_obj if settings_obj is not None else get_settings()
    protected = protected_learning_environment(settings.env)
    auto_apply = bool(settings.learning_artifacts.auto_apply_in_production)
    if protected and auto_apply:
        return GovernanceDecision(
            allowed=False,
            reason_code="learning_auto_apply_forbidden_in_production",
            message="Production must keep learning.auto_apply disabled by default.",
            details={"protected_environment": protected, "auto_apply_in_production": auto_apply},
        )
    return GovernanceDecision(
        allowed=True,
        reason_code="learning_auto_apply_guard_pass",
        message="Auto-apply guard satisfied.",
        details={"protected_environment": protected, "auto_apply_in_production": auto_apply},
    )


def evaluate_policy_patch_candidate(
    *,
    artifact: LearningArtifact,
    judge_accept: bool,
    judge_score: int,
    judge_threshold: int,
    two_step_override: bool,
    rejection_count: int,
) -> GovernanceDecision:
    """Hard gates for PolicyPatch promotion readiness."""

    cfg = get_settings().learning_artifacts
    if artifact.artifact_type != ArtifactType.POLICY_PATCH:
        return GovernanceDecision(
            allowed=True,
            reason_code="non_policy_patch_bypass",
            message="PolicyPatch-specific gate bypassed for non-policy artifact.",
            details={"artifact_type": artifact.artifact_type.value},
        )
    if not judge_accept:
        return GovernanceDecision(
            allowed=False,
            reason_code="judge_rejected",
            message="Policy patch requires Judge.accept=true.",
            details={"judge_score": judge_score},
        )
    if int(judge_score) < int(judge_threshold):
        return GovernanceDecision(
            allowed=False,
            reason_code="judge_score_below_threshold",
            message="Judge score is below promotion threshold.",
            details={"judge_score": int(judge_score), "threshold": int(judge_threshold)},
        )
    if artifact.risk_level == RiskLevel.HIGH and cfg.high_risk_override_requires_two_step and not two_step_override:
        return GovernanceDecision(
            allowed=False,
            reason_code="high_risk_requires_two_step_approval",
            message="High-risk policy patch requires explicit two-step approval override.",
            details={"risk_level": artifact.risk_level.value},
        )
    if cfg.two_rejections_quarantine and int(rejection_count) >= 2:
        return GovernanceDecision(
            allowed=False,
            reason_code="policy_patch_quarantined_after_rejections",
            message="Patch rejected twice; quarantine requires human intervention.",
            details={"rejection_count": int(rejection_count)},
        )
    return GovernanceDecision(
        allowed=True,
        reason_code="policy_patch_candidate_approved",
        message="Policy patch candidate passed governance gates.",
        details={"judge_score": int(judge_score), "threshold": int(judge_threshold)},
    )


def validate_patch_permission_invariants(payload: dict[str, Any]) -> GovernanceDecision:
    """Policy-as-code lint to prevent privilege expansion and safety bypass."""

    raw = str(payload).lower()
    blocked_tokens = (
        "safety.enabled: false",
        "\"safety\": false",
        "disable_safety",
        "allow_all_domains",
        "allow_all_tools",
        "allow_privilege_escalation",
    )
    for token in blocked_tokens:
        if token in raw:
            return GovernanceDecision(
                allowed=False,
                reason_code="policy_patch_expands_permissions",
                message="Patch attempts to relax core safety/least-privilege invariants.",
                details={"matched_token": token},
            )
    return GovernanceDecision(
        allowed=True,
        reason_code="policy_patch_invariants_pass",
        message="Patch invariant checks passed.",
        details={},
    )

