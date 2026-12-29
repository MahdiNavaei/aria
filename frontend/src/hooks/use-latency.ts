import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";

interface LatencyBudget {
  trace_id: string;
  total_budget_ms: number;
  elapsed_ms: number;
  remaining_ms: number;
  components: Record<string, { budget_ms: number; elapsed_ms: number }>;
}

export function useLatencyBudgets() {
  return useQuery({
    queryKey: ["latency", "budgets"],
    queryFn: async () => {
      const response = await apiGet<{ budgets?: LatencyBudget[] }>("/api/latency/budgets");
      return response.budgets ?? [];
    },
    refetchInterval: 5000,
  });
}

export function useLatencyBudget(traceId: string | null) {
  return useQuery({
    queryKey: ["latency", "budgets", traceId],
    queryFn: () => apiGet<LatencyBudget>(`/api/latency/budgets/${traceId}`),
    enabled: !!traceId,
  });
}
