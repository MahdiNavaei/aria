import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";

interface HealthResponse {
  status: string;
  version?: string;
  environment?: string;
}

interface ReadyResponse {
  status: string;
  redis?: string;
  kafka?: string;
  qdrant?: string;
  ollama?: string;
}

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => apiGet<HealthResponse>("/health/"),
    refetchInterval: 30000,
  });
}

export function useHealthReady() {
  return useQuery({
    queryKey: ["health", "ready"],
    queryFn: () => apiGet<ReadyResponse>("/health/ready"),
    refetchInterval: 15000,
  });
}
