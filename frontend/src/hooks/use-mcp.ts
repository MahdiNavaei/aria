import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api/client";

export type MCPConnectionState = "connected" | "disconnected" | "degraded" | "blocked";

export type MCPStatus = {
  schema_version?: string;
  status?: string;
  connection_state?: MCPConnectionState;
  diagnostics?: {
    status: string;
    connection_state?: MCPConnectionState;
    last_check_timestamp: string;
    last_error_code: string | null;
    last_error_message: string | null;
    endpoint: string;
    resolved_endpoint?: string;
    configured_endpoint?: string;
    transport?: string;
    retry_hint: string;
    start_command_hint: string;
    last_mcp_tool_failure?: {
      tool_name: string;
      error_code: string;
      timestamp: string;
      hint?: string;
    } | null;
  };
  connected_servers: string[];
  tools: string[];
  tool_count: number;
};

export type MCPToolsResponse = {
  schema_version?: string;
  connection_state?: MCPConnectionState;
  tools: { name: string; schema: Record<string, unknown> | null }[];
  count: number;
};

export type MCPCatalogEntry = {
  server_name: string;
  label: string;
  description: string;
  default_command: string[] | null;
  default_endpoint: string | null;
  source: string;
  available: boolean;
  missing_reason: string | null;
  allowlisted: boolean;
  authorized: boolean;
  connected: boolean;
  requires_explicit_approval: boolean;
  domain_fit?: string[];
  reliability?: number;
  latency_ms?: number;
  risk?: "low" | "medium" | "high" | string;
  cost?: "low" | "medium" | "high" | string;
  tags?: string[];
  allowed_tenants?: string[];
  enabled?: boolean;
};

export type MCPCatalogResponse = {
  schema_version?: string;
  servers: MCPCatalogEntry[];
  allowlisted_servers: string[];
  authorized_servers: string[];
  connected_servers: string[];
  custom_server_supported: boolean;
};

export type MCPConnectPayload = {
  server_name: string;
  command?: string[];
  endpoint?: string;
  allow_unknown_server?: boolean;
};

export function resolveMCPConnectionState(status?: MCPStatus): MCPConnectionState {
  const explicit = status?.connection_state || status?.diagnostics?.connection_state;
  if (explicit) return explicit;
  const normalizedStatus = `${status?.status || status?.diagnostics?.status || ""}`.trim().toLowerCase();
  const errorCode = `${status?.diagnostics?.last_error_code || ""}`.trim().toLowerCase();
  if (normalizedStatus === "connected") {
    return status?.diagnostics?.last_mcp_tool_failure ? "degraded" : "connected";
  }
  if (normalizedStatus === "degraded") return "degraded";
  if (errorCode.startsWith("blocked_") || errorCode === "permission_denied") return "blocked";
  return "disconnected";
}

export function useMCPCatalog() {
  return useQuery({
    queryKey: ["mcp", "catalog"],
    queryFn: () => apiGet<MCPCatalogResponse>("/api/mcp/catalog"),
    refetchInterval: 15_000,
  });
}

export function useMCPStatus() {
  return useQuery({
    queryKey: ["mcp", "status"],
    queryFn: () => apiGet<MCPStatus>("/api/mcp/status"),
    refetchInterval: 10_000,
  });
}

export function useMCPTools() {
  return useQuery({
    queryKey: ["mcp", "tools"],
    queryFn: () => apiGet<MCPToolsResponse>("/api/mcp/tools"),
    refetchInterval: 10_000,
  });
}

export function useMCPConnect() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: MCPConnectPayload) => apiPost("/api/mcp/connect", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["mcp", "catalog"] });
      queryClient.invalidateQueries({ queryKey: ["mcp", "status"] });
      queryClient.invalidateQueries({ queryKey: ["mcp", "tools"] });
    },
  });
}

export function useMCPDisconnect() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (serverName: string) => apiPost(`/api/mcp/disconnect/${encodeURIComponent(serverName)}`, {}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["mcp", "catalog"] });
      queryClient.invalidateQueries({ queryKey: ["mcp", "status"] });
      queryClient.invalidateQueries({ queryKey: ["mcp", "tools"] });
    },
  });
}
