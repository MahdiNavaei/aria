"use client";

import { useEffect } from "react";
import { connectWebSocket, disconnectWebSocket } from "@/lib/websocket/connection-manager";

/**
 * WebSocket Provider - auto-connects on mount, disconnects on unmount.
 * Place this in the root layout to ensure WebSocket is always active.
 */
export function WebSocketProvider({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    // Connect on mount
    connectWebSocket();

    // Disconnect on unmount
    return () => {
      disconnectWebSocket();
    };
  }, []);

  return <>{children}</>;
}
