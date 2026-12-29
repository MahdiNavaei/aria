const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "::1"]);
const DEFAULT_BACKEND_PORT = "8000";
const DEFAULT_WS_BASE_URL = `ws://localhost:${DEFAULT_BACKEND_PORT}/ws`;

/**
 * @param {string} value
 * @returns {string}
 */
function trimSlashes(value) {
  return String(value || "").trim().replace(/\/+$/, "");
}

/**
 * @param {string} raw
 * @returns {string}
 */
function normalizeWsBaseUrl(raw) {
  const value = trimSlashes(raw);
  if (!value) {
    return DEFAULT_WS_BASE_URL;
  }

  if (value.startsWith("ws://") || value.startsWith("wss://")) {
    return value;
  }

  if (value.startsWith("http://") || value.startsWith("https://")) {
    const url = new URL(value);
    const protocol = url.protocol === "https:" ? "wss:" : "ws:";
    return `${protocol}//${url.host}/ws`;
  }

  return DEFAULT_WS_BASE_URL;
}

/**
 * @param {string} raw
 * @returns {string}
 */
function normalizeApiBaseToWs(raw) {
  const url = new URL(raw);
  const protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${url.host}/ws`;
}

/**
 * @param {{ hostname?: string; host?: string; protocol?: string; port?: string; origin?: string }} locationLike
 * @returns {string}
 */
function wsFromLocation(locationLike) {
  const protocol = locationLike.protocol === "https:" ? "wss:" : "ws:";
  const host = locationLike.host || "";
  const hostname = (locationLike.hostname || "").toLowerCase();

  if (LOCAL_HOSTS.has(hostname)) {
    return `${protocol}//${hostname}:${DEFAULT_BACKEND_PORT}/ws`;
  }
  if (host) {
    return `${protocol}//${host}/ws`;
  }
  return DEFAULT_WS_BASE_URL;
}

/**
 * Resolve websocket base URL from explicit WS env, API env, then browser location.
 * @param {{ env?: Record<string, string | undefined>; location?: { hostname?: string; host?: string; protocol?: string; port?: string; origin?: string } }} [opts]
 * @returns {string}
 */
export function resolveWebSocketBaseUrl(opts = {}) {
  const env = opts.env || {};
  const explicit = trimSlashes(env.NEXT_PUBLIC_WS_URL || "");
  if (explicit) {
    return normalizeWsBaseUrl(explicit);
  }

  const apiBase = trimSlashes(env.NEXT_PUBLIC_API_BASE_URL || env.NEXT_PUBLIC_API_URL || "");
  if (apiBase) {
    try {
      return normalizeApiBaseToWs(apiBase);
    } catch {
      // fall through to location/default
    }
  }

  const locationLike = opts.location || (typeof window !== "undefined" ? window.location : undefined);
  if (locationLike) {
    return wsFromLocation(locationLike);
  }

  return DEFAULT_WS_BASE_URL;
}

/**
 * @param {{ baseUrl: string; sessionId: string }} params
 * @returns {string}
 */
export function buildSessionWebSocketUrl(params) {
  const base = trimSlashes(params.baseUrl || DEFAULT_WS_BASE_URL);
  const sessionId = encodeURIComponent(String(params.sessionId || "").trim());
  if (!sessionId) {
    return `${base}/session/default`;
  }
  return `${base}/session/${sessionId}`;
}

export { DEFAULT_WS_BASE_URL };
