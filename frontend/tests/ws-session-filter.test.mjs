import test from "node:test";
import assert from "node:assert/strict";

import {
  extractMessageSessionId,
  shouldProcessMessageForSession,
} from "../src/lib/websocket/session-filter.js";

test("extractMessageSessionId prioritizes top-level session_id", () => {
  const sessionId = extractMessageSessionId({
    session_id: "session-top",
    data: { session_id: "session-data", task_id: "task-data" },
  });
  assert.equal(sessionId, "session-top");
});

test("extractMessageSessionId falls back to data.task_id", () => {
  const sessionId = extractMessageSessionId({
    type: "event",
    data: { task_id: "task-42" },
  });
  assert.equal(sessionId, "task-42");
});

test("shouldProcessMessageForSession allows passthrough types", () => {
  const allowed = shouldProcessMessageForSession({
    currentSessionId: "session-a",
    msg: { type: "ack", session_id: "session-b" },
  });
  assert.equal(allowed, true);
});

test("shouldProcessMessageForSession blocks mismatched session status", () => {
  const allowed = shouldProcessMessageForSession({
    currentSessionId: "session-a",
    msg: { type: "status", session_id: "session-b", data: { status: "blocked" } },
  });
  assert.equal(allowed, false);
});

test("shouldProcessMessageForSession allows active task status", () => {
  const allowed = shouldProcessMessageForSession({
    currentSessionId: "session-a",
    activeTaskId: "task-42",
    msg: { type: "status", session_id: "task-42", data: { status: "running" } },
  });
  assert.equal(allowed, true);
});

test("shouldProcessMessageForSession allows routed connection status", () => {
  const allowed = shouldProcessMessageForSession({
    currentSessionId: "session-a",
    msg: {
      type: "status",
      session_id: "task-42",
      data: { status: "running", connection_session_id: "session-a" },
    },
  });
  assert.equal(allowed, true);
});

test("shouldProcessMessageForSession allows same-session status", () => {
  const allowed = shouldProcessMessageForSession({
    currentSessionId: "session-a",
    msg: { type: "status", session_id: "session-a", data: { status: "running" } },
  });
  assert.equal(allowed, true);
});
