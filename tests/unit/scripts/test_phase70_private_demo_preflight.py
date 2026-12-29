from pathlib import Path


def test_phase70_preflight_targets_python_downloads_and_not_stale_demo_url() -> None:
    source = Path("scripts/demo/run_controlled_live_demo_preflight.ps1").read_text(encoding="utf-8")

    assert "https://www.python.org/downloads/" in source
    assert "example.com" not in source
    assert "checkpoint [69]" in source
    assert "Do not click anything" in source


def test_phase70_preflight_fails_closed_on_environment_guardrails() -> None:
    source = Path("scripts/demo/run_controlled_live_demo_preflight.ps1").read_text(encoding="utf-8")

    assert "$requiredPythonMajor = 3" in source
    assert "$requiredPythonMinor = 11" in source
    assert 'Check "Python version"' in source
    assert 'Check "PYTHONPATH"' in source
    assert 'Check "NODE_TLS_REJECT_UNAUTHORIZED"' in source
    assert 'Status "FAIL" -Check "NODE_TLS_REJECT_UNAUTHORIZED"' in source
