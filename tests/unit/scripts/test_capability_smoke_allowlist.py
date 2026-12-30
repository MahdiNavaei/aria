from scripts.capability_smoke_check import _check_entrypoint


def test_capability_smoke_does_not_import_unknown_module():
    ok, detail = _check_entrypoint("os:system")
    assert not ok
    assert "allowlist" in detail
