import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";
import { normalizeHitlTimeout } from "@/lib/hitl/timeout";
import { useAgentStore } from "@/stores/agent-store";

interface PendingCountResponse {
  count: number;
}

interface LatestPendingResponse {
  pending: {
    request_id: string;
    reason: string;
    severity: string;
    risk_level?: "low" | "medium" | "high";
    task_id: string;
    context?: Record<string, unknown>;
    timeout?: number;
    valid_actions?: string[];
    user_explanation?: string;
    action_summary?: string;
    risk_description?: string;
    if_approved?: string;
    if_rejected?: string;
  } | null;
}

/**
 * Fetches HITL pending count and latest pending on mount.
 * Updates agent store so banner/sidebar show correct state before WS events.
 */
export function useHitlPending() {
  const addHitlRequest = useAgentStore((s) => s.addHitlRequest);
  const clearHitlRequests = useAgentStore((s) => s.clearHitlRequests);

  const { data: countData } = useQuery({
    queryKey: ["hitl", "pending_count"],
    queryFn: () => apiGet<PendingCountResponse>("/api/hitl/pending_count"),
    refetchInterval: 5000,
  });

  const { data: latestData } = useQuery({
    queryKey: ["hitl", "latest_pending"],
    queryFn: () => apiGet<LatestPendingResponse>("/api/hitl/latest_pending"),
    refetchInterval: 5000,
    enabled: (countData?.count ?? 0) > 0,
  });

  useEffect(() => {
    const pending = latestData?.pending;
    if (!pending?.request_id) return;
    const currentRequests = useAgentStore.getState().hitlRequests;
    if (currentRequests.some((r) => r.id === pending.request_id)) return;
    addHitlRequest({
      id: pending.request_id,
      reason: pending.reason,
      context: pending.context || { task_id: pending.task_id },
      taskId: pending.task_id,
      riskLevel: pending.risk_level || "medium",
      timeout: normalizeHitlTimeout(pending.timeout),
      validActions: pending.valid_actions || ["approve", "reject", "retry"],
      userExplanation: pending.user_explanation,
      actionSummary: pending.action_summary,
      riskDescription: pending.risk_description,
      ifApproved: pending.if_approved,
      ifRejected: pending.if_rejected,
    });
  }, [latestData, addHitlRequest]);

  useEffect(() => {
    if (!countData) return;
    if (countData.count > 0) return;
    if (useAgentStore.getState().hitlRequests.length === 0) return;
    clearHitlRequests();
  }, [countData, clearHitlRequests]);
}
