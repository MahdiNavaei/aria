"""Signing and verification helpers for learning artifacts."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from aria.config import get_settings
from aria.config.learning_artifacts import LearningSigningConfig
from aria.core.learning_artifacts.models import ArtifactSignature, LearningArtifact

ARTIFACT_SIGNATURE_FORMAT = "aria.learning-artifact.hmac.v1"
ARTIFACT_SIGNATURE_ALGORITHM = "hmac-sha256"


def canonical_digest(payload: str) -> str:
    """Return deterministic SHA-256 hex digest for canonical payload."""

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sign_text(*, payload: str, secret: str) -> str:
    """Sign canonical text payload with HMAC-SHA256."""

    mac = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), digestmod=hashlib.sha256)
    return mac.hexdigest()


def verify_text(*, payload: str, secret: str, signature: str) -> bool:
    """Verify payload signature using constant-time comparison."""

    expected = sign_text(payload=payload, secret=secret)
    return hmac.compare_digest(expected, str(signature or "").strip())


def resolve_signing_context() -> tuple[bool, str, str]:
    """Resolve (enabled,key_ref,secret) from runtime config/environment."""

    cfg = get_settings().learning_artifacts.signing
    enabled = bool(cfg.enabled)
    key_ref = os.getenv(cfg.signing_key_ref_env, "").strip()
    secret = os.getenv(cfg.signing_secret_env, "").strip()
    return enabled, key_ref, secret


def signing_uri_denial(config: LearningSigningConfig, key_uri: str) -> str | None:
    """Accept only the implemented env HMAC source; never echo a configured URI."""
    if not key_uri:
        return None  # The existing default is the configured signing secret environment.
    if not key_uri.startswith(tuple(config.accepted_key_uri_prefixes or [])):
        return "learning_signing_key_uri_invalid_prefix"
    if key_uri != f"env://{config.signing_secret_env}":
        return "learning_signing_key_uri_unsupported_or_mismatched"
    return None


def sign_file(path: Path, *, key_ref: str, secret: str) -> str:
    """Sign file content and return signature digest."""

    payload = path.read_text(encoding="utf-8")
    return sign_text(payload=payload, secret=secret)


def verify_file(path: Path, *, secret: str, signature: str) -> bool:
    """Verify signature for one artifact file."""

    payload = path.read_text(encoding="utf-8")
    return verify_text(payload=payload, secret=secret, signature=signature)


def artifact_payload_digest(artifact: LearningArtifact) -> str:
    """Use the same canonical payload digest as the registry."""
    return canonical_digest(
        json.dumps(artifact.payload, ensure_ascii=False, sort_keys=True, default=str)
    )


def canonical_artifact_envelope(artifact: LearningArtifact, *, key_ref: str) -> str:
    """Bind immutable artifact content, format, algorithm and key reference.

    Signature metadata is excluded because it contains the signature itself.
    """
    return json.dumps(
        {
            "format": ARTIFACT_SIGNATURE_FORMAT,
            "algorithm": ARTIFACT_SIGNATURE_ALGORITHM,
            "key_ref": key_ref,
            "artifact": artifact.model_dump(mode="json", exclude={"signature"}),
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def sign_artifact(artifact: LearningArtifact, *, key_ref: str, secret: str) -> str:
    """Sign a new artifact only if its registered payload digest is correct."""
    if (
        not key_ref
        or not secret
        or not hmac.compare_digest(
            artifact_payload_digest(artifact).encode(), artifact.digest.encode()
        )
    ):
        raise ValueError("Invalid signing context or artifact payload digest")
    return sign_text(payload=canonical_artifact_envelope(artifact, key_ref=key_ref), secret=secret)


def verify_artifact(
    artifact: LearningArtifact, *, key_ref: str, secret: str, signature: str
) -> bool:
    """Verify the complete immutable envelope, not the self-referential file bytes."""
    if (
        not key_ref
        or not secret
        or not hmac.compare_digest(
            artifact_payload_digest(artifact).encode(), artifact.digest.encode()
        )
    ):
        return False
    if (
        not isinstance(signature, str)
        or len(signature) != 64
        or any(c not in "0123456789abcdef" for c in signature)
    ):
        return False
    return verify_text(
        payload=canonical_artifact_envelope(artifact, key_ref=key_ref),
        secret=secret,
        signature=signature,
    )


def _load_immutable_record(raw: bytes) -> LearningArtifact:
    source = json.loads(raw)
    if not isinstance(source, dict):
        raise ValueError("Invalid artifact record")
    artifact = LearningArtifact.model_validate(source)
    # Refuse unknown/defaulted fields: authenticate the exact persisted immutable record,
    # not a silently normalized subset of a different document.
    immutable = {k: v for k, v in source.items() if k != "signature"}
    if immutable != artifact.model_dump(mode="json", exclude={"signature"}):
        raise ValueError("Artifact record does not match canonical schema")
    if source.get("signature") != (
        artifact.signature.model_dump(mode="json") if artifact.signature is not None else None
    ):
        raise ValueError("Signature metadata does not match canonical schema")
    return artifact


def _verify_persisted_artifact(
    path: Path,
    sig_path: Path,
    expected: LearningArtifact,
    key_ref: str,
    secret: str,
) -> bool:
    loaded = _load_immutable_record(path.read_bytes())
    signature = loaded.signature
    sidecar = json.loads(sig_path.read_bytes())
    if signature is None or not isinstance(sidecar, dict):
        return False
    sidecar_expected = {
        "format": ARTIFACT_SIGNATURE_FORMAT,
        "algorithm": ARTIFACT_SIGNATURE_ALGORITHM,
        "key_ref": key_ref,
        "signature": signature.signature,
        "signed_at": signature.signed_at.isoformat(),
    }
    if (
        sidecar != sidecar_expected
        or signature.algorithm != ARTIFACT_SIGNATURE_ALGORITHM
        or signature.key_ref != key_ref
        or signature.verification_details != {"format": ARTIFACT_SIGNATURE_FORMAT}
        or not signature.verified
    ):
        return False
    if canonical_artifact_envelope(loaded, key_ref=key_ref) != canonical_artifact_envelope(
        expected, key_ref=key_ref
    ):
        return False
    return verify_artifact(loaded, key_ref=key_ref, secret=secret, signature=signature.signature)


def _atomic_text(path: Path, data: str, *, exclusive: bool = False) -> None:
    """Publish a flushed same-directory temporary file, optionally without replacement."""
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if exclusive:
            os.link(tmp, path)
        else:
            tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def ensure_persisted_artifact_signature(
    path: Path,
    *,
    expected: LearningArtifact,
    registered_digest: str,
    key_ref: str,
    secret: str,
    allow_new: bool,
) -> bool:
    """Verify a persisted artifact or sign only a genuinely unsigned new version.

    An existing, partial, incompatible or tampered signature is never overwritten.
    An interruption between publishing the two files also fails closed; explicit
    operator-led recovery on a new artifact version is required.
    """
    raw = path.read_bytes()
    loaded = _load_immutable_record(raw)
    sig_path = path.with_suffix(".sig.json")
    if not hmac.compare_digest(
        registered_digest.encode(), artifact_payload_digest(loaded).encode()
    ):
        return False
    if not hmac.compare_digest(registered_digest.encode(), loaded.digest.encode()):
        return False
    if canonical_artifact_envelope(loaded, key_ref=key_ref) != canonical_artifact_envelope(
        expected, key_ref=key_ref
    ):
        return False
    if loaded.signature is not None or sig_path.exists():
        return _verify_persisted_artifact(path, sig_path, loaded, key_ref, secret)
    if not allow_new:
        return False
    signature = sign_artifact(loaded, key_ref=key_ref, secret=secret)
    signed_at = datetime.now(UTC)
    sig_payload = {
        "format": ARTIFACT_SIGNATURE_FORMAT,
        "algorithm": ARTIFACT_SIGNATURE_ALGORITHM,
        "key_ref": key_ref,
        "signature": signature,
        "signed_at": signed_at.isoformat(),
    }
    loaded.signature = ArtifactSignature(
        algorithm=ARTIFACT_SIGNATURE_ALGORITHM,
        key_ref=key_ref,
        signature=signature,
        signed_at=signed_at,
        verified=True,
        verification_details={"format": ARTIFACT_SIGNATURE_FORMAT},
    )
    # Publish the sidecar exclusively: an existing signer is never overwritten.
    if path.read_bytes() != raw or sig_path.exists():
        return False
    _atomic_text(sig_path, json.dumps(sig_payload, indent=2, sort_keys=True), exclusive=True)
    if path.read_bytes() != raw:
        return False
    _atomic_text(path, loaded.model_dump_json(indent=2))
    return _verify_persisted_artifact(path, sig_path, loaded, key_ref, secret)
