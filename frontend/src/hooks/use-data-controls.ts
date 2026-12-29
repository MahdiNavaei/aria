import { useMutation } from "@tanstack/react-query";
import { apiPost, apiGet } from "@/lib/api/client";

export function useDeleteData() {
  return useMutation({
    mutationFn: (category: string) =>
      apiPost(`/api/data-governance/delete/${category}`, {}),
  });
}

export function useResetSkills() {
  return useMutation({
    mutationFn: () => apiPost("/api/data-governance/reset-skills", {}),
  });
}

export function useRevokeAccess() {
  return useMutation({
    mutationFn: () => apiPost("/api/data-governance/revoke-access", {}),
  });
}

export function useExportSummary() {
  return useMutation({
    mutationFn: async () => {
      const data = await apiGet<Record<string, unknown>>("/api/data-governance/export-summary");
      // Trigger download
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "aria_data_export.json";
      a.click();
      URL.revokeObjectURL(url);
      return data;
    },
  });
}
