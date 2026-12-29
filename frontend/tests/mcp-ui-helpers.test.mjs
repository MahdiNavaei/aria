import test from "node:test";
import assert from "node:assert/strict";

import {
  formatMcpDiagnostic,
  isMcpRequiredForTask,
  isTaskStartBlockedByMcp,
} from "../src/lib/mcp/ui-helpers.js";

test("desktop domain always requires MCP", () => {
  assert.equal(isMcpRequiredForTask({ selectedDomain: "desktop", goal: "anything" }), true);
});

test("auto domain with web goal does not require MCP", () => {
  assert.equal(
    isMcpRequiredForTask({ selectedDomain: "auto", goal: "open https://example.com and summarize" }),
    false,
  );
});

test("auto domain with desktop-like goal requires MCP", () => {
  assert.equal(
    isMcpRequiredForTask({ selectedDomain: "auto", goal: "open excel and create report" }),
    true,
  );
});

test("task start is blocked when MCP required but disconnected", () => {
  assert.equal(
    isTaskStartBlockedByMcp({
      selectedDomain: "desktop",
      goal: "open excel",
      mcpStatus: "disconnected",
    }),
    true,
  );
});

test("task start is allowed for non-MCP domains", () => {
  assert.equal(
    isTaskStartBlockedByMcp({
      selectedDomain: "job_apply",
      goal: "find jobs",
      mcpStatus: "disconnected",
    }),
    false,
  );
});

test("formatted MCP diagnostic contains code and hint", () => {
  const formatted = formatMcpDiagnostic({
    last_error_code: "MCP_PORT_CLOSED",
    last_error_message: "No MCP server is running.",
    retry_hint: "Start MCP server and retry.",
  });
  assert.match(formatted, /MCP_PORT_CLOSED/);
  assert.match(formatted, /Start MCP server and retry/);
});
