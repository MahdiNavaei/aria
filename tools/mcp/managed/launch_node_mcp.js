#!/usr/bin/env node
"use strict";

const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const SERVER_MAP = {
  cursor: "tools/cursor-mcp-server.js",
  playwright: "vendor/playwright-mcp/packages/playwright-mcp/cli.js",
  "mcp-playwright": "vendor/mcp-playwright/dist/index.js",
  filesystem: "vendor/servers/src/filesystem/dist/index.js",
  memory: "vendor/servers/src/memory/dist/index.js",
  sequentialthinking: "vendor/servers/src/sequentialthinking/dist/index.js",
};

function main() {
  const serverName = String(process.argv[2] || "").trim();
  if (!serverName || !(serverName in SERVER_MAP)) {
    const choices = Object.keys(SERVER_MAP).sort().join(", ");
    console.error(`Unknown managed Node MCP server '${serverName}'. Supported: ${choices}`);
    process.exit(2);
  }

  const repoRoot = path.resolve(__dirname, "..", "..", "..");
  const targetPath = path.resolve(repoRoot, SERVER_MAP[serverName]);
  if (!fs.existsSync(targetPath)) {
    console.error(`Managed MCP script not found: ${targetPath}`);
    process.exit(2);
  }

  const passthrough = process.argv.slice(3);
  const child = spawn(
    process.execPath,
    [targetPath, ...passthrough],
    {
      cwd: repoRoot,
      stdio: "inherit",
      env: process.env,
    },
  );

  child.on("exit", (code) => {
    process.exit(code ?? 1);
  });
  child.on("error", (err) => {
    console.error(`Failed to start managed MCP server '${serverName}': ${err?.message || err}`);
    process.exit(1);
  });
}

main();
