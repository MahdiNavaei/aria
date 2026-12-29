"use client";

import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAgentStore } from "@/stores/agent-store";
import { useChatStore } from "@/stores/chat-store";
import { resetWebSocketIdentity } from "@/lib/websocket/connection-manager";
import { apiGet, ApiError, setApiToken } from "@/lib/api/client";

type PrincipalResponse = { user_id: string };

export function ApiAuthGate({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState("");
  const [principal, setPrincipal] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecking(true);
    setError("");
    setApiToken(token);
    try {
      const response = await apiGet<PrincipalResponse>("/api/auth/me");
      setPrincipal(response.user_id);
      setToken("");
    } catch (cause) {
      setApiToken("");
      setError(
        cause instanceof ApiError && cause.status === 401
          ? "That API key was rejected. Check the local ARIA_API_AUTH_TOKENS setup."
          : "ARIA could not verify the key. Check that the local API is running."
      );
    } finally {
      setChecking(false);
    }
  }

  function signOut() {
    resetWebSocketIdentity();
    queryClient.clear();
    useAgentStore.getState().reset();
    useAgentStore.getState().setSessionId("");
    useChatStore.getState().clear();
    setApiToken("");
    setPrincipal(null);
  }

  if (!principal) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-xl items-center px-5 py-10">
        <section className="w-full rounded-2xl border border-border bg-card p-6 shadow-xl sm:p-8">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">
            Local access
          </p>
          <h1 className="mt-3 text-2xl font-semibold text-foreground">Connect to ARIA</h1>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Enter an API key configured by the local ARIA administrator. The key stays in memory
            for this tab and is not saved in browser storage. If you manage this instance, add
            <code className="mx-1 rounded bg-muted px-1">ARIA_API_AUTH_TOKENS</code> to your local
            <code className="mx-1 rounded bg-muted px-1">.env</code>, restart the API, and follow
            the Local API authentication guide. Never paste a real key into screenshots or shared files.
          </p>
          <form className="mt-6 space-y-4" onSubmit={signIn}>
            <label className="block text-sm font-medium text-foreground" htmlFor="aria-api-key">
              API key
            </label>
            <input
              id="aria-api-key"
              type="password"
              autoComplete="off"
              required
              value={token}
              onChange={(event) => setToken(event.target.value)}
              className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
              aria-describedby={error ? "aria-auth-error" : undefined}
            />
            {error ? (
              <p id="aria-auth-error" role="alert" className="text-sm text-destructive">
                {error}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={checking || token.trim().length < 32}
              className="w-full rounded-lg bg-primary px-4 py-2.5 font-medium text-primary-foreground disabled:cursor-not-allowed disabled:opacity-50"
            >
              {checking ? "Checking key…" : "Connect"}
            </button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <>
      <div className="fixed right-3 top-3 z-[100] flex items-center gap-2 rounded-full border border-border bg-background/95 px-3 py-1.5 text-xs text-muted-foreground shadow-sm">
        <span>Signed in as {principal}</span>
        <button
          type="button"
          onClick={signOut}
          className="font-semibold text-foreground underline underline-offset-2"
        >
          Sign out
        </button>
      </div>
      {children}
    </>
  );
}
