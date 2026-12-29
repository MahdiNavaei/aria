import { useQuery, useMutation } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api/client";

interface ReplayRequest {
  trace_id: string;
  mode?: "exact" | "counterfactual";
  stop_on_divergence?: boolean;
  counterfactuals?: Record<string, unknown>;
}

interface ReplayResult {
  trace_id: string;
  status: string;
  steps_replayed: number;
  diverged: boolean;
  divergence_point?: number;
  results: unknown[];
}

export function useReplayTrace() {
  return useMutation({
    mutationFn: (data: ReplayRequest) =>
      apiPost<ReplayResult>("/api/replay", data),
  });
}

export function useReplayResult(traceId: string | null) {
  return useQuery({
    queryKey: ["replay", traceId],
    queryFn: () => apiGet<ReplayResult>(`/api/replay/${traceId}`),
    enabled: !!traceId,
  });
}
