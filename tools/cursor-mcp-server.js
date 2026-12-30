#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const { pathToFileURL, fileURLToPath } = require("url");

function parseArgs(argv) {
  const options = {
    transport: "stdio",
    port: process.env.ARIA_MCP_PORT || "8931",
    diagnosticsFile: process.env.ARIA_MCP_DIAGNOSTICS_FILE || "",
    probe: false,
    passthrough: [],
  };

  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--probe") {
      options.probe = true;
      continue;
    }
    if (token === "--transport" && i + 1 < argv.length) {
      options.transport = String(argv[i + 1] || "stdio").toLowerCase();
      i += 1;
      continue;
    }
    if (token.startsWith("--transport=")) {
      options.transport = token.split("=", 2)[1].toLowerCase();
      continue;
    }
    if (token === "--port" && i + 1 < argv.length) {
      options.port = String(argv[i + 1] || options.port);
      i += 1;
      continue;
    }
    if (token.startsWith("--port=")) {
      options.port = token.split("=", 2)[1];
      continue;
    }
    if (token === "--diagnostics-file" && i + 1 < argv.length) {
      options.diagnosticsFile = String(argv[i + 1] || "");
      i += 1;
      continue;
    }
    if (token.startsWith("--diagnostics-file=")) {
      options.diagnosticsFile = token.split("=", 2)[1];
      continue;
    }
    options.passthrough.push(token);
  }

  return options;
}

function normalizeImplName(value, fallback) {
  const normalized = String(value || fallback || "").trim().toLowerCase();
  return normalized || fallback;
}

const VENDOR_ROOT = path.resolve(__dirname, "..", "vendor");
const IMPL_ENTRIES = Object.freeze({
  "playwright-mcp": path.resolve(__dirname, "..", "vendor", "playwright-mcp", "packages", "playwright-mcp", "cli.js"),
  "mcp-playwright": path.resolve(__dirname, "..", "vendor", "mcp-playwright", "dist", "index.js"),
});

function requireVendorContainment(candidate) {
  if (!path.isAbsolute(candidate)) {
    throw new Error("Managed MCP custom entry must be an absolute path within vendor.");
  }
  const resolved = path.normalize(candidate);
  const relative = path.relative(VENDOR_ROOT, resolved);
  if (!relative || relative.startsWith(".." + path.sep) || relative === ".." || path.isAbsolute(relative)) {
    throw new Error("Managed MCP entry must remain inside the repository vendor directory.");
  }
  if (fs.existsSync(resolved)) {
    const realRoot = fs.realpathSync(VENDOR_ROOT);
    const realEntry = fs.realpathSync(resolved);
    const realRelative = path.relative(realRoot, realEntry);
    if (path.relative(VENDOR_ROOT, realRoot) !== "" || realRelative.startsWith(".." + path.sep) || realRelative === ".." ||
        path.isAbsolute(realRelative) || !fs.statSync(realEntry).isFile() || !/\.[cm]?js$/i.test(realEntry)) {
      throw new Error("Managed MCP entry is not a contained JavaScript file.");
    }
    return realEntry;
  }
  return resolved;
}

function resolveImplEntry(implName) {
  const impl = normalizeImplName(implName, "mcp-playwright");
  if (!Object.hasOwn(IMPL_ENTRIES, impl)) {
    throw new Error("Unknown managed MCP implementation.");
  }
  return requireVendorContainment(IMPL_ENTRIES[impl]);
}

function resolveVendorTarget() {
  const envEntry = process.env.ARIA_MCP_VENDOR_ENTRY;
  if (envEntry) {
    return {
      configuredImpl: "custom",
      resolvedImpl: "custom",
      fallbackImpl: null,
      entry: requireVendorContainment(envEntry),
      fallbackUsed: false,
    };
  }
  const configuredImpl = normalizeImplName(process.env.ARIA_MCP_IMPL, "mcp-playwright");
  const fallbackImpl = process.env.ARIA_MCP_FALLBACK_IMPL
    ? normalizeImplName(process.env.ARIA_MCP_FALLBACK_IMPL, "mcp-playwright")
    : null;
  const primary = resolveImplEntry(configuredImpl);
  if (fs.existsSync(primary)) {
    return { configuredImpl, resolvedImpl: configuredImpl, fallbackImpl, entry: primary, fallbackUsed: false };
  }
  if (fallbackImpl) {
    const fallback = resolveImplEntry(fallbackImpl);
    if (fs.existsSync(fallback)) {
      return { configuredImpl, resolvedImpl: fallbackImpl, fallbackImpl, entry: fallback, fallbackUsed: true };
    }
  }
  return { configuredImpl, resolvedImpl: configuredImpl, fallbackImpl, entry: primary, fallbackUsed: false };
}

