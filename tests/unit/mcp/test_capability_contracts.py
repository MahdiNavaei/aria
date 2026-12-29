from __future__ import annotations

from aria.core.mcp.capability_contracts import (
    clear_mcp_capability_contracts_cache,
    resolve_capability_contract,
)


def test_capability_contract_resolves_cursor_edit_primary_and_fallback() -> None:
    clear_mcp_capability_contracts_cache()
    contract = resolve_capability_contract(capability="cursor.edit", domain="cursor")
    assert contract.required is True
    assert contract.primary and contract.primary[0] == "cursor"
    assert "filesystem" in contract.fallback


def test_capability_contract_uses_domain_default_when_no_direct_match() -> None:
    clear_mcp_capability_contracts_cache()
    contract = resolve_capability_contract(capability="desktop.click", domain="desktop")
    assert contract.required is True
    assert contract.primary == ("cursor",)


def test_capability_contract_resolves_web_extract_to_fetch() -> None:
    clear_mcp_capability_contracts_cache()
    contract = resolve_capability_contract(capability="web.extract", domain="job_apply")
    assert contract.required is False
    assert contract.primary and contract.primary[0] == "fetch"
