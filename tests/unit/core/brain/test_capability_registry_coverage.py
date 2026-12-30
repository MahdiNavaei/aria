from __future__ import annotations

from aria.core.brain.capability_specs import SideEffectLevel, get_capability_spec_registry
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.hand.capability import Capability


def test_all_executable_capabilities_are_registered_in_spec_registry() -> None:
    registry = get_capability_spec_registry()
    executable_capabilities = {cap.value for cap in Capability}
    executable_capabilities.update(ExecutorNode._supported_capabilities())  # noqa: SLF001

    missing = [cap for cap in sorted(executable_capabilities) if not registry.has(cap)]
    assert missing == [], f"Missing capability specs: {missing}"


def test_high_risk_capabilities_have_side_effect_classification_and_output_contract() -> None:
    registry = get_capability_spec_registry()
    rows = registry.all_specs().values()
    high_risk = [
        spec
        for spec in rows
        if spec.side_effect_level in {SideEffectLevel.WRITE, SideEffectLevel.SUBMIT}
    ]
    assert high_risk, "Expected at least one high-risk capability"

    missing_contract = [
        spec.capability_id
        for spec in high_risk
        if not (spec.expected_output_keys or spec.output_model is not None)
    ]
    assert missing_contract == [], (
        f"High-risk capabilities without output contract: {missing_contract}"
    )


def test_registry_coverage_rows_are_complete() -> None:
    registry = get_capability_spec_registry()
    rows = registry.coverage_rows()
    assert rows, "Capability coverage rows should not be empty"

    required_fields = {
        "capability_id",
        "params_model_present",
        "output_contract_present",
        "side_effect_level",
        "default_requires_human",
        "runtime_domain_affecting",
    }
    for row in rows:
        assert required_fields.issubset(row.keys())
        assert row["params_model_present"] is True


def test_embedding_workspace_contracts_have_explicit_protected_confirmation():
    registry = get_capability_spec_registry()
    protected = (
        "repo.modify_dependency_manifest",
        "repo.modify_protected_config",
        "repo.rename_protected_file",
        "git.create_local_branch",
        "git.local_commit",
    )
    for capability in protected:
        spec = registry.get(capability)
        assert spec is not None and spec.default_requires_human
        assert spec.default_execution_config.retry_count == 0
    assert registry.validate("repo.read_file", {"path": "fixture.py"}).ok
    assert not registry.validate("repo.write_file", {"path": "fixture.py"}).ok
    assert not registry.validate(
        "git.local_commit", {"message": "fixture", "command": ["arbitrary"]}
    ).ok