function getPathKey(envMap) {
  const key = Object.keys(envMap).find((name) => name.toLowerCase() === "path");
  return key || "PATH";
}

function dedupePathEntries(entries) {
  const seen = new Set();
  const result = [];
  for (const entry of entries) {
    if (!path.isAbsolute(entry)) continue;
    const absolute = path.normalize(entry);
    const normalized = process.platform === "win32" ? absolute.toLowerCase() : absolute;
    if (!normalized || seen.has(normalized)) {
      continue;
    }
    seen.add(normalized);
    result.push(absolute);
  }
  return result;
}

function containedChildPath(directory, leaf) {
  // A PATH entry is an operator-configured absolute directory, not a path
  // component from a model or website. Accept only one literal basename.
  if (!path.isAbsolute(directory) || !leaf || leaf === "." || leaf === ".." ||
      path.basename(leaf) !== leaf || /[\\/]/.test(leaf)) {
    throw new Error("Invalid executable path component.");
  }
  const base = path.normalize(directory);
  const baseUrl = pathToFileURL(base.endsWith(path.sep) ? base : base + path.sep);
  const candidate = fileURLToPath(new URL(encodeURIComponent(leaf), baseUrl));
  if (path.relative(base, path.dirname(candidate)) !== "") {
    throw new Error("Executable path escaped its directory.");
  }
  return candidate;
}

function resolveNpxExecutable(pathEntries) {
  const names = process.platform === "win32"
    ? ["npx.cmd", "npx.exe", "npx"]
    : ["npx"];
  for (const base of pathEntries) {
    for (const name of names) {
      const candidate = containedChildPath(base, name);
      if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
        return candidate;
      }
    }
  }
  return null;
}

function buildChildEnv(baseEnv) {
  const env = { ...baseEnv };
  const forceNpxMissing = String(env.ARIA_MCP_TEST_FORCE_NPX_MISSING || "") === "1";
  const pathKey = getPathKey(env);
  const existingPath = String(env[pathKey] || env.PATH || "");
  const nodeDir = path.dirname(process.execPath);
  const prepended = [];

  if (nodeDir) {
    prepended.push(nodeDir);
  }
  if (process.platform === "win32" && env.APPDATA && path.isAbsolute(env.APPDATA)) {
    prepended.push(containedChildPath(env.APPDATA, "npm"));
  }

  const merged = dedupePathEntries([
    ...prepended,
    ...existingPath.split(path.delimiter).filter(Boolean),
  ]);
  env[pathKey] = merged.join(path.delimiter);
  if (pathKey !== "PATH") {
    env.PATH = env[pathKey];
  }

  const npxExecutable = forceNpxMissing ? null : resolveNpxExecutable(merged);
  return {
    env,
    pathKey,
    nodeDir,
    npxExecutable,
    npxForcedMissing: forceNpxMissing,
    pathPatched: prepended.length > 0,
  };
}

function emitWrapperDiagnostic(code, hint) {
  process.stderr.write(
    `[aria-mcp-wrapper] diagnostic code=${code} hint="${hint}"\n`
  );
  const diagnosticsFile = process.env.ARIA_MCP_DIAGNOSTICS_FILE;
  if (!diagnosticsFile) {
    return;
  }
  try {
    const record = {
      timestamp: new Date().toISOString(),
      code,
      hint,
    };
    fs.mkdirSync(path.dirname(diagnosticsFile), { recursive: true });
    fs.appendFileSync(diagnosticsFile, `${JSON.stringify(record)}\n`, { encoding: "utf8" });
  } catch (_error) {
    // Best effort diagnostics sink; never crash wrapper on file write issues.
  }
}

