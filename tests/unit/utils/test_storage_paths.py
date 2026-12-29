from __future__ import annotations

import json
from pathlib import Path

import pytest

from aria.core.outcomes.reports import ReportGenerator
from aria.core.outcomes.tracker import OutcomeTracker
from aria.core.user_context.feedback_collector import FeedbackCollector
from aria.core.user_context.schema import InteractionRecord, UserIdentity
from aria.core.user_context.storage import ContextStorage
from aria.utils.storage_paths import bounded_storage_path, storage_component


@pytest.mark.parametrize("name", ["../outside", "/tmp/file", r"C:\private", r"..\secret", ".", "..", "NUL.json", "COM1", "x.", "x\x00y", "x:y"])
def test_storage_components_reject_untrusted_paths(name):
    with pytest.raises(ValueError):
        storage_component(name)


def test_scoped_path_rejects_directory_and_file_links(tmp_path):
    root, outside = tmp_path / "root", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    try:
        (root / "link").symlink_to(outside, target_is_directory=True)
        (outside / "record.json").write_text("outside")
        (root / "file.json").symlink_to(outside / "record.json")
    except OSError:
        pytest.skip("symlink creation unavailable")
    for parts in [("link", "record.json"), ("file.json",)]:
        with pytest.raises(ValueError):
            bounded_storage_path(root, *parts)
    assert bounded_storage_path(root, "alice@example.test.json").parent == root


def test_outcome_corrupt_index_cannot_read_or_delete_outside(tmp_path):
    root = tmp_path / "outcomes"
    tracker = OutcomeTracker(str(root))
    good = tracker.create("app-safe")
    sentinel = tmp_path / "outside.json"
    sentinel.write_text(good.model_dump_json())
    (root / "index.json").write_text(json.dumps({
        "outcomes": {good.outcome_id: "../outside.json"},
        "applications": {"app-safe": good.outcome_id},
    }))
    recovered = OutcomeTracker(str(root))
    assert recovered.get(good.outcome_id).application_id == "app-safe"
    for identifier in ("../outside", str(sentinel)[:-5], "index", r"..\outside"):
        assert recovered.get(identifier) is None
        assert recovered.delete(identifier) is False
    assert sentinel.read_text() == good.model_dump_json()


def test_outcome_linked_record_and_index_fail_closed(tmp_path):
    root = tmp_path / "outcomes"
    tracker = OutcomeTracker(str(root))
    record = tracker.create("app")
    target = tmp_path / "outside.json"
    target.write_text(record.model_dump_json())
    record_path = root / f"{record.outcome_id}.json"
    record_path.unlink()
    try:
        record_path.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation unavailable")
    assert tracker.get(record.outcome_id) is None
    assert tracker.delete(record.outcome_id) is False
    with pytest.raises(ValueError):
        tracker._save(record)
    assert target.read_text() == record.model_dump_json()
    index_path = root / "index.json"
    index_path.unlink()
    index_path.symlink_to(target)
    with pytest.raises(ValueError):
        OutcomeTracker(str(root))


def test_report_rejects_path_escape(tmp_path):
    generator = ReportGenerator.__new__(ReportGenerator)
    generator.output_path = tmp_path / "reports"
    generator.output_path.mkdir()
    external = tmp_path / "outside.txt"
    external.write_text("unchanged")
    with pytest.raises(ValueError):
        generator.save_report("changed", "../outside")
    with pytest.raises(ValueError):
        generator.save_report("changed", str(external)[:-4])
    assert external.read_text() == "unchanged"


@pytest.mark.asyncio
async def test_user_context_rejects_unsafe_ids_and_links(tmp_path):
    storage = ContextStorage(str(tmp_path / "context"))
    with pytest.raises(ValueError):
        await storage.save_identity(UserIdentity(user_id="../outside", name="Bad"))
    with pytest.raises(ValueError):
        await storage.load_identity("../outside")
    record = InteractionRecord(
        interaction_id="../outside", user_id="alice", session_id="s1",
        user_input="fixture", system_response="fixture", domain="test",
        task_type="test", success=True,
    )
    with pytest.raises(ValueError):
        await storage.save_interaction(record)
    with pytest.raises(ValueError):
        FeedbackCollector("../outside")
    sentinel = tmp_path / "outside.json"
    sentinel.write_text('{"user_id":"alice","name":"outside"}')
    try:
        (storage.identities_path / "alice.json").symlink_to(sentinel)
    except OSError:
        pytest.skip("symlink creation unavailable")
    with pytest.raises(ValueError):
        await storage.load_identity("alice")
    with pytest.raises(ValueError):
        await storage.save_identity(UserIdentity(user_id="alice", name="Changed"))
    assert sentinel.read_text() == '{"user_id":"alice","name":"outside"}'


@pytest.mark.asyncio
async def test_history_cleanup_and_feedback_fail_closed_on_existing_links(tmp_path, monkeypatch):
    storage = ContextStorage(str(tmp_path / "context"))
    monkeypatch.setattr("aria.core.user_context.storage._storage", storage)
    user_dir = storage.history_path / "alice"
    user_dir.mkdir()
    external = tmp_path / "outside.json"
    external.write_text("unchanged")
    link = user_dir / "20000101_old.json"
    feedback_dir = tmp_path / "external-feedback"
    feedback_dir.mkdir()
    try:
        link.symlink_to(external)
        (user_dir / "feedback").symlink_to(feedback_dir, target_is_directory=True)
    except OSError:
        pytest.skip("symlink creation unavailable")
    assert await storage.load_interactions("alice") == []
    assert await storage.cleanup_old_history("alice", retention_days=1) == 0
    assert link.is_symlink() and external.read_text() == "unchanged"
    collector = FeedbackCollector("alice")
    with pytest.raises(ValueError):
        await collector.collect(rating=5)
    with pytest.raises(ValueError):
        await collector.get_recent_feedback()
    assert list(feedback_dir.iterdir()) == []
