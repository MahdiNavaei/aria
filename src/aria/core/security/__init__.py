"""Security hardening primitives for ARIA runtime."""

from aria.core.security.audit import SecurityAuditEntry, SecurityAuditLog, get_security_audit_log
from aria.core.security.auth import AuthClaims, JWTAuthService, get_jwt_auth_service
from aria.core.security.encryption import EncryptionService, get_encryption_service
from aria.core.security.injection import InjectionVerdict, PromptInjectionDetector
from aria.core.security.oauth2 import OAuth2Provider, OAuth2Registry, get_oauth2_registry
from aria.core.security.permissions import (
    ActionPreview,
    FileSystemScope,
    PermissionProfile,
    PermissionRegistry,
    PermissionTier,
    PermissionPreflightChecker,
    PreflightDecision,
    RollbackManager,
    RollbackToken,
    ToolScope,
    WebScope,
    AppScope,
    get_permission_preflight_checker,
    get_permission_registry,
    get_rollback_manager,
    profile_from_metadata,
)
from aria.core.security.redaction import RedactionFailure, RedactionResult, SharedRedactor, get_shared_redactor
from aria.core.security.secrets import (
    EnvironmentSecretProvider,
    SecretManagerProvider,
    SecretProvider,
    SecretRecord,
    SecretState,
    SecretsManager,
    get_secret_provider,
    get_secrets_manager,
)
from aria.core.security.secrets_rotation import SecretRotationScheduler, get_secret_rotation_scheduler

__all__ = [
    "AuthClaims",
    "EncryptionService",
    "InjectionVerdict",
    "JWTAuthService",
    "OAuth2Provider",
    "OAuth2Registry",
    "ActionPreview",
    "AppScope",
    "FileSystemScope",
    "PermissionProfile",
    "PermissionPreflightChecker",
    "PermissionRegistry",
    "PermissionTier",
    "PromptInjectionDetector",
    "PreflightDecision",
    "RedactionFailure",
    "RedactionResult",
    "SharedRedactor",
    "RollbackManager",
    "RollbackToken",
    "EnvironmentSecretProvider",
    "SecretRecord",
    "SecretManagerProvider",
    "SecretProvider",
    "SecretRotationScheduler",
    "SecretState",
    "SecretsManager",
    "SecurityAuditEntry",
    "SecurityAuditLog",
    "ToolScope",
    "WebScope",
    "get_encryption_service",
    "get_jwt_auth_service",
    "get_oauth2_registry",
    "get_permission_preflight_checker",
    "get_permission_registry",
    "get_secret_provider",
    "get_shared_redactor",
    "get_rollback_manager",
    "get_secret_rotation_scheduler",
    "get_secrets_manager",
    "get_security_audit_log",
    "profile_from_metadata",
]
