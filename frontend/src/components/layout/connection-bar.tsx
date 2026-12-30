"use client";

import { useAgentStore } from "@/stores/agent-store";
import { ConnectionStatus } from "@/components/atoms/connection-status";
import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";
import { retryWebSocketNow } from "@/lib/websocket/connection-manager";

export function ConnectionBar() {
  const { locale } = useI18n();
  const { connectionState, sessionId, latency, wsLastEventId, wsResolvedUrl, wsReconnectAttempts } = useAgentStore();

  // Only show when not connected
  if (connectionState === "connected") return null;

  return (
    <div
      className={cn(
        "min-h-7 shrink-0 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 py-1 text-xs border-t border-border px-2 sm:px-4",
        connectionState === "failed"
          ? "bg-red-500/10 text-red-400"
          : "bg-amber-500/10 text-amber-400"
      )}
    >
      <ConnectionStatus state={connectionState} />
      {sessionId && (
        <span className="hidden sm:inline text-muted-foreground font-mono">
          {locale === "fa" ? "جلسه" : "Session"}: {sessionId.slice(0, 8)}
        </span>
      )}
      {latency > 0 && (
        <span className="hidden sm:inline text-muted-foreground font-mono">
          {locale === "fa" ? "تأخیر" : "Latency"}: {latency}ms
        </span>
      )}
      {wsLastEventId && (
        <span className="hidden sm:inline text-muted-foreground font-mono">
          {locale === "fa" ? "آخرین رویداد" : "Last event"}: {wsLastEventId}
        </span>
      )}
      {wsResolvedUrl && (
        <span className="text-muted-foreground font-mono hidden lg:inline">
          WS: {wsResolvedUrl}
        </span>
      )}
      <button
        type="button"
        onClick={retryWebSocketNow}
        disabled={connectionState === "connecting"}
        className="rounded border border-border px-2 py-0.5 text-[11px] text-muted-foreground hover:bg-accent disabled:opacity-50"
      >
        {locale === "fa" ? "تلاش مجدد" : "Retry now"}
      </button>
      {wsReconnectAttempts > 0 && (
        <span className="hidden sm:inline text-muted-foreground font-mono text-[11px]">
          {locale === "fa" ? "تلاش" : "Attempt"}: {wsReconnectAttempts}
        </span>
      )}
    </div>
  );
}
