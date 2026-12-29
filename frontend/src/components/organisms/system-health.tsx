"use client";

import { cn } from "@/lib/utils";
import { useSystemHealth } from "@/hooks/use-metrics";
import { useI18n } from "@/lib/i18n/client";

const services = [
  { key: "api", label: "api" },
  { key: "redis", label: "redis" },
  { key: "kafka", label: "kafka" },
  { key: "qdrant", label: "qdrant" },
  { key: "ollama", label: "ollama" },
  { key: "mcp", label: "mcp" },
  { key: "llm_brain", label: "llm:brain" },
  { key: "llm_eye", label: "llm:eye" },
  { key: "llm_coder", label: "llm:coder" },
  { key: "llm_adaptive_routing", label: "llm:adaptive" },
  { key: "qlora_background_worker", label: "qlora:worker" },
] as const;

function StatusDot({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  const healthyStatuses = new Set(["healthy", "ok", "enabled", "registered", "connected", "active", "running"]);
  const unhealthyStatuses = new Set(["unhealthy", "error", "failed", "disconnected", "missing"]);
  const tone = healthyStatuses.has(normalized)
    ? "healthy"
    : unhealthyStatuses.has(normalized)
      ? "unhealthy"
      : "degraded";

  return (
    <span
      className={cn(
        "w-2 h-2 rounded-full inline-block",
        tone === "healthy" ? "bg-emerald-500" :
        tone === "unhealthy" ? "bg-red-500" :
        "bg-amber-500"
      )}
    />
  );
}

export function SystemHealth({ className }: { className?: string }) {
  const { t, formatNumber } = useI18n();
  const { data, isLoading } = useSystemHealth();
  const missingModels = data?.ollama_missing_models || [];
  const pendingRuns = data?.qlora_pending_runs ?? 0;
  const runningRuns = data?.qlora_running_runs ?? 0;
  const mcpDetails = data?.mcp_details;
  const showMcpDiagnostics = !isLoading && mcpDetails && mcpDetails.status !== "connected";

  return (
    <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
      <h3 className="text-sm font-semibold mb-3">{t("system.health", "System Health")}</h3>
      <div className="space-y-2">
        {services.map((svc) => {
          const status = data ? (data as unknown as Record<string, string>)[svc.key] || "unknown" : "unknown";
          return (
            <div key={svc.key} className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground uppercase text-xs">{svc.label}</span>
              <div className="flex items-center gap-1.5">
                {isLoading ? (
                  <div className="w-2 h-2 rounded-full bg-muted animate-pulse" />
                ) : (
                  <StatusDot status={status} />
                )}
                <span className="text-xs">{isLoading ? "..." : status}</span>
              </div>
            </div>
          );
        })}
        {!isLoading && missingModels.length > 0 && (
          <div className="mt-2 rounded border border-amber-500/30 bg-amber-500/10 p-2 text-[11px] text-amber-200">
            {t("system.missing_models", "Missing models")}: {missingModels.join(", ")}
          </div>
        )}
        {showMcpDiagnostics && (
          <div className="mt-2 rounded border border-red-500/30 bg-red-500/10 p-2 text-[11px] text-red-200">
            <div className="font-semibold mb-1">
              MCP {t("common.disconnected", "Disconnected")} ({mcpDetails.last_error_code || "MCP_PORT_CLOSED"})
            </div>
            <div className="text-red-100/90">{mcpDetails.last_error_message || "No MCP session available."}</div>
            <div className="mt-1 text-red-100/80">Configured: {mcpDetails.configured_endpoint || mcpDetails.endpoint}</div>
            <div className="mt-1 text-red-100/80">Resolved: {mcpDetails.resolved_endpoint || mcpDetails.endpoint}</div>
            <div className="mt-1 text-red-100/80">{mcpDetails.retry_hint}</div>
            <div className="mt-1 text-red-100/80 font-mono">Start: {mcpDetails.start_command_hint}</div>
            {mcpDetails.last_mcp_tool_failure && (
              <div className="mt-1 text-red-100/80">
                Last tool failure: {mcpDetails.last_mcp_tool_failure.tool_name} ({mcpDetails.last_mcp_tool_failure.error_code})
              </div>
            )}
          </div>
        )}
        {!isLoading && (
          <div className="mt-2 rounded border border-border/60 bg-muted/20 p-2 text-[11px] text-muted-foreground">
            {t("system.qlora_queue", "QLoRA queue")}: {formatNumber(pendingRuns)} {t("system.pending", "pending")}, {formatNumber(runningRuns)} {t("system.running", "running")}
          </div>
        )}
      </div>
    </div>
  );
}
