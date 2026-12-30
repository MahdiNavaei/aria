from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta


def test_hitl_routes_use_pending_index_and_owner_scope(
    owner_client, owner_state_store, api_principals
) -> None:
    now = datetime.now(UTC)

    async def seed():
        # Deliberately make lexical IDs different from chronological order.
        rows = [
            (
                "z-old",
                "integration-user",
                "pending",
                now - timedelta(seconds=20),
                now + timedelta(minutes=2),
            ),
            ("a-new", "integration-user", "pending", now, now + timedelta(minutes=1)),
            (
                "foreign",
                "integration-other",
                "pending",
                now + timedelta(seconds=1),
                now + timedelta(minutes=3),
            ),
            ("expired", "integration-user", "pending", now, now - timedelta(seconds=1)),
            ("closed", "integration-user", "responded", now, now + timedelta(minutes=1)),
        ]
        for session_id, owner, status, created, expiry in rows:
            await owner_state_store.set_session_state(session_id, {"owner_id": owner})
            await owner_state_store.set_session_state(
                f"hitl:{session_id}",
                {
                    "status": status,
                    "created_at": created.isoformat(),
                    "expires_at": expiry.timestamp(),
                    "request": {"request_id": f"req-{session_id}", "reason": "manual_review"},
                },
            )
            await owner_state_store.hitl_pending_add(session_id, expiry.timestamp())

    asyncio.run(seed())
    count_response = owner_client.get("/api/hitl/pending_count")
    latest_response = owner_client.get("/api/hitl/latest_pending")
    assert count_response.status_code == 200
    assert count_response.json()["count"] == 2
    assert latest_response.status_code == 200
    payload = latest_response.json()["pending"]
    assert payload["request_id"] == "req-a-new"
    assert payload["task_id"] == "a-new"
    other = {"x-api-key": api_principals["integration-other"]}
    assert owner_client.get("/api/hitl/pending_count", headers=other).json()["count"] == 1
    assert (
        owner_client.get("/api/hitl/latest_pending", headers=other).json()["pending"]["task_id"]
        == "foreign"
    )
