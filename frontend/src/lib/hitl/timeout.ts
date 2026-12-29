const DEFAULT_HITL_TIMEOUT_SECONDS = 60;

export function normalizeHitlTimeout(timeout: number | undefined): number {
  const numeric = Number(timeout);
  if (!Number.isFinite(numeric)) {
    return DEFAULT_HITL_TIMEOUT_SECONDS;
  }
  return Math.max(Math.floor(numeric), 1);
}
