from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "ci" / "check_no_raw_pii_secrets.py"
SPEC = importlib.util.spec_from_file_location("check_no_raw_pii_secrets", SCRIPT_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_structured_scan_skips_uuid_like_safe_identifiers() -> None:
    findings = MODULE._scan_structured(  # type: ignore[attr-defined]
        {
            "run_id": "7d37291e-1193-4401-8379-7cac9a66af69",
            "trace_id": "trace-1",
        },
    )
    assert findings == []


def test_structured_scan_still_flags_real_phone_values() -> None:
    findings = MODULE._scan_structured(  # type: ignore[attr-defined]
        {
            "payload": {
                "phone": "+1 555 123 4567",
            },
        },
    )
    assert findings
    assert any(item["type"] == "phone" for item in findings)


def test_raw_secret_findings_do_not_echo_sensitive_values() -> None:
    synthetic = "token=synthetic-secret-credential"
    plain = MODULE._scan_text(synthetic)  # type: ignore[attr-defined]
    structured = MODULE._scan_structured({"message": synthetic})  # type: ignore[attr-defined]
    assert plain and structured
    assert all(item["snippet"] == "[REDACTED]" for item in plain + structured)
    assert all("synthetic-secret-credential" not in str(item) for item in plain + structured)
