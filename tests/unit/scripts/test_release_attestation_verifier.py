from __future__ import annotations

from pathlib import Path
import subprocess

from scripts.ci.verify_release_attestation import build_verify_command, verify_release_attestation


def test_verify_command_uses_fixed_trust_policy(tmp_path: Path) -> None:
    artifact = tmp_path / "aria.whl"
    command = build_verify_command(
        artifact,
        source_sha="a" * 40,
        tag="v1.2.3",
        gh_path="/usr/bin/gh",
    )
    assert command[0:4] == ["/usr/bin/gh", "attestation", "verify", str(artifact)]
    pairs = dict(zip(command[4::2], command[5::2], strict=False))
    assert pairs["--repo"] == "MahdiNavaei/aria"
    assert pairs["--signer-workflow"] == "MahdiNavaei/aria/.github/workflows/release-attestation.yml"
    assert pairs["--source-ref"] == "refs/tags/v1.2.3"
    assert pairs["--source-digest"] == "a" * 40
    assert pairs["--predicate-type"] == "https://slsa.dev/provenance/v1"
    assert "--deny-self-hosted-runners" in command


def test_invalid_sha_or_tag_rejected() -> None:
    artifact = Path("artifact.whl")
    for kwargs in ({"source_sha": "abc", "tag": "v1"}, {"source_sha": "a" * 40, "tag": "../bad"}):
        try:
            build_verify_command(artifact, gh_path="gh", **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid release identity accepted")


def test_verifier_fails_closed_for_missing_artifact_and_missing_cli(monkeypatch, tmp_path: Path) -> None:
    artifact = tmp_path / "missing.whl"
    monkeypatch.setattr("scripts.ci.verify_release_attestation.shutil.which", lambda _: "/usr/bin/gh")
    assert verify_release_attestation(artifact, source_sha="a" * 40, tag="v1") is False
    artifact.write_bytes(b"fixture")
    monkeypatch.setattr("scripts.ci.verify_release_attestation.shutil.which", lambda _: None)
    assert verify_release_attestation(artifact, source_sha="a" * 40, tag="v1") is False


def test_verifier_uses_mocked_gh_exit_status(monkeypatch, tmp_path: Path) -> None:
    artifact = tmp_path / "release.whl"
    artifact.write_bytes(b"synthetic fixture")
    monkeypatch.setattr("scripts.ci.verify_release_attestation.shutil.which", lambda _: "/usr/bin/gh")
    seen: list[list[str]] = []

    def fake_run(command, **kwargs):
        seen.append(command)
        assert kwargs["check"] is False
        assert kwargs["capture_output"] is True
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr("scripts.ci.verify_release_attestation.subprocess.run", fake_run)
    assert verify_release_attestation(artifact, source_sha="a" * 40, tag="v1") is True
    assert seen and seen[0][0] == "/usr/bin/gh"


def test_verifier_rejects_timeout_and_nonzero(monkeypatch, tmp_path: Path) -> None:
    artifact = tmp_path / "release.whl"
    artifact.write_bytes(b"synthetic fixture")
    monkeypatch.setattr("scripts.ci.verify_release_attestation.shutil.which", lambda _: "/usr/bin/gh")
    monkeypatch.setattr(
        "scripts.ci.verify_release_attestation.subprocess.run",
        lambda *args, **kwargs: (_ for _ in ()).throw(subprocess.TimeoutExpired("gh", 30)),
    )
    assert verify_release_attestation(artifact, source_sha="a" * 40, tag="v1") is False


def test_verifier_rejects_nonzero_gh_result(monkeypatch, tmp_path: Path) -> None:
    artifact = tmp_path / "release.whl"
    artifact.write_bytes(b"synthetic fixture")
    monkeypatch.setattr("scripts.ci.verify_release_attestation.shutil.which", lambda _: "/usr/bin/gh")
    monkeypatch.setattr(
        "scripts.ci.verify_release_attestation.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 1),
    )
    assert verify_release_attestation(artifact, source_sha="a" * 40, tag="v1") is False


def test_tag_build_workflow_cannot_publish_or_use_registry_credentials() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    workflow = (repo_root / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")

    assert "pull_request:" in workflow
    assert '      - "v*"' in workflow
    assert "docker/login-action@" not in workflow
    assert "secrets.DOCKER_" not in workflow
    assert "push: true" not in workflow
    assert "push: false" in workflow
