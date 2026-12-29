from __future__ import annotations

from aria.core.config.ab_testing import ABTestManager, Experiment, Variant


def test_ab_assignment_is_deterministic() -> None:
    manager = ABTestManager()
    manager.create_experiment(
        "matching_strategy",
        [Variant(name="control", weight=0.5), Variant(name="treatment", weight=0.5)],
    )

    first = manager.get_variant("matching_strategy", "user-1")
    second = manager.get_variant("matching_strategy", "user-1")
    assert first == second


def test_ab_records_and_results() -> None:
    manager = ABTestManager()
    manager.create_experiment(
        "matching_strategy",
        [Variant(name="control", weight=0.5), Variant(name="treatment", weight=0.5)],
    )

    for idx in range(50):
        manager.record_conversion(
            "matching_strategy",
            f"user-{idx}",
            converted=(idx % 3 == 0),
        )

    result = manager.results("matching_strategy")
    assert result.experiment == "matching_strategy"
    assert len(result.variants) == 2


def test_experiment_normalized_weights_handles_empty_variants() -> None:
    experiment = Experiment(name="empty", variants=[])
    assert experiment.normalized_weights() == []
