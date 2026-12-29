import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";

interface AnalysisSummaryResponse {
  health_score?: number;
  total_failures?: number;
}

interface ClusterResponse {
  count?: number;
  clusters?: Array<{
    cluster_id?: string;
    category?: string;
    failure_count?: number;
  }>;
}

interface RecentResponse {
  failures?: Array<{
    error_message?: string;
    severity?: string;
    category?: string;
  }>;
}

export interface FailureAnalysisReport {
  health_score: number;
  total_failures: number;
  top_clusters: { cluster_id: string; category: string; count: number }[];
  recent_failures: { error_message: string; severity: string; category: string }[];
}

export function useFailureAnalysis(hours = 24) {
  return useQuery({
    queryKey: ["failures", "analysis", hours],
    queryFn: async (): Promise<FailureAnalysisReport> => {
      const [analysis, clusters, recent] = await Promise.all([
        apiGet<AnalysisSummaryResponse>(`/api/failures/analysis?hours=${hours}`),
        apiGet<ClusterResponse>(`/api/failures/clusters?hours=${hours}`),
        apiGet<RecentResponse>(`/api/failures/recent?hours=${hours}&limit=50`),
      ]);

      const topClusters = (clusters.clusters ?? []).slice(0, 5).map((cluster) => ({
        cluster_id: cluster.cluster_id ?? "",
        category: cluster.category ?? "unknown",
        count: cluster.failure_count ?? 0,
      }));

      const recentFailures = (recent.failures ?? []).map((failure) => ({
        error_message: failure.error_message ?? "",
        severity: failure.severity ?? "low",
        category: failure.category ?? "unknown",
      }));

      return {
        health_score: analysis.health_score ?? 1,
        total_failures: analysis.total_failures ?? 0,
        top_clusters: topClusters,
        recent_failures: recentFailures,
      };
    },
  });
}

export function useFailureClusters(hours = 24) {
  return useQuery({
    queryKey: ["failures", "clusters", hours],
    queryFn: () => apiGet<ClusterResponse>(`/api/failures/clusters?hours=${hours}`),
  });
}

export function useRecentFailures(hours = 24, limit = 50) {
  return useQuery({
    queryKey: ["failures", "recent", hours, limit],
    queryFn: () => apiGet<RecentResponse>(`/api/failures/recent?hours=${hours}&limit=${limit}`),
  });
}
