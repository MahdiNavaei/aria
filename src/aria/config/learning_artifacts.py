"""Runtime configuration for Phase 6 learning artifacts lifecycle."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LearningSigningConfig(BaseModel):
    """Signing/verification requirements for artifacts."""

    enabled: bool = True
    required_in_production: bool = True
    signing_key_ref_env: str = "ARIA_SIGNING_KEY_REF"
    signing_secret_env: str = "ARIA_LEARNING_SIGNING_SECRET"
    signing_key_uri_env: str = "ARIA_LEARNING_SIGNING_KEY_URI"
    algorithm: str = "hmac-sha256"
    accepted_key_uri_prefixes: list[str] = Field(
        default_factory=lambda: [
            "env://",
            "file://",
            "awskms://",
            "gcpkms://",
            "azurekms://",
            "hashivault://",
            "k8s://",
        ],
    )


class LearningBreakGlassConfig(BaseModel):
    """Emergency signing bypass controls with strict auditing."""

    enabled_flag_env: str = "ARIA_LEARNING_BREAK_GLASS"
    expires_at_env: str = "ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT"
    reason_env: str = "ARIA_LEARNING_BREAK_GLASS_REASON"
    operator_env: str = "ARIA_LEARNING_BREAK_GLASS_OPERATOR"
    ci_drill_flag_env: str = "ARIA_LEARNING_BREAK_GLASS_DRILL"
    max_ttl_minutes: int = 60
    audit_log_path: str = "outputs/master_pipeline_evidence/phase6_1_break_glass_audit.jsonl"
    evidence_manifest_path: str = "outputs/master_pipeline_evidence/phase6_1_break_glass_manifest.json"


class LearningSandboxProbeConfig(BaseModel):
    """Sandbox runtime probe requirements for staging/production."""

    enforce_in_envs: list[str] = Field(default_factory=lambda: ["staging", "production"])
    require_no_new_privileges: bool = True
    require_read_only_rootfs: bool = True
    require_seccomp: bool = True
    require_apparmor: bool = True
    deny_probe_url: str = "http://169.254.169.254/latest/meta-data"
    deny_probe_capability: str = "web.upload"


class LearningThresholdTuningConfig(BaseModel):
    """Controls for baseline-driven threshold proposal job."""

    enabled: bool = True
    lookback_days: int = 14
    min_sample_count: int = 10
    proposal_output_path: str = "outputs/master_pipeline_evidence/phase6_1_threshold_proposal.json"
    proposal_patch_path: str = "outputs/master_pipeline_evidence/phase6_1_threshold_patch.yaml"


class LearningRegistryConfig(BaseModel):
    """Registry backend selection and migration controls."""

    backend_mode: str = "filesystem"  # filesystem | memory_optimistic
    migration_plan_path: str = "Docs/learning-registry-migration.md"
    optimistic_lock_required: bool = True


class LearningRollbackThresholds(BaseModel):
    """Automatic rollback trigger thresholds."""

    error_rate: float = 0.12
    regret_rate: float = 0.10
    safety_incident_rate: float = 0.04
    latency_increase_ratio: float = 0.25
    cost_increase_ratio: float = 0.30
    eval_regression_failures: int = 1


class LearningRetentionTier(BaseModel):
    """Retention tier policy definition."""

    name: str
    ttl_days: int
    compress: bool = True
    keep_audit_metadata: bool = True


class LearningRetentionConfig(BaseModel):
    """Tiered retention policy for evidence/artifacts."""

    policy_path: str = "contracts/learning_artifacts/retention_policy.yml"
    hot: LearningRetentionTier = Field(
        default_factory=lambda: LearningRetentionTier(name="hot", ttl_days=7, compress=False, keep_audit_metadata=True),
    )
    warm: LearningRetentionTier = Field(
        default_factory=lambda: LearningRetentionTier(name="warm", ttl_days=30, compress=True, keep_audit_metadata=True),
    )
    archive: LearningRetentionTier = Field(
        default_factory=lambda: LearningRetentionTier(name="archive", ttl_days=365, compress=True, keep_audit_metadata=True),
    )


class LearningRemoteRunnerSecurityConfig(BaseModel):
    """Security constraints for remote runner rollout operations."""

    require_mtls: bool = True
    require_identity_attestation: bool = True
    allowed_runner_identities: list[str] = Field(default_factory=list)


class LearningArtifactsConfig(BaseModel):
    """Top-level Phase 6 controls for learning artifacts lifecycle."""

    enabled: bool = True
    auto_apply_in_production: bool = False
    default_apply_mode: str = "manual_pr"  # off | shadow | manual_pr | auto_flagged_rollout
    judge_score_threshold: int = 85
    high_risk_override_requires_two_step: bool = True
    max_policy_patches_per_run: int = 3
    max_policy_patches_per_day: int = 100
    two_rejections_quarantine: bool = True
    require_eval_green_before_canary: bool = True
    require_canary_before_promote: bool = True
    require_sandbox_runtime_validation: bool = True
    sandbox_profiles_required: list[str] = Field(default_factory=lambda: ["seccomp", "apparmor"])
    artifacts_root: str = "artifacts"
    signing: LearningSigningConfig = Field(default_factory=LearningSigningConfig)
    break_glass: LearningBreakGlassConfig = Field(default_factory=LearningBreakGlassConfig)
    sandbox_probe: LearningSandboxProbeConfig = Field(default_factory=LearningSandboxProbeConfig)
    threshold_tuning: LearningThresholdTuningConfig = Field(default_factory=LearningThresholdTuningConfig)
    registry: LearningRegistryConfig = Field(default_factory=LearningRegistryConfig)
    rollback_thresholds: LearningRollbackThresholds = Field(default_factory=LearningRollbackThresholds)
    retention: LearningRetentionConfig = Field(default_factory=LearningRetentionConfig)
    remote_runner_security: LearningRemoteRunnerSecurityConfig = Field(
        default_factory=LearningRemoteRunnerSecurityConfig,
    )
