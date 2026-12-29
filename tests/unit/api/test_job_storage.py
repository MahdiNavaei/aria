from pathlib import Path

from aria.api.job_storage import principal_job_path, principal_jobs_dir


def test_job_storage_is_partitioned_by_principal(tmp_path: Path) -> None:
    alice_dir = principal_jobs_dir(tmp_path, "alice")
    bob_dir = principal_jobs_dir(tmp_path, "bob")
    assert alice_dir != bob_dir
    assert "alice" not in str(alice_dir)
    assert "bob" not in str(bob_dir)
    assert principal_job_path(tmp_path, "alice", "job-1") != principal_job_path(
        tmp_path,
        "bob",
        "job-1",
    )


def test_job_path_rejects_traversal_and_unsafe_ids(tmp_path: Path) -> None:
    assert principal_job_path(tmp_path, "alice", "../bob/private") is None
    assert principal_job_path(tmp_path, "alice", "job/../../private") is None
    assert principal_job_path(tmp_path, "alice", "") is None
