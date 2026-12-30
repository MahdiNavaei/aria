"""Fail-closed verification of GitHub release artifact attestations."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

REPOSITORY = "MahdiNavaei/aria"
SIGNER_WORKFLOW = "MahdiNavaei/aria/.github/workflows/release-attestation.yml"
PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$")


def build_verify_command(
    artifact: Path,
    *,
    source_sha: str,
    tag: str,
    gh_path: str,
) -> list[str]:
    """Build fixed-policy gh command; callers cannot override trust roots."""
    if not _SHA_RE.fullmatch(source_sha):
        raise ValueError("source_sha must be a full lowercase Git commit SHA")
    if not _TAG_RE.fullmatch(tag) or ".." in tag or tag.startswith("/") or tag.endswith("/"):
        raise ValueError("tag is not a safe release tag")
    return [
        gh_path,
        "attestation",
        "verify",
        str(artifact),
        "--repo",
        REPOSITORY,
        "--signer-workflow",
        SIGNER_WORKFLOW,
        "--source-ref",
        f"refs/tags/{tag}",
        "--source-digest",
        source_sha,
        "--predicate-type",
        PREDICATE_TYPE,
        "--deny-self-hosted-runners",
    ]


def verify_release_attestation(artifact: Path, *, source_sha: str, tag: str, timeout: float = 30.0) -> bool:
    """Return true only when gh validates the exact trusted release provenance."""
    try:
        if not artifact.is_file() or artifact.is_symlink():
            return False
        gh_path = shutil.which("gh")
        if not gh_path:
            return False
        artifact = artifact.resolve(strict=True)
        command = build_verify_command(artifact, source_sha=source_sha, tag=tag, gh_path=gh_path)
        result = subprocess.run(command, capture_output=True, timeout=timeout, check=False)
        return result.returncode == 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False
