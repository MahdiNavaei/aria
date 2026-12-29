"use client";

import { useEffect, useMemo } from "react";
import { useI18n } from "@/lib/i18n/client";
import { mergeUiSettings, useUISettings } from "@/hooks/use-ui-settings";
import { useHealth } from "@/hooks/use-health";
import { useUIStore } from "@/stores/ui-store";

export function StatusLine() {
  const { locale, t } = useI18n();
  const setStatusLineEnabled = useUIStore((state) => state.setStatusLineEnabled);
  const uiSettingsQuery = useUISettings();
  const health = useHealth();
  const uiSettings = useMemo(() => mergeUiSettings(uiSettingsQuery.data), [uiSettingsQuery.data]);
  const enabled = Boolean(uiSettings.status_line_enabled);

  useEffect(() => {
    setStatusLineEnabled(enabled);
  }, [enabled, setStatusLineEnabled]);

  if (!enabled) {
    return null;
  }

  const version = health.data?.version || "0.1.0";
  const environment = health.data?.environment || "dev";
  const lastSyncDate = health.dataUpdatedAt ? new Date(health.dataUpdatedAt) : new Date();
  const lastSync = lastSyncDate.toLocaleTimeString(locale === "fa" ? "fa-IR" : "en-US", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return (
    <div className="h-6 border-t border-border/70 bg-secondary/30 px-3 text-xs text-muted-foreground flex items-center justify-between">
      <span>{t("status_line.backend_version", "Backend")}: {version} · {environment}</span>
      <span>{t("status_line.last_sync", "Last sync")}: {lastSync}</span>
    </div>
  );
}
