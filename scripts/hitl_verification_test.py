#!/usr/bin/env python3
"""HITL lifecycle verification: start Desktop task, capture HITL, approve, verify completion."""
from __future__ import annotations

import asyncio
import json
import sys
import time
import uuid

try:
    import websockets
except ImportError:
    print("pip install websockets", file=sys.stderr)
    sys.exit(1)

GOAL = 'Create a file on Desktop named hitl_test.txt with content "ok". If user approval is required, create HITL and wait.'
TIMEOUT = 120


async def main() -> None:
    session_id = f"hitl-verif-{str(uuid.uuid4())[:8]}"
    url = f"ws://localhost:8000/ws/session/{session_id}"
    received = []
    hitl_request = None
    final_status = None
    task_id = session_id

    async with websockets.connect(url) as ws:
        # Wait for ready/subscribed
        try:
            for _ in range(5):
                msg = await asyncio.wait_for(ws.recv(), timeout=5)
                data = json.loads(msg)
                received.append(data)
                if data.get("type") == "ping":
                    await ws.send(json.dumps({"type": "pong"}))
                if data.get("type") in ("ready", "subscribed"):
                    break
        except asyncio.TimeoutError:
            pass

        # Send start command: domain=desktop
        payload = {
            "type": "command",
            "data": {"command": "start", "goal": GOAL, "domain": "desktop"},
            "command": "start",
            "goal": GOAL,
            "domain": "desktop",
        }
        await ws.send(json.dumps(payload))

        start = time.monotonic()
        while (time.monotonic() - start) < TIMEOUT:
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=8)
            except asyncio.TimeoutError:
                # Send pong to keep connection alive
                await ws.send(json.dumps({"type": "pong"}))
                continue
            data = json.loads(msg)
            received.append(data)

            # Respond to ping
            if data.get("type") == "ping":
                await ws.send(json.dumps({"type": "pong"}))
                continue

            msg_type = data.get("type")
            msg_data = data.get("data") or {}

            if msg_type == "hitl_request" or (msg_type == "hitl.pending_created" and msg_data.get("request_id")):
                hitl_request = data
                request_id = msg_data.get("request_id") or msg_data.get("id") or "unknown"
                # Approve HITL
                approve_payload = {
                    "type": "hitl_response",
                    "data": {
                        "request_id": request_id,
                        "action": "done",
                        "reason": "approved",
                    },
                    "request_id": request_id,
                    "action": "done",
                    "reason": "approved",
                }
                await ws.send(json.dumps(approve_payload))
                continue

            if msg_type == "status":
                status = msg_data.get("status")
                if status == "completed":
                    final_status = "completed"
                    break
                if status == "failed":
                    final_status = "failed"
                    break

        result = {
            "hitl_visible": hitl_request is not None,
            "hitl_request": hitl_request,
            "final_status": final_status,
            "received_count": len(received),
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return result


if __name__ == "__main__":
    asyncio.run(main())
