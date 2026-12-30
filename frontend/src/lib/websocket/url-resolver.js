const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "::1", "[::1]"]);
const DEFAULT_BACKEND_PORT = "8000";
const DEFAULT_WS_BASE_URL = new URL("/ws", "ws:" + "//localhost:" + DEFAULT_BACKEND_PORT).href;

function trimSlashes(value) {
  return String(value || "").trim().replace(/\/+$/, "");
}

function isLoopback(hostname) {
  return LOCAL_HOSTS.has(String(hostname || "").toLowerCase());
}

function validateWsUrl(url) {
  if (!["ws:", "wss:"].includes(url.protocol)) {
    throw new Error("Invalid WebSocket endpoint protocol.");
  }
  if (url.username || url.password || url.search || url.hash) {
    throw new Error("WebSocket endpoint must not contain credentials, query, or fragment.");
  }
  if (url.protocol === "ws:" && !isLoopback(url.hostname)) {
    throw new Error("Remote ARIA WebSocket endpoints require TLS (wss).");
  }
  return trimSlashes(url.href);
}

function normalizeWsBaseUrl(raw) {
  const value = trimSlashes(raw);
  if (!value) return DEFAULT_WS_BASE_URL;
  const url = new URL(value);
  if (["http:", "https:"].includes(url.protocol)) {
    return normalizeApiBaseToWs(value);
  }
  return validateWsUrl(url);
}

function normalizeApiBaseToWs(raw) {
  const url = new URL(raw);
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
    throw new Error("Invalid ARIA API endpoint.");
  }
  url.protocol = url.protocol === "https:" || !isLoopback(url.hostname) ? "wss:" : "ws:";
  url.pathname = "/ws";
  url.search = "";
  url.hash = "";
  return validateWsUrl(url);
}

function wsFromLocation(locationLike) {
  const hostname = String(locationLike.hostname || "").toLowerCase();
  const host = String(locationLike.host || "");
  if (!host) return DEFAULT_WS_BASE_URL;
  const loopback = isLoopback(hostname);
  const protocol = locationLike.protocol === "https:" || !loopback ? "wss:" : "ws:";
  const authority = loopback ? (hostname === "::1" ? "[::1]" : hostname) + ":" + DEFAULT_BACKEND_PORT : host;
  return validateWsUrl(new URL(protocol + "//" + authority + "/ws"));
}

/** Resolve websocket base URL from explicit WS env, API env, then browser location. */
export function resolveWebSocketBaseUrl(opts = {}) {
  const env = opts.env || {};
  const explicit = trimSlashes(env.NEXT_PUBLIC_WS_URL || "");
  if (explicit) return normalizeWsBaseUrl(explicit);

  const apiBase = trimSlashes(env.NEXT_PUBLIC_API_BASE_URL || env.NEXT_PUBLIC_API_URL || "");
  if (apiBase) return normalizeApiBaseToWs(apiBase);

  const locationLike = opts.location || (typeof window !== "undefined" ? window.location : undefined);
  return locationLike ? wsFromLocation(locationLike) : DEFAULT_WS_BASE_URL;
}

export function buildSessionWebSocketUrl(params) {
  const base = normalizeWsBaseUrl(params.baseUrl || DEFAULT_WS_BASE_URL);
  const sessionId = encodeURIComponent(String(params.sessionId || "").trim());
  return base + "/session/" + (sessionId || "default");
}

export { DEFAULT_WS_BASE_URL };
