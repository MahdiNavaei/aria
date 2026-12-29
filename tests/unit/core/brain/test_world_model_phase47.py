from __future__ import annotations

from aria.core.brain.predictive_planner import (
    generate_candidate_action_sequences,
    score_predicted_outcomes,
    simulate_in_world_model,
)
from aria.core.brain.world_memory import append_transition, query_similar_histories
from aria.core.brain.world_model import WorldModelLearner


def _snap(domain: str, sig: str, *, affordance: str = "a") -> dict:
    return {
        "domain": domain,
        "state_fingerprint": sig,
        "primary_signature": sig,
        "affordance_signature": affordance,
        "visible_content_hash": sig,
    }


def _diff(domain: str, diff_type: str, *, effect: bool = True, drift: float = 0.0) -> dict:
    return {
        "domain_hint": domain,
        "diff_type": diff_type,
        "effect_occurred": effect,
        "significance_score": 0.5 if effect else 0.0,
        "diff_fingerprint": f"{domain}:{diff_type}:{int(effect)}",
    }, {
        "drift_kind": "none" if drift <= 0 else "changed",
        "significance_score": drift,
    }


def test_world_model_predictive_accuracy_matches_seen_transition_signature() -> None:
    store: dict | None = None
    diff, drift = _diff("web", "web", effect=True, drift=0.1)
    for _ in range(3):
        store = append_transition(
            store,
            state=_snap("web", "s0"),
            action={"capability": "web.click", "parameters": {"text": "Continue"}},
            next_state=_snap("web", "s1"),
            diff_report=diff,
            drift_report=drift,
            semantic_success=True,
            unified_failure_type="none",
            structured_domain_hints=["offers"],
        )
    learner = WorldModelLearner()
    summary = learner.update_model(store)
    pred = learner.predict_next_state(_snap("web", "s0"), {"capability": "web.click", "parameters": {"text": "Continue"}})

    assert summary.transition_count == 3
    assert summary.mean_prediction_similarity >= 0.6
    assert pred["predicted_state_signature"] == "s1"
    assert pred["semantic_success_likelihood"] == 1.0
    assert pred["failure_risk"] == 0.0


def test_predictive_planner_scores_learned_path_above_unseen_path() -> None:
    store: dict | None = None
    good_diff, good_drift = _diff("web", "web", effect=True, drift=0.05)
    bad_diff, bad_drift = _diff("web", "web", effect=False, drift=0.7)
    for _ in range(4):
        store = append_transition(
            store,
            state=_snap("web", "sA"),
            action={"capability": "web.extract", "parameters": {"kind": "offers"}},
            next_state=_snap("web", "sB"),
            diff_report=good_diff,
            drift_report=good_drift,
            semantic_success=True,
            unified_failure_type="none",
        )
    for _ in range(2):
        store = append_transition(
            store,
            state=_snap("web", "sA"),
            action={"capability": "web.wait", "parameters": {"seconds": 1}},
            next_state=_snap("web", "sA"),
            diff_report=bad_diff,
            drift_report=bad_drift,
            semantic_success=False,
            unified_failure_type="semantic_empty_success",
        )

    learner = WorldModelLearner()
    learner.update_model(store)
    seqs = [
        [{"capability": "web.extract", "parameters": {"kind": "offers"}, "kind": "capability"}],
        [{"capability": "web.wait", "parameters": {"seconds": 1}, "kind": "capability"}],
    ]
    preds = simulate_in_world_model(_snap("web", "sA"), seqs, world_model=learner)
    scores = score_predicted_outcomes(preds, None, sequences=seqs)

    assert len(scores) == 2
    assert scores[0].action_sequence[0]["capability"] == "web.extract"
    assert scores[0].score > scores[1].score
    assert scores[0].semantic_success_likelihood >= scores[1].semantic_success_likelihood


def test_world_memory_query_similar_histories_aligns_by_domain_action_and_state() -> None:
    store: dict | None = None
    web_diff, _ = _diff("web", "web")
    cli_diff, _ = _diff("cli", "cli")
    store = append_transition(
        store,
        state=_snap("web", "web0"),
        action={"capability": "web.navigate", "parameters": {"url": "https://a.com"}},
        next_state=_snap("web", "web1"),
        diff_report=web_diff,
        semantic_success=True,
        unified_failure_type="none",
    )
    store = append_transition(
        store,
        state=_snap("cli", "cli0"),
        action={"capability": "cli.run", "parameters": {"command": "echo ok"}},
        next_state=_snap("cli", "cli1"),
        diff_report=cli_diff,
        semantic_success=True,
        unified_failure_type="none",
    )

    rows = query_similar_histories(
        store,
        {
            **_snap("web", "web0"),
            "action": {"capability": "web.navigate", "kind": "capability"},
        },
        max_items=3,
    )

    assert rows
    assert rows[0]["domain"] == "web"
    assert rows[0]["action"]["capability"] == "web.navigate"


def test_world_model_and_predictive_planner_outputs_are_deterministic() -> None:
    store: dict | None = None
    diff, drift = _diff("document", "document", effect=True, drift=0.2)
    store = append_transition(
        store,
        state=_snap("document", "d0", affordance="edit"),
        action={"capability": "brain.write_excel", "parameters": {"rows": 10}},
        next_state=_snap("document", "d1", affordance="save"),
        diff_report=diff,
        drift_report=drift,
        semantic_success=True,
        unified_failure_type="none",
    )

    learner_a = WorldModelLearner()
    learner_b = WorldModelLearner()
    summary_a = learner_a.update_model(store).model_dump(mode="json")
    summary_b = learner_b.update_model(store).model_dump(mode="json")
    seqs_a = generate_candidate_action_sequences(_snap("document", "d0"), 2, planned_steps=[])
    seqs_b = generate_candidate_action_sequences(_snap("document", "d0"), 2, planned_steps=[])
    scores_a = [x.model_dump(mode="json") for x in score_predicted_outcomes(simulate_in_world_model(_snap("document", "d0"), seqs_a, world_model=learner_a), None, sequences=seqs_a)]
    scores_b = [x.model_dump(mode="json") for x in score_predicted_outcomes(simulate_in_world_model(_snap("document", "d0"), seqs_b, world_model=learner_b), None, sequences=seqs_b)]

    assert summary_a == summary_b
    assert seqs_a == seqs_b
    assert scores_a == scores_b


def test_predictive_planner_heuristics_regression_prefers_low_failure_when_semantic_equal() -> None:
    learner = WorldModelLearner()
    # No training data => default predictions; scoring must remain deterministic and weight-sensitive.
    sequences = [
        [{"capability": "web.extract", "parameters": {}, "kind": "capability"}],
        [{"capability": "web.wait", "parameters": {}, "kind": "capability"}],
    ]
    preds = simulate_in_world_model(_snap("web", "w0"), sequences, world_model=learner)
    # Craft slight differences through manual trajectory mutation for regression scoring.
    preds[0].predicted_semantic_success_likelihood = 0.7
    preds[0].predicted_failure_risk = 0.3
    preds[1].predicted_semantic_success_likelihood = 0.7
    preds[1].predicted_failure_risk = 0.6
    scored = score_predicted_outcomes(preds, {"semantic_success": 1.0, "failure_risk": 1.2}, sequences=sequences)

    assert scored[0].unified_failure_risk <= scored[1].unified_failure_risk
    assert scored[0].score >= scored[1].score