function emitProbe(target, options, envInfo) {
  const npxAvailable = Boolean(envInfo.npxExecutable);
  const payload = {
    wrapper: "tools/cursor-mcp-server.js",
    vendorEntry: target.entry,
    vendorExists: fs.existsSync(target.entry),
    configuredImpl: target.configuredImpl,
    resolvedImpl: target.resolvedImpl,
    fallbackImpl: target.fallbackImpl,
    fallbackUsed: target.fallbackUsed,
    transport: options.transport,
    port: options.port,
    pathKey: envInfo.pathKey,
    nodeDir: envInfo.nodeDir,
    pathPatched: envInfo.pathPatched,
    npxAvailable,
    npxExecutable: envInfo.npxExecutable,
    npxForcedMissing: envInfo.npxForcedMissing,
    diagnostic_code: npxAvailable ? null : "NPM_NPX_NOT_FOUND",
    diagnostic_hint: npxAvailable
      ? null
      : "Ensure Node installation directory is on PATH; verify npx --version",
    diagnosticsFile: options.diagnosticsFile || null,
  };
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

function main() {
  const options = parseArgs(process.argv.slice(2));
  if (options.diagnosticsFile) {
    process.env.ARIA_MCP_DIAGNOSTICS_FILE = options.diagnosticsFile;
  }
  let target;
  try {
    target = resolveVendorTarget();
  } catch (error) {
    process.stderr.write(`[aria-mcp-wrapper] invalid vendor configuration: ${error.message}\n`);
    process.exitCode = 2;
    return;
  }
  const vendorEntry = target.entry;
  const envInfo = buildChildEnv(process.env);
  const npxHint = "Ensure Node installation directory is on PATH; verify npx --version";

  if (options.probe) {
    emitProbe(target, options, envInfo);
    process.exit(fs.existsSync(vendorEntry) ? 0 : 2);
  }

  if (!fs.existsSync(vendorEntry)) {
    process.stderr.write(
      `[aria-mcp-wrapper] MCP vendor server missing: ${vendorEntry}\n` +
      "[aria-mcp-wrapper] Set ARIA_MCP_IMPL (mcp-playwright|playwright-mcp), ARIA_MCP_FALLBACK_IMPL, or ARIA_MCP_VENDOR_ENTRY.\n"
    );
    process.exit(2);
  }

  const childArgs = [vendorEntry, ...options.passthrough];
  if (options.transport === "http" && !childArgs.some((token) => token.startsWith("--port"))) {
    childArgs.push("--port", String(options.port));
  }

  process.stderr.write(
    `[aria-mcp-wrapper] launching ${vendorEntry} (impl=${target.resolvedImpl}, transport=${options.transport}, port=${options.port})\n`
  );
  if (!envInfo.npxExecutable) {
    emitWrapperDiagnostic("NPM_NPX_NOT_FOUND", npxHint);
  }

  const child = spawn(process.execPath, childArgs, {
    stdio: ["inherit", "inherit", "pipe"],
    env: envInfo.env,
    windowsHide: true,
  });

  const emittedCodes = new Set();
  function emitOnce(code, hint) {
    if (emittedCodes.has(code)) {
      return;
    }
    emittedCodes.add(code);
    emitWrapperDiagnostic(code, hint);
  }

  if (child.stderr) {
    child.stderr.on("data", (chunk) => {
      const text = String(chunk || "");
      process.stderr.write(text);
      if (/spawn\s+npx(?:\.cmd)?\s+enoent/i.test(text)) {
        emitOnce("NPM_NPX_NOT_FOUND", npxHint);
      }
      if (/failed to install browser/i.test(text)) {
        emitOnce(
          "PLAYWRIGHT_INSTALL_FAILED",
          "Playwright browser install failed. Verify npx availability and run npx playwright install chromium.",
        );
      }
    });
  }

  child.on("error", (error) => {
    process.stderr.write(`[aria-mcp-wrapper] failed to start: ${error.message}\n`);
    process.exit(1);
  });

  child.on("exit", (code, signal) => {
    if (signal) {
      process.exitCode = 1;
      process.stderr.write(`[aria-mcp-wrapper] child exited via signal: ${signal}\n`);
      return;
    }
    process.exitCode = code == null ? 1 : code;
  });
}

main();
