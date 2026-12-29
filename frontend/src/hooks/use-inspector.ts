import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";

interface WhyNotExplanation {
  action: string;
  status: string;
  summary: string;
  reasons: { type: string; description: string; constraint?: string }[];
  suggestion?: string;
  trace_id?: string;
}

export function useWhyNotTrace(traceId: string | null) {
  return useQuery({
    queryKey: ["why-not", "trace", traceId],
    queryFn: async () => {
      const response = await apiGet<
        WhyNotExplanation[] | { explanations?: WhyNotExplanation[] }
      >(`/api/why-not/trace/${traceId}`);
      if (Array.isArray(response)) {
        return response;
      }
      return Array.isArray(response.explanations) ? response.explanations : [];
    },
    enabled: !!traceId,
  });
}

export function useWhyNotAction(action: string | null) {
  return useQuery({
    queryKey: ["why-not", action],
    queryFn: () => apiGet<WhyNotExplanation>(`/api/why-not/${action}`),
    enabled: !!action,
  });
}
