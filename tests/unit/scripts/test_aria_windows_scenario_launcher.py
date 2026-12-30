from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from scripts.e2e.run_aria_windows_scenarios import build_command, main


def test_aria_launcher_adds_brand_default(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    command = build_command([])
    assert command[-2:] == ["--output-dir", str(tmp_path / "Desktop" / "ARIAScenarioOutputs")]


def test_aria_launcher_preserves_both_explicit_output_forms() -> None:
    separate = ["--output-dir", "/tmp/custom"]
    equals = ["--output-dir=/tmp/equal"]
    assert build_command(separate)[-2:] == separate
    assert build_command(equals)[-1] == equals[0]


def test_aria_launcher_passes_help_without_default() -> None:
    command = build_command(["--help"])
    assert command[-1] == "--help"
    assert "--output-dir" not in command


def test_aria_launcher_returns_runner_exit_code(monkeypatch) -> None:
    captured: list[list[str]] = []

    def fake_run(command: list[str], *, check: bool) -> SimpleNamespace:
        captured.append(command)
        assert check is False
        return SimpleNamespace(returncode=7)

    monkeypatch.setattr("scripts.e2e.run_aria_windows_scenarios.subprocess.run", fake_run)
    args = ["--output-dir=/tmp/custom"]
    assert main(args) == 7
    assert captured[0][-1] == args[0]
