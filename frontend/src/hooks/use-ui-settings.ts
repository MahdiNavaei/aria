import { useQuery } from "@tanstack/react-query";

export interface UISettings {
  status_line_enabled: boolean;
}

const DEFAULT_UI_SETTINGS: UISettings = {
  status_line_enabled: true,
};

export function mergeUiSettings(raw?: Partial<UISettings> | null): UISettings {
  if (!raw || typeof raw !== "object") {
    return { ...DEFAULT_UI_SETTINGS };
  }
  return {
    ...DEFAULT_UI_SETTINGS,
    ...raw,
  };
}

export function useUISettings() {
  return useQuery({
    queryKey: ["ui-settings"],
    queryFn: async (): Promise<Partial<UISettings>> => {
      return {};
    },
    staleTime: 60_000,
  });
}
