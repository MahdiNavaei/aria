#!/usr/bin/env python3
"""Smoke test for respond-only flow via WebSocket. Captures SESSION_ENDED with last_response."""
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

GOAL = "سلام. فقط یک کلمه بگو: آماده"
TIMEOUT = 30


async def main() -> None:
    session_id = str(uuid.uuid4())[:8]
    url = f"ws://localhost:8000/ws/session/smoke-{session_id}"
    received = []

    async with websockets.connect(url) as ws:
        # Wait for ready
        try:
            msg = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(msg)
            received.append(data)
            if data.get("type") in ("ready", "subscribed"):
                pass
        except asyncio.TimeoutError:
            pass

        # Send start command
        payload = {
            "type": "command",
            "data": {"command": "start", "goal": GOAL, "domain": "auto"},
            "command": "start",
            "goal": GOAL,
            "domain": "auto",
        }
        await ws.send(json.dumps(payload))

        # Collect messages until status=completed or timeout
        start = time.monotonic()
        while (time.monotonic() - start) < TIMEOUT:
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=5)
            except asyncio.TimeoutError:
                continue
            data = json.loads(msg)
            received.append(data)
            if data.get("type") == "status":
                status = (data.get("data") or {}).get("status")
                if status == "completed":
                    last_response = (data.get("data") or {}).get("last_response")
                    print(json.dumps({
                        "status": "completed",
                        "last_response": last_response,
                        "run_id": (data.get("data") or {}).get("run_id"),
                        "full_message": data,
                    }, indent=2, ensure_ascii=False))
                    return
                if status == "failed":
                    print(json.dumps({"status": "failed", "data": data}, indent=2))
                    return

    print(json.dumps({"status": "timeout", "received_count": len(received)}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
