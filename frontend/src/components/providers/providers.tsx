"use client";

import { ThemeProvider } from "next-themes";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React, { useState } from "react";
import { WebSocketProvider } from "./websocket-provider";
import { LocaleProvider } from "./locale-provider";
import { CommandPalette } from "@/components/organisms/command-palette";
import { ShortcutsHelpDialog } from "@/components/organisms/shortcuts-help-dialog";
import { OnboardingProvider } from "@/components/onboarding/onboarding-provider";
import { useKeyboardShortcuts } from "@/hooks/use-keyboard-shortcuts";
import { ApiAuthGate } from "@/components/auth/api-auth-gate";
import { WorkspaceAccessGate } from "@/components/auth/workspace-access-gate";

function KeyboardShortcutsInit() {
  useKeyboardShortcuts();
  return null;
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 5000,
            retry: 2,
            retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 30000),
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider attribute="class" defaultTheme="dark" enableSystem>
        <LocaleProvider>
          <ApiAuthGate>
            <WebSocketProvider>
              <OnboardingProvider>
                <KeyboardShortcutsInit />
                <CommandPalette />
                <ShortcutsHelpDialog />
                <WorkspaceAccessGate>{children}</WorkspaceAccessGate>
              </OnboardingProvider>
            </WebSocketProvider>
          </ApiAuthGate>
        </LocaleProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
