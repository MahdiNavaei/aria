import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiPost } from "@/lib/api/client";

interface ArtifactActionResponse {
  artifact_id: string;
  status: string;
  path: string;
}

export function usePromoteArtifact() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (artifactId: string) =>
      apiPost<ArtifactActionResponse>(`/api/artifacts/${artifactId}/promote`, {}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["analytics", "learning"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
}

export function useRollbackArtifact() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (artifactId: string) =>
      apiPost<ArtifactActionResponse>(`/api/artifacts/${artifactId}/rollback`, {}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["analytics", "learning"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
}
