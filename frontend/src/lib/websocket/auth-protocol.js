/** Build browser WebSocket auth subprotocols without putting keys in the URL. */
const MIN_API_KEY_LENGTH = 32;

export function buildWebSocketAuthProtocols(apiToken) {
  const token = typeof apiToken === "string" ? apiToken.trim() : "";
  if (token.length < MIN_API_KEY_LENGTH) return [];
  return ["aria-v1", `aria-auth.${token}`];
}
