from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

import aria.core.learning_artifacts.break_glass as break_glass_module


def _settings(tmp_path) -> SimpleNamespace:
    cfg = SimpleNamespace(
        enabled_flag_env="ARIA_LEARNING_BREAK_GLASS",
        expires_at_env="ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT",
        reason_env="ARIA_LEARNING_BREAK_GLASS_REASON",
        operator_env="ARIA_LEARNING_BREAK_GLASS_OPERATOR",
        ci_drill_flag_env="ARIA_LEARNING_BREAK_GLASS_DRILL",
        max_ttl_minutes=60,
        audit_log_path=str(tmp_path / "phase6_1_break_glass_audit.jsonl"),
        evidence_manifest_path=str(tmp_path / "phase6_1_break_glass_manifest.json"),
    )
    return SimpleNamespace(learning_artifacts=SimpleNamespace(break_glass=cfg))


def test_phase6_1_break_glass_requires_reason_and_expiry(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(break_glass_module, "get_settings", lambda: _settings(tmp_path))
    monkeypatch.setenv("CI", "0")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")
    monkeypatch.delenv("ARIA_LEARNING_BREAK_GLASS_REASON", raising=False)
    monkeypatch.delenv("ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT", raising=False)

    decision = break_glass_module.evaluate_break_glass()
    assert decision.active is False
    assert decision.reason_code == "break_glass_reason_missing"

    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_REASON", "synthetic-incident")
    decision = break_glass_module.evaluate_break_glass()
    assert decision.active is False
    assert decision.reason_code == "break_glass_expiry_missing"


def test_phase6_1_break_glass_ci_blocks_without_drill(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(break_glass_module, "get_settings", lambda: _settings(tmp_path))
    monkeypatch.setenv("CI", "true")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")
    monkeypatch.delenv("ARIA_LEARNING_BREAK_GLASS_DRILL", raising=False)
    decision = break_glass_module.evaluate_break_glass()
    assert decision.active is False
    assert decision.reason_code == "break_glass_blocked_in_ci_without_drill_flag"
    assert not (tmp_path / "phase6_1_break_glass_audit.jsonl").exists()


def test_phase6_1_break_glass_writes_audit_and_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    now = datetime(2026, 2, 21, 10, 0, tzinfo=UTC)
    expires = (now + timedelta(minutes=15)).isoformat()
    monkeypatch.setattr(break_glass_module, "get_settings", lambda: _settings(tmp_path))
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_REASON", "incident-123")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT", expires)
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_OPERATOR", "oncall@example.com")
    monkeypatch.setenv("CI", "0")

    decision = break_glass_module.evaluate_break_glass(now=now)
    assert decision.active is True
    assert decision.reason_code == "break_glass_active"

    audit_path = tmp_path / "phase6_1_break_glass_audit.jsonl"
    manifest_path = tmp_path / "phase6_1_break_glass_manifest.json"
    assert audit_path.exists()
    assert manifest_path.exists()

    line = audit_path.read_text(encoding="utf-8").strip().splitlines()[-1]
    payload = json.loads(line)
    assert payload["event_type"] == "learning_signing_break_glass_activated"
    assert payload["reason"] == "incident-123"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["break_glass_active"] is True


def test_break_glass_rejects_missing_operator(monkeypatch, tmp_path):
    now = datetime(2026, 2, 21, 10, 0, tzinfo=UTC)
    monkeypatch.setattr(break_glass_module, "get_settings", lambda: _settings(tmp_path))
    monkeypatch.setenv("CI", "0")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_REASON", "fixture-incident")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT", (now + timedelta(minutes=5)).isoformat())
    monkeypatch.delenv("ARIA_LEARNING_BREAK_GLASS_OPERATOR", raising=False)
    decision = break_glass_module.evaluate_break_glass(now=now)
    assert not decision.active
    assert decision.reason_code == "break_glass_operator_missing"
    assert not (tmp_path / "phase6_1_break_glass_audit.jsonl").exists()
