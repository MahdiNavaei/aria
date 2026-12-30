"""Promotion service for governed learning artifact lifecycle."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import os
from pathlib import Path
from typing import Any

import yaml

from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.learning_artifacts.backend import RegistryBackend, build_registry_backend
from aria.core.hand.sandbox import get_sandbox_enforcer
from aria.core.learning_artifacts.break_glass import evaluate_break_glass
from aria.core.learning_artifacts.governance import (
    GovernanceDecision,
    evaluate_policy_patch_candidate,
    production_auto_apply_guard,
    validate_patch_permission_invariants,
)
from aria.core.learning_artifacts.models import (
    ArtifactType,
    LearningArtifact,
    PromotionState,
)
from aria.core.learning_artifacts.regression import run_eval_suite
from aria.core.learning_artifacts.rollout import evaluate_rollback_triggers
from aria.core.learning_artifacts.sandbox_probe import run_sandbox_enforcement_probe
from aria.core.learning_artifacts.shadow import evaluate_shadow
from aria.core.learning_artifacts.signing import (
    ARTIFACT_SIGNATURE_ALGORITHM,
    ensure_persisted_artifact_signature,
    resolve_signing_context,
)


@dataclass(slots=True)
class PromotionResult:
    """Structured result for one promotion service operation."""

    ok: bool
    artifact_id: str
    version: int
    state: str
    reason_code: str
    details: dict[str, Any]


class LearningPromotionService:
    """Governed lifecycle manager for policy/memory/eval artifacts."""

    def __init__(self, *, registry: RegistryBackend | None = None) -> None:
        settings = get_settings()
        self._cfg = settings.learning_artifacts
        registry_cfg = getattr(self._cfg, "registry", None)
        backend_mode = str(getattr(registry_cfg, "backend_mode", "filesystem") or "filesystem")
        artifacts_root = str(getattr(self._cfg, "artifacts_root", "artifacts") or "artifacts")
        self._registry = registry or build_registry_backend(
            mode=backend_mode,
            root_dir=artifacts_root,
        )
        self._rejections: dict[str, int] = {}

    def propose_artifact(
        self,
        *,
        artifact_type: ArtifactType,
        source_run_id: str,
        source_step_ids: list[str],
        created_by: str,
        payload: dict[str, Any],
        scope: str = "global",
        risk_level: str = "medium",
        teacher_critique_ref: str | None = None,
        judge_verdict_ref: str | None = None,
    ) -> LearningArtifact:
        """Create artifact in PROPOSED state."""

        return self._registry.create_artifact(
            artifact_type=artifact_type,
            source_run_id=source_run_id,
            source_step_ids=source_step_ids,
            created_by=created_by,
            payload=payload,
            scope=scope,
            risk_level=risk_level,  # type: ignore[arg-type]
            teacher_critique_ref=teacher_critique_ref,
            judge_verdict_ref=judge_verdict_ref,
        )

    def attach_judge_verdict(
        self,
        *,
        artifact: LearningArtifact,
        transition_id: str,
        judge_accept: bool,
        judge_score: int,
        reason_codes: list[str],
        two_step_override: bool = False,
    ) -> PromotionResult:
        """Apply JUDGED transition if governance gates pass."""

        threshold = int(self._cfg.judge_score_threshold)
        reject_count = self._rejections.get(artifact.artifact_id, 0)
        gate = evaluate_policy_patch_candidate(
            artifact=artifact,
            judge_accept=judge_accept,
            judge_score=judge_score,
            judge_threshold=threshold,
            two_step_override=two_step_override,
            rejection_count=reject_count,
        )
        if not gate.allowed:
            self._rejections[artifact.artifact_id] = reject_count + 1
            return PromotionResult(
                ok=False,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
                state=PromotionState.PROPOSED.value,
                reason_code=gate.reason_code,
                details={"message": gate.message, "reason_codes": list(reason_codes)},
            )
        self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.JUDGED,
            transition_id=transition_id,
            actor="judge",
            reason_code="judge_accepted",
            notes="Judge verdict attached",
            metrics_snapshot={"judge_score": judge_score, "reason_codes": list(reason_codes)},
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="judge_score",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=PromotionState.JUDGED.value,
            reason_code="judge_accepted",
            details={"judge_score": judge_score},
        )

    def run_shadow(
        self,
        *,
        artifact: LearningArtifact,
        transition_id: str,
        context: dict[str, Any],
    ) -> PromotionResult:
        """Run shadow mode and transition to SHADOW state."""

        result = evaluate_shadow(artifact=artifact, context=context)
        self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.SHADOW,
            transition_id=transition_id,
            actor="learning-shadow",
            reason_code="shadow_evaluation_completed",
            metrics_snapshot=result.model_dump(mode="json"),
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="shadow_would_have_fired",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=PromotionState.SHADOW.value,
            reason_code="shadow_evaluation_completed",
            details=result.model_dump(mode="json"),
        )

    def prepare_pr(self, *, artifact: LearningArtifact, transition_id: str) -> PromotionResult:
        """Move artifact to PR_READY state."""

        self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.PR_READY,
            transition_id=transition_id,
            actor="learning-promotion",
            reason_code="manual_pr_required",
            notes="Prepared for manual PR review",
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="manual_review_gate",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=PromotionState.PR_READY.value,
            reason_code="manual_pr_required",
            details={},
        )

    def enter_canary(
        self,
        *,
        artifact: LearningArtifact,
        transition_id: str,
        eval_cases: list[dict[str, Any]],
        canary_percent: int = 10,
    ) -> PromotionResult:
        """Enter CANARY after signing/eval/guard checks."""
        blocked = self._phase9_learning_apply_kill_switch(artifact=artifact)
        if blocked is not None:
            return blocked

        auto_apply_guard = production_auto_apply_guard()
        if not auto_apply_guard.allowed:
            return self._reject(artifact=artifact, reason=auto_apply_guard)

        sandbox_guard = self.validate_sandbox_runtime()
        if not sandbox_guard.allowed:
            return self._reject(artifact=artifact, reason=sandbox_guard)

        current = self._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version)
        signing_guard = self._verify_or_sign_artifact(
            artifact=artifact, allow_new=current.state == PromotionState.PR_READY,
        )
        if not signing_guard.allowed:
            return self._reject(artifact=artifact, reason=signing_guard)

        policy_lint = validate_patch_permission_invariants(artifact.payload)
        if not policy_lint.allowed:
            return self._reject(artifact=artifact, reason=policy_lint)

        eval_result = run_eval_suite(
            eval_cases=eval_cases,
            candidate_artifact_payload=artifact.payload,
            out_dir=str(self._registry.rollout_path(artifact.artifact_id).parent / "reports"),
        )
        self._registry.set_eval_report(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            report_path=eval_result.report_path,
        )
        if self._cfg.require_eval_green_before_canary and not eval_result.green:
            return PromotionResult(
                ok=False,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
                state=PromotionState.PR_READY.value,
                reason_code="eval_regression_failed",
                details={
                    "report_path": eval_result.report_path,
                    "failed": eval_result.failed,
                    "total": eval_result.total,
                },
            )

        snapshot = self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.CANARY,
            transition_id=transition_id,
            actor="learning-promotion",
            reason_code="canary_started",
            rollout_percent=canary_percent,
            notes="Entered canary rollout after eval/signing guards",
            metrics_snapshot={"eval_report": eval_result.report_path, "eval_green": eval_result.green},
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="eval_green",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=snapshot.state.value,
            reason_code="canary_started",
            details={"canary_percent": snapshot.rollout_percent, "eval_report": eval_result.report_path},
        )

    def promote_staged(
        self,
        *,
        artifact: LearningArtifact,
        transition_id: str,
        rollout_percent: int,
        segments: list[str] | None = None,
    ) -> PromotionResult:
        """Move artifact from CANARY to STAGED."""
        blocked = self._phase9_learning_apply_kill_switch(artifact=artifact)
        if blocked is not None:
            return blocked

        signing_guard = self._verify_or_sign_artifact(artifact=artifact, allow_new=False)
        if not signing_guard.allowed:
            current = self._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version)
            return PromotionResult(
                ok=False,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
                state=current.state.value,
                reason_code=signing_guard.reason_code,
                details={"message": signing_guard.message, **signing_guard.details},
            )

        snapshot = self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.STAGED,
            transition_id=transition_id,
            actor="learning-promotion",
            reason_code="staged_rollout",
            rollout_percent=rollout_percent,
            segments=segments or [],
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="staged_rollout",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=snapshot.state.value,
            reason_code="staged_rollout",
            details={"rollout_percent": snapshot.rollout_percent, "segments": snapshot.segments},
        )

    def promote_final(self, *, artifact: LearningArtifact, transition_id: str) -> PromotionResult:
        """Promote artifact to fully active state."""
        blocked = self._phase9_learning_apply_kill_switch(artifact=artifact)
        if blocked is not None:
            return blocked

        if self._cfg.require_canary_before_promote:
            current = self._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version)
            if current.state not in {PromotionState.STAGED, PromotionState.CANARY}:
                return PromotionResult(
                    ok=False,
                    artifact_id=artifact.artifact_id,
                    version=artifact.version,
                    state=current.state.value,
                    reason_code="canary_or_staged_required_before_promote",
                    details={"current_state": current.state.value},
                )
        signing_guard = self._verify_or_sign_artifact(artifact=artifact, allow_new=False)
        if not signing_guard.allowed:
            current = self._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version)
            return PromotionResult(
                ok=False,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
                state=current.state.value,
                reason_code=signing_guard.reason_code,
                details={"message": signing_guard.message, **signing_guard.details},
            )

        snapshot = self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.PROMOTED,
            transition_id=transition_id,
            actor="learning-promotion",
            reason_code="promotion_completed",
            rollout_percent=100,
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric="promotion_completed",
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=snapshot.state.value,
            reason_code="promotion_completed",
            details={"rollout_percent": snapshot.rollout_percent},
        )

    def evaluate_and_maybe_rollback(
        self,
        *,
        artifact: LearningArtifact,
        transition_id: str,
        metrics_window: dict[str, Any],
    ) -> PromotionResult:
        """Evaluate rollback triggers and apply rollback transition when needed."""
        blocked = self._phase9_learning_apply_kill_switch(artifact=artifact)
        if blocked is not None:
            return blocked

        evaluation = evaluate_rollback_triggers(metrics_window)
        if not evaluation.should_rollback:
            return PromotionResult(
                ok=True,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
                state=self._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version).state.value,
                reason_code="rollback_not_required",
                details={"reasons": []},
            )
        snapshot = self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.ROLLED_BACK,
            transition_id=transition_id,
            actor="learning-rollout-controller",
            reason_code="automatic_rollback_triggered",
            notes=";".join(evaluation.reasons),
            metrics_snapshot=evaluation.metrics,
            rollout_percent=0,
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric=(evaluation.reasons[0] if evaluation.reasons else "rollback_triggered"),
                contributing_run_ids=[
                    str(item)
                    for item in metrics_window.get("contributing_run_ids", [])
                    if str(item).strip()
                ]
                or [artifact.source_run_id],
                extra={
                    "comparison_window": metrics_window.get("comparison_window", {}),
                    "slice": metrics_window.get("slice", {}),
                },
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=snapshot.state.value,
            reason_code="automatic_rollback_triggered",
            details={"reasons": evaluation.reasons, "metrics": evaluation.metrics},
        )

    def retire(self, *, artifact: LearningArtifact, transition_id: str, reason_code: str = "artifact_retired") -> PromotionResult:
        """Retire artifact after rollback or expiry."""
        blocked = self._phase9_learning_apply_kill_switch(artifact=artifact)
        if blocked is not None:
            return blocked

        snapshot = self._registry.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.RETIRED,
            transition_id=transition_id,
            actor="learning-promotion",
            reason_code=reason_code,
            attribution=self._base_attribution(
                artifact=artifact,
                trigger_metric=reason_code,
                contributing_run_ids=[artifact.source_run_id],
            ),
        )
        return PromotionResult(
            ok=True,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=snapshot.state.value,
            reason_code=reason_code,
            details={},
        )

    def validate_sandbox_runtime(self) -> GovernanceDecision:
        """R1 mitigation: verify sandbox profile/runtime prerequisites."""

        if not self._cfg.require_sandbox_runtime_validation:
            return GovernanceDecision(
                allowed=True,
                reason_code="sandbox_runtime_validation_disabled",
                message="Sandbox runtime validation disabled by config.",
                details={},
            )
        probe = run_sandbox_enforcement_probe()
        if not probe.passed:
            return GovernanceDecision(
                allowed=False,
                reason_code=probe.reason_code,
                message="Sandbox enforcement probe failed.",
                details=probe.details,
            )
        sandbox_cfg = get_settings().tooling_execution.sandbox
        if not sandbox_cfg.enabled:
            return GovernanceDecision(
                allowed=False,
                reason_code="sandbox_disabled",
                message="Sandbox must be enabled before learning canary/promotion.",
                details={"sandbox_enabled": False},
            )
        missing: list[str] = []
        for profile_name in self._cfg.sandbox_profiles_required:
            if profile_name.lower() == "seccomp":
                if not str(sandbox_cfg.seccomp_profile or "").strip():
                    missing.append("seccomp_profile")
            if profile_name.lower() == "apparmor":
                if not str(sandbox_cfg.apparmor_profile or "").strip():
                    missing.append("apparmor_profile")
        if missing:
            return GovernanceDecision(
                allowed=False,
                reason_code="sandbox_profile_missing",
                message="Required sandbox profile configuration is missing.",
                details={"missing": missing},
            )
        # Invoke evaluator once for deterministic fail-closed behavior validation.
        _ = get_sandbox_enforcer().evaluate(
            capability="web.extract",
            parameters={"url": "https://linkedin.com/jobs"},
            metadata={"workspace_root": str(Path.cwd())},
        )
        return GovernanceDecision(
            allowed=True,
            reason_code="sandbox_runtime_validated",
            message="Sandbox runtime prerequisites satisfied.",
            details={},
        )

    def validate_remote_runner_security(self, *, runner_identity: str, receipt_signature: str) -> GovernanceDecision:
        """R2 mitigation: enforce remote runner identity + mTLS-style config checks."""

        env_name = str(get_settings().env or "").strip().lower()
        runtime_cfg = get_settings().tooling_execution.remote_runner
        rr_cfg = self._cfg.remote_runner_security
        if not runtime_cfg.enabled:
            return GovernanceDecision(
                allowed=True,
                reason_code="remote_runner_disabled",
                message="Remote runner is disabled; security gate bypassed.",
                details={},
            )
        if rr_cfg.require_mtls:
            cert_path = os.getenv("ARIA_REMOTE_RUNNER_CLIENT_CERT", "").strip()
            key_path = os.getenv("ARIA_REMOTE_RUNNER_CLIENT_KEY", "").strip()
            ca_path = os.getenv("ARIA_REMOTE_RUNNER_CA_CERT", "").strip()
            if not cert_path or not key_path or not ca_path:
                return GovernanceDecision(
                    allowed=False,
                    reason_code="remote_runner_mtls_required",
                    message="Remote runner requires mTLS certificate paths.",
                    details={},
                )
        allowed = {item.strip() for item in rr_cfg.allowed_runner_identities if item.strip()}
        if env_name in {"production", "prod"} and not allowed:
            return GovernanceDecision(
                allowed=False,
                reason_code="remote_runner_allowlist_required_in_production",
                message="Remote runner identities allowlist is required in production.",
                details={"env": env_name},
            )
        if rr_cfg.require_identity_attestation and allowed and runner_identity not in allowed:
            return GovernanceDecision(
                allowed=False,
                reason_code="remote_runner_identity_not_allowed",
                message="Runner identity is not allowlisted.",
                details={"runner_identity": runner_identity},
            )
        if rr_cfg.require_identity_attestation and not str(receipt_signature or "").strip():
            return GovernanceDecision(
                allowed=False,
                reason_code="remote_runner_receipt_unsigned",
                message="Runner evidence receipt must be signed.",
                details={"runner_identity": runner_identity},
            )
        return GovernanceDecision(
            allowed=True,
            reason_code="remote_runner_security_validated",
            message="Remote runner identity controls satisfied.",
            details={"runner_identity": runner_identity},
        )

    def load_retention_policy(self) -> dict[str, Any]:
        """R3 mitigation: load and validate retention policy contract."""

        policy_path = Path(self._cfg.retention.policy_path).resolve()
        if not policy_path.exists():
            msg = f"Retention policy file not found: {policy_path}"
            raise FileNotFoundError(msg)
        payload = yaml.safe_load(policy_path.read_text(encoding="utf-8")) or {}
        for tier in ("hot", "warm", "archive"):
            if tier not in payload:
                msg = f"Retention policy missing tier: {tier}"
                raise ValueError(msg)
        return payload

    def _verify_or_sign_artifact(self, *, artifact: LearningArtifact, allow_new: bool = True) -> GovernanceDecision:
        """Sign and verify artifact before canary/promotion."""

        enabled, key_ref, secret = resolve_signing_context()
        signing_cfg = self._cfg.signing
        env_name = str(get_settings().env or "").strip().lower()
        key_uri = os.getenv(signing_cfg.signing_key_uri_env, "").strip()
        if key_uri:
            prefixes = tuple(signing_cfg.accepted_key_uri_prefixes or [])
            if not key_uri.startswith(prefixes):
                return GovernanceDecision(
                    allowed=False,
                    reason_code="learning_signing_key_uri_invalid_prefix",
                    message="Signing key URI prefix is not allowed.",
                    details={"key_uri": key_uri, "accepted_prefixes": list(prefixes)},
                )
        if not enabled:
            if env_name == "production" and signing_cfg.required_in_production:
                return GovernanceDecision(
                    allowed=False,
                    reason_code="learning_signing_disabled_in_production",
                    message="Artifact signing must be enabled in production.",
                    details={},
                )
            return GovernanceDecision(
                allowed=True,
                reason_code="learning_signing_disabled_non_production",
                message="Signing disabled in non-production mode.",
                details={},
            )

        if not key_ref:
            break_glass = evaluate_break_glass()
            if break_glass.active:
                return GovernanceDecision(
                    allowed=True,
                    reason_code="learning_signing_break_glass_active",
                    message="Signing key reference missing but break-glass is active.",
                    details=break_glass.details,
                )
            return GovernanceDecision(
                allowed=False,
                reason_code="learning_signing_key_ref_missing",
                message=f"Signing key reference env is missing: {signing_cfg.signing_key_ref_env}",
                details=break_glass.details,
            )
        if not secret:
            break_glass = evaluate_break_glass()
            if break_glass.active:
                return GovernanceDecision(
                    allowed=True,
                    reason_code="learning_signing_break_glass_active",
                    message="Signing secret missing but break-glass is active.",
                    details=break_glass.details,
                )
            return GovernanceDecision(
                allowed=False,
                reason_code="learning_signing_secret_missing",
                message=f"Signing secret env is missing: {signing_cfg.signing_secret_env}",
                details=break_glass.details,
            )

        if signing_cfg.algorithm != ARTIFACT_SIGNATURE_ALGORITHM:
            return GovernanceDecision(
                allowed=False,
                reason_code="learning_signing_algorithm_unsupported",
                message="Unsupported signing algorithm.",
                details={},
            )
        artifact_path = self._registry.artifact_path(
            artifact_type=artifact.artifact_type,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
        )
        sig_path = artifact_path.with_suffix(".sig.json")
        rejection = GovernanceDecision(
            allowed=False,
            reason_code="learning_signature_verification_failed",
            message="Artifact or signature verification failed; explicit recovery is required.",
            details={},
        )
        try:
            registered_digest = self._registry.expected_artifact_digest(
                artifact_type=artifact.artifact_type,
                artifact_id=artifact.artifact_id,
                version=artifact.version,
            )
            if not ensure_persisted_artifact_signature(
                artifact_path,
                expected=artifact,
                registered_digest=registered_digest,
                key_ref=key_ref,
                secret=secret,
                allow_new=allow_new,
            ):
                return rejection
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            # No exception text or secret material escapes the guard.
            return rejection
        return GovernanceDecision(
            allowed=True,
            reason_code="learning_signature_verified",
            message="Persisted artifact signature verified successfully.",
            details={"artifact_path": str(artifact_path), "signature_path": str(sig_path)},
        )

    @staticmethod
    def _reject(*, artifact: LearningArtifact, reason: GovernanceDecision) -> PromotionResult:
        return PromotionResult(
            ok=False,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=PromotionState.PR_READY.value,
            reason_code=reason.reason_code,
            details={"message": reason.message, **reason.details},
        )

    @staticmethod
    def _phase9_learning_apply_kill_switch(*, artifact: LearningArtifact) -> PromotionResult | None:
        if not is_feature_enabled(
            "PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY",
            subject_id=str(artifact.source_run_id or ""),
        ):
            return None
        return PromotionResult(
            ok=False,
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            state=PromotionState.PROPOSED.value,
            reason_code="phase9_kill_switch_disable_learning_apply",
            details={"message": "Learning apply/promotion blocked by phase9 kill switch."},
        )

    @staticmethod
    def _base_attribution(
        *,
        artifact: LearningArtifact,
        trigger_metric: str,
        contributing_run_ids: list[str],
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = {
            "slice": {
                "tool": str(artifact.payload.get("tool") or "learning"),
                "domain": str(artifact.scope or "global"),
                "tenant": str(artifact.metadata.get("tenant_id") or "default"),
                "segment": str(artifact.metadata.get("segment") or "default"),
            },
            "trigger_metric": str(trigger_metric or "unspecified"),
            "comparison_window": {
                "label": "current",
                "start": "",
                "end": "",
            },
            "contributing_run_ids": [str(item) for item in contributing_run_ids if str(item).strip()],
        }
        if extra:
            payload.update(extra)
        return payload


def build_phase6_drill(
    *,
    service: LearningPromotionService,
    artifact: LearningArtifact,
    eval_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Simulate canary -> rollback drill for disaster readiness evidence."""

    canary = service.enter_canary(
        artifact=artifact,
        transition_id=f"drill_canary_{artifact.artifact_id}",
        eval_cases=eval_cases,
        canary_percent=10,
    )
    rollback = service.evaluate_and_maybe_rollback(
        artifact=artifact,
        transition_id=f"drill_rollback_{artifact.artifact_id}",
        metrics_window={
            "error_rate": 0.25,
            "regret_rate": 0.18,
            "safety_incident_rate": 0.09,
            "latency_increase_ratio": 0.40,
            "cost_increase_ratio": 0.35,
            "eval_regression_failures": 2,
        },
    )
    return {
        "canary": asdict(canary),
        "rollback": asdict(rollback),
        "drill_completed": True,
    }
