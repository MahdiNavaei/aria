const DESKTOP_HINTS = [
  "desktop",
  "excel",
  "word",
  "windows",
  "cursor",
  "ویندوز",
  "اکسل",
  "ورد",
  "فایل",
  "کلیک",
];

/**
 * @param {{ selectedDomain: string; goal: string }} params
 * @returns {boolean}
 */
export function isMcpRequiredForTask(params) {
  const domain = String(params.selectedDomain || "auto").toLowerCase();
  if (domain === "desktop") {
    return true;
  }
  if (domain !== "auto") {
    return false;
  }
  const goal = String(params.goal || "").toLowerCase();
  return DESKTOP_HINTS.some((token) => goal.includes(token));
}

/**
 * @param {{ selectedDomain: string; goal: string; mcpStatus: string }} params
 * @returns {boolean}
 */
export function isTaskStartBlockedByMcp(params) {
  const required = isMcpRequiredForTask({
    selectedDomain: params.selectedDomain,
    goal: params.goal,
  });
  return required && String(params.mcpStatus || "unknown").toLowerCase() !== "connected";
}

/**
 * @param {{ last_error_code?: string | null; last_error_message?: string | null; retry_hint?: string | null }} diagnostics
 * @returns {string}
 */
export function formatMcpDiagnostic(diagnostics) {
  const code = diagnostics?.last_error_code || "MCP_PORT_CLOSED";
  const message = diagnostics?.last_error_message || "No MCP session available.";
  const hint = diagnostics?.retry_hint || "Start MCP server and retry.";
  return `${code}: ${message} ${hint}`.trim();
}
