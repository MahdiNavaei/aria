import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPatch } from "@/lib/api/client";
import { useLocalAuth } from "@/components/auth/api-auth-gate";

export interface FeatureFlag {
  name: string;
  enabled: boolean;
  description: string;
  rollout_percent: number;
  updated_at: string;
}

export type FeatureFlagMap = Record<string, FeatureFlag>;

export function useFeatureFlags() {
  const isAdmin = useLocalAuth()?.isAdmin === true;
  return useQuery({
    enabled: isAdmin,
    queryKey: ["features"],
    queryFn: () => apiGet<FeatureFlagMap>("/api/features"),
    refetchInterval: 30000,
  });
}

interface UpdatePayload {
  flagName: string;
  enabled?: boolean;
  rollout_percent?: number;
}

export function useUpdateFeatureFlag() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ flagName, ...payload }: UpdatePayload) =>
      apiPatch<FeatureFlag>(`/api/features/${flagName}`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["features"] });
    },
  });
}
