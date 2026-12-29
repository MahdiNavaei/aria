"use client";

import { useMemo, useState } from "react";
import { Plug, RefreshCw, Unplug } from "lucide-react";
import { resolveMCPConnectionState, useMCPCatalog, useMCPConnect, useMCPDisconnect, useMCPStatus, useMCPTools } from "@/hooks/use-mcp";
import { ApiError } from "@/lib/api/client";
import { useI18n } from "@/lib/i18n/client";

function parseMCPError(error: unknown, locale: string): string {
  if (error instanceof ApiError) {
    try {
      const payload = JSON.parse(error.body) as { detail?: unknown };
      const detail = payload?.detail;
      if (typeof detail === "string" && detail.trim()) {
        return detail.trim();
      }
      if (detail && typeof detail === "object") {
        const typed = detail as Record<string, unknown>;
        const code = typeof typed.code === "string" ? typed.code : "";
        const message = typeof typed.message === "string" ? typed.message : "";
        if (code || message) {
          return [code, message].filter(Boolean).join(": ");
        }
      }
    } catch {
      return error.message;
    }
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return locale === "fa" ? "عملیات MCP ناموفق بود." : "MCP operation failed.";
}

export function MCPPanel() {
  const { locale } = useI18n();
  const [mode, setMode] = useState<"preset" | "custom">("preset");
  const [selectedServer, setSelectedServer] = useState("cursor");
  const [serverName, setServerName] = useState("cursor");
  const [commandText, setCommandText] = useState("node tools/cursor-mcp-server.js");
  const [endpointText, setEndpointText] = useState("");
  const [allowUnknownServer, setAllowUnknownServer] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const catalog = useMCPCatalog();
  const status = useMCPStatus();
  const tools = useMCPTools();
  const connect = useMCPConnect();
  const disconnect = useMCPDisconnect();
  const connectionState = resolveMCPConnectionState(status.data);

  const catalogServers = useMemo(() => catalog.data?.servers ?? [], [catalog.data?.servers]);
  const resolvedSelectedServer = useMemo(() => {
    if (catalogServers.some((item) => item.server_name === selectedServer)) {
      return selectedServer;
    }
    return catalogServers[0]?.server_name ?? selectedServer;
  }, [catalogServers, selectedServer]);

  const commandPreview = useMemo(
    () =>
      commandText
        .split(" ")
        .map((part) => part.trim())
        .filter(Boolean),
    [commandText],
  );
  const normalizedServerName = serverName.trim();
  const normalizedEndpoint = endpointText.trim();
  const requiresExplicitApproval = useMemo(() => {
    if (!normalizedServerName) {
      return false;
    }
    const match = catalogServers.find((item) => item.server_name === normalizedServerName);
    if (match) {
      return match.requires_explicit_approval;
    }
    return true;
  }, [catalogServers, normalizedServerName]);

  const persistPreferredServer = (server: string) => {
    if (typeof window === "undefined") return;
    try {
      const normalized = server.trim();
      if (!normalized) return;
      window.localStorage.setItem("aria.mcp.preferred_server", normalized);
    } catch {
      // ignore storage errors
    }
  };

  const handleSelectPreset = (server: string) => {
    const entry = catalogServers.find((item) => item.server_name === server);
    setMode("preset");
    setSelectedServer(server);
    setServerName(entry?.server_name ?? server);
    setCommandText((entry?.default_command ?? []).join(" "));
    setEndpointText(entry?.default_endpoint ?? "");
    setAllowUnknownServer(Boolean(entry && !entry.allowlisted));
    setMessage(null);
    persistPreferredServer(entry?.server_name ?? server);
  };

  const handleCustomMode = () => {
    setMode("custom");
    setServerName("");
    setCommandText("");
    setEndpointText("");
    setAllowUnknownServer(false);
    setMessage(null);
  };

  const handleConnect = async () => {
    if (!normalizedServerName) {
      setMessage(locale === "fa" ? "نام سرور الزامی است." : "Server name is required.");
      return;
    }
    if (commandPreview.length === 0 && !normalizedEndpoint) {
      setMessage(locale === "fa" ? "حداقل یکی از command یا endpoint را وارد کنید." : "Provide at least command or endpoint.");
      return;
    }
    if (requiresExplicitApproval && !allowUnknownServer) {
      setMessage(
        locale === "fa"
          ? "این MCP در allowlist نیست. برای اتصال، تایید صریح را فعال کنید."
          : "This MCP server is outside allowlist. Enable explicit approval to connect.",
      );
      return;
    }
    try {
      await connect.mutateAsync({
        server_name: normalizedServerName,
        command: commandPreview.length > 0 ? commandPreview : undefined,
        endpoint: normalizedEndpoint || undefined,
        allow_unknown_server: allowUnknownServer,
      });
      setMessage(locale === "fa" ? `متصل شد: ${normalizedServerName}` : `Connected to ${normalizedServerName}`);
      persistPreferredServer(normalizedServerName);
    } catch (exc) {
      setMessage(parseMCPError(exc, locale));
    }
  };

  const handleDisconnect = async (name: string) => {
    try {
      await disconnect.mutateAsync(name);
      setMessage(locale === "fa" ? `قطع اتصال: ${name}` : `Disconnected ${name}`);
    } catch (exc) {
      setMessage(parseMCPError(exc, locale));
    }
  };

  return (
    <div className="rounded-lg border border-border p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h4 className="text-sm font-semibold flex items-center gap-2">
            <Plug className="w-4 h-4" />
            {locale === "fa" ? "اتصال‌های MCP" : "MCP Connections"}
          </h4>
          <p className="text-xs text-muted-foreground">
            {locale === "fa"
              ? "این بخش فقط کنترل‌پلین است: انتخاب/override و مانیتورینگ MCP. انتخاب نهایی در runtime توسط Brain انجام می‌شود."
              : "Control plane only: pick/override and monitor MCP servers. Final runtime selection is made by Brain."}
          </p>
        </div>
        <button
          onClick={() => {
            catalog.refetch();
            status.refetch();
            tools.refetch();
          }}
          className="px-2 py-1 text-xs rounded border border-border hover:bg-accent transition-colors flex items-center gap-1"
        >
          <RefreshCw className="w-3 h-3" /> {locale === "fa" ? "بروزرسانی" : "Refresh"}
        </button>
      </div>

      <div className="space-y-2">
        <div className="text-xs text-muted-foreground">{locale === "fa" ? "MCPهای قابل انتخاب" : "Selectable MCP servers"}</div>
        {catalog.isLoading ? (
          <div className="text-xs text-muted-foreground">{locale === "fa" ? "در حال بارگذاری..." : "Loading catalog..."}</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {catalogServers.map((item) => (
              <button
                key={item.server_name}
                type="button"
                onClick={() => handleSelectPreset(item.server_name)}
                className={`text-left rounded border p-2 transition-colors ${
                  mode === "preset" && resolvedSelectedServer === item.server_name
                    ? "border-primary bg-primary/10"
                    : "border-border hover:bg-accent"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="text-sm font-mono">{item.server_name}</div>
                  <div className="text-[10px] text-muted-foreground uppercase">{item.source}</div>
                </div>
                <div className="text-[11px] text-muted-foreground">{item.description}</div>
                <div className="mt-1 text-[10px] text-muted-foreground">
                  {item.connected ? "connected" : "disconnected"} | {item.allowlisted ? "allowlisted" : "custom"} |{" "}
                  {item.available ? "ready" : "needs setup"}
                </div>
                <div className="mt-1 text-[10px] text-muted-foreground">
                  fit: {(item.domain_fit ?? []).join(", ") || "n/a"} | reliability:{" "}
                  {typeof item.reliability === "number" ? item.reliability.toFixed(2) : "n/a"} | latency:{" "}
                  {typeof item.latency_ms === "number" ? `${item.latency_ms}ms` : "n/a"}
                </div>
                <div className="mt-1 text-[10px] text-muted-foreground">
                  risk: {item.risk ?? "n/a"} | cost: {item.cost ?? "n/a"} | enabled: {item.enabled === false ? "no" : "yes"}
                </div>
              </button>
            ))}
            <button
              type="button"
              onClick={handleCustomMode}
              className={`text-left rounded border p-2 transition-colors ${
                mode === "custom" ? "border-primary bg-primary/10" : "border-border hover:bg-accent"
              }`}
            >
              <div className="text-sm font-medium">{locale === "fa" ? "MCP سفارشی" : "Custom MCP"}</div>
              <div className="text-[11px] text-muted-foreground">
                {locale === "fa" ? "افزودن سرور جدید با command/endpoint دلخواه" : "Add a new server using custom command/endpoint"}
              </div>
            </button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-2">
        <input
          value={serverName}
          onChange={(e) => setServerName(e.target.value)}
          placeholder={locale === "fa" ? "نام سرور" : "server name"}
          className="md:col-span-1 bg-secondary rounded-md px-3 py-2 text-sm border border-border focus:border-primary focus:outline-none"
        />
        <input
          value={commandText}
          onChange={(e) => setCommandText(e.target.value)}
          placeholder={locale === "fa" ? "دستور اجرا (اختیاری اگر endpoint وارد شود)" : "command (optional when endpoint is set)"}
          className="md:col-span-2 bg-secondary rounded-md px-3 py-2 text-sm border border-border focus:border-primary focus:outline-none"
        />
        <button
          onClick={handleConnect}
          disabled={connect.isPending}
          className="md:col-span-1 px-3 py-2 rounded-md text-sm bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
        >
          {connect.isPending ? (locale === "fa" ? "در حال اتصال..." : "Connecting...") : (locale === "fa" ? "اتصال" : "Connect")}
        </button>
      </div>

      <input
        value={endpointText}
        onChange={(e) => setEndpointText(e.target.value)}
        placeholder={locale === "fa" ? "endpoint اختیاری (مثال: stdio://node tools/cursor-mcp-server.js)" : "optional endpoint (e.g. stdio://node tools/cursor-mcp-server.js)"}
        className="w-full bg-secondary rounded-md px-3 py-2 text-sm border border-border focus:border-primary focus:outline-none"
      />

      <label className="flex items-center gap-2 text-xs text-muted-foreground">
        <input
          type="checkbox"
          checked={allowUnknownServer}
          onChange={(e) => setAllowUnknownServer(e.target.checked)}
          className="w-4 h-4 rounded border-border"
        />
        <span>
          {locale === "fa"
            ? "اتصال MCP خارج از allowlist را با مسئولیت کاربر مجاز کن"
            : "Allow connecting MCP servers outside allowlist (explicit user override)"}
        </span>
      </label>
      {requiresExplicitApproval && !allowUnknownServer && (
        <div className="text-[11px] text-amber-300">
          {locale === "fa"
            ? "این سرور در allowlist نیست و بدون تایید صریح متصل نمی‌شود."
            : "This server is not in allowlist and will be blocked without explicit override."}
        </div>
      )}

      {message && <div className="text-xs text-muted-foreground">{message}</div>}

      <div className="space-y-2">
        <div className="text-xs text-muted-foreground">
          {locale === "fa" ? "سرورهای متصل" : "Connected servers"}: {status.data?.connected_servers?.length ?? 0} | {locale === "fa" ? "ابزارها" : "Tools"}: {status.data?.tool_count ?? 0} | {locale === "fa" ? "وضعیت اتصال" : "Connection state"}: {connectionState}
        </div>
        {status.data?.diagnostics && status.data.diagnostics.status !== "connected" && (
          <div className="rounded border border-red-500/30 bg-red-500/10 p-2 text-[11px] text-red-200">
            <div className="font-semibold mb-1">
              {locale === "fa" ? "وضعیت MCP" : "MCP status"}: {status.data.diagnostics.last_error_code || "MCP_PORT_CLOSED"}
            </div>
            <div>{status.data.diagnostics.last_error_message || (locale === "fa" ? "سرور MCP متصل نیست." : "No MCP server connected.")}</div>
            <div className="mt-1">{status.data.diagnostics.retry_hint}</div>
            <div className="mt-1 text-red-100/80">Configured: {status.data.diagnostics.configured_endpoint || status.data.diagnostics.endpoint}</div>
            <div className="mt-1 text-red-100/80">Resolved: {status.data.diagnostics.resolved_endpoint || status.data.diagnostics.endpoint}</div>
            <div className="mt-1 font-mono">Start: {status.data.diagnostics.start_command_hint}</div>
            {status.data.diagnostics.last_mcp_tool_failure && (
              <div className="mt-2 border-t border-red-500/20 pt-2 text-red-100/90">
                Last tool failure: {status.data.diagnostics.last_mcp_tool_failure.tool_name} ({status.data.diagnostics.last_mcp_tool_failure.error_code})
              </div>
            )}
          </div>
        )}
        {(status.data?.connected_servers ?? []).length === 0 ? (
          <div className="text-xs text-muted-foreground">{locale === "fa" ? "هیچ سرور MCP متصل نیست." : "No MCP server connected."}</div>
        ) : (
          <div className="space-y-1">
            {(status.data?.connected_servers ?? []).map((name) => (
              <div key={name} className="flex items-center justify-between rounded border border-border px-2 py-1">
                <span className="text-sm font-mono">{name}</span>
                <button
                  onClick={() => handleDisconnect(name)}
                  disabled={disconnect.isPending}
                  className="text-xs px-2 py-0.5 rounded border border-red-500/30 text-red-400 hover:bg-red-500/10 transition-colors flex items-center gap-1"
                >
                  <Unplug className="w-3 h-3" /> {locale === "fa" ? "قطع اتصال" : "Disconnect"}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <details className="rounded border border-border p-2">
        <summary className="cursor-pointer text-sm font-medium">{locale === "fa" ? "ابزارهای کشف‌شده" : "Discovered tools"} ({tools.data?.count ?? 0})</summary>
        <div className="mt-2 space-y-1 max-h-40 overflow-auto">
          {(tools.data?.tools ?? []).map((tool) => (
            <div key={tool.name} className="text-xs font-mono text-muted-foreground">
              {tool.name}
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}
