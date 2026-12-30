import test from "node:test";
import assert from "node:assert/strict";

import { buildWebSocketAuthProtocols } from "../src/lib/websocket/auth-protocol.js";

test("WebSocket auth protocol carries a validated key without URL parameters", () => {
  const token = "a".repeat(43);
  const protocols = buildWebSocketAuthProtocols(token);
  assert.deepEqual(protocols, ["aria-v1", `aria-auth.${token}`]);
  assert.equal(protocols[0].includes(token), false);
  assert.equal(protocols[1].includes("?"), false);
});

test("protocol construction reflects token rotation across connection attempts", () => {
  const firstKey = "a".repeat(43);
  const rotatedKey = "b".repeat(43);
  assert.deepEqual(buildWebSocketAuthProtocols(firstKey), ["aria-v1", `aria-auth.${firstKey}`]);
  assert.deepEqual(buildWebSocketAuthProtocols(rotatedKey), ["aria-v1", `aria-auth.${rotatedKey}`]);
});

test("short or missing keys produce no WebSocket auth protocol", () => {
  assert.deepEqual(buildWebSocketAuthProtocols("short"), []);
  assert.deepEqual(buildWebSocketAuthProtocols(""), []);
  assert.deepEqual(buildWebSocketAuthProtocols(undefined), []);
});
