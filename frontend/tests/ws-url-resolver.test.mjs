import test from "node:test";
import assert from "node:assert/strict";

import {
  DEFAULT_WS_BASE_URL,
  buildSessionWebSocketUrl,
  resolveWebSocketBaseUrl,
} from "../src/lib/websocket/url-resolver.js";

test("resolveWebSocketBaseUrl prefers NEXT_PUBLIC_WS_URL", () => {
  const resolved = resolveWebSocketBaseUrl({
    env: {
      NEXT_PUBLIC_WS_URL: "wss://api.example.com/ws",
      NEXT_PUBLIC_API_URL: "http://localhost:8000",
    },
  });
  assert.equal(resolved, "wss://api.example.com/ws");
});

test("resolveWebSocketBaseUrl derives ws from api base url", () => {
  const resolved = resolveWebSocketBaseUrl({
    env: {
      NEXT_PUBLIC_API_URL: "http://localhost:8000",
    },
    location: {
      protocol: "http:",
      hostname: "localhost",
      host: "localhost:3000",
    },
  });
  assert.equal(resolved, "ws://localhost:8000/ws");
});

test("resolveWebSocketBaseUrl falls back to backend port in local dev", () => {
  const resolved = resolveWebSocketBaseUrl({
    env: {},
    location: {
      protocol: "http:",
      hostname: "127.0.0.1",
      host: "127.0.0.1:3000",
    },
  });
  assert.equal(resolved, "ws://127.0.0.1:8000/ws");
});

test("resolveWebSocketBaseUrl returns default when no hints exist", () => {
  const resolved = resolveWebSocketBaseUrl({ env: {} });
  assert.equal(resolved, DEFAULT_WS_BASE_URL);
});

test("buildSessionWebSocketUrl appends encoded session id", () => {
  const resolved = buildSessionWebSocketUrl({
    baseUrl: "ws://localhost:8000/ws",
    sessionId: "abc 123",
  });
  assert.equal(resolved, "ws://localhost:8000/ws/session/abc%20123");
});
