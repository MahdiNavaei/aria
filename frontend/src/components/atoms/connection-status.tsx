"use client";

import { cn } from "@/lib/utils";
import type { ConnectionState } from "@/stores/agent-store";
import { Wifi, WifiOff, Loader2 } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

const config: Record<ConnectionState, { color: string; icon: "wifi" | "off" | "loading"; label: string }> = {
  connected: { color: "text-emerald-400", icon: "wifi", label: "Connected" },
  connecting: { color: "text-amber-400", icon: "loading", label: "Connecting..." },
  reconnecting: { color: "text-amber-400", icon: "loading", label: "Reconnecting..." },
  disconnected: { color: "text-zinc-400", icon: "off", label: "Disconnected" },
  failed: { color: "text-red-400", icon: "off", label: "Failed" },
};

export function ConnectionStatus({ state, className }: { state: ConnectionState; className?: string }) {
  const { locale } = useI18n();
  const c = config[state];
  const label =
    locale === "fa"
      ? state === "connected"
        ? "متصل"
        : state === "connecting"
          ? "در حال اتصال..."
          : state === "reconnecting"
            ? "اتصال مجدد..."
            : state === "disconnected"
              ? "قطع"
              : "ناموفق"
      : c.label;
  return (
    <div className={cn("flex items-center gap-1.5 text-xs", c.color, className)}>
      {c.icon === "wifi" && <Wifi className="w-3.5 h-3.5" />}
      {c.icon === "off" && <WifiOff className="w-3.5 h-3.5" />}
      {c.icon === "loading" && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
      <span>{label}</span>
    </div>
  );
}
