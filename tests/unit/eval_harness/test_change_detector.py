from __future__ import annotations

from aria.eval_harness.change_detector import detect_subset_for_changes


def test_phase7_change_detector_selects_adapter_subset() -> None:
    selection = detect_subset_for_changes(["src/aria/adapters/browser/adapter.py"])
    assert selection.subset == "adapter"


def test_phase7_change_detector_selects_policy_subset() -> None:
    selection = detect_subset_for_changes(["contracts/policy_wall/rules.yml"])
    assert selection.subset == "policy"


def test_phase7_change_detector_defaults_to_fast() -> None:
    selection = detect_subset_for_changes(["README.md"])
    assert selection.subset == "fast"
