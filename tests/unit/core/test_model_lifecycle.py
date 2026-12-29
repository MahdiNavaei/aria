from __future__ import annotations

from pathlib import Path

from aria.core.models.deployer import DeploymentStrategy, ModelDeployer
from aria.core.models.hot_swap import HotSwapManager, ModelSlot
from aria.core.models.learning_binding import (
    LearnedArtifact,
    LearningContext,
    SkillDegradationPolicy,
    compute_prompt_hash,
)
from aria.core.models.registry import ModelRegistry, ModelState


def test_model_registry_register_activate(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    record = registry.register("model-a", "1.0.0")
    assert record.model_id == "model-a"

    active = registry.activate("model-a")
    assert active.state == ModelState.ACTIVE


def test_hot_swap_manager_single_active_per_slot() -> None:
    manager = HotSwapManager()
    manager.load(ModelSlot.PLANNER, "model-a", vram_mb=1024)
    manager.load(ModelSlot.PLANNER, "model-b", vram_mb=512)

    manager.activate(ModelSlot.PLANNER, "model-a")
    manager.activate(ModelSlot.PLANNER, "model-b")

    assert manager.active_model(ModelSlot.PLANNER) == "model-b"
    usage = manager.memory_usage()
    assert usage["vram_mb"] >= 1536


def test_model_deployer_rolls_back_previous_model() -> None:
    deployer = ModelDeployer()
    deployer._registry.register("model-a", "1.0.0")
    deployer._registry.register("model-b", "2.0.0")

    deployer.deploy(ModelSlot.REASONING, "model-a", strategy=DeploymentStrategy.DIRECT)
    record = deployer.deploy(ModelSlot.REASONING, "model-b", strategy=DeploymentStrategy.BLUE_GREEN)
    rolled_back = deployer.rollback(record.deployment_id)

    assert rolled_back.rolled_back is True


def test_learning_binding_hash_and_degradation_policy() -> None:
    context = LearningContext(
        model_fingerprint="fp-a",
        model_id="model-a",
        model_variant="q4",
        context_window_size=8192,
        prompt_template_hash=compute_prompt_hash("template"),
    )
    artifact = LearnedArtifact(
        artifact_type="skill",
        learning_context=context,
        initial_confidence=0.9,
        current_confidence=0.9,
    )
    policy = SkillDegradationPolicy()
    confidence = policy.calculate_confidence(artifact, model_is_deprecated=True, recent_failures=2)
    assert confidence < artifact.initial_confidence
