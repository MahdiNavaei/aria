"use client";

import { createContext, useContext, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useI18n } from "@/lib/i18n/client";
import { Globe, ShieldCheck } from "lucide-react";
import { useAgentStore } from "@/stores/agent-store";
import { useChatStore } from "@/stores/chat-store";
import { resetWebSocketIdentity } from "@/lib/websocket/connection-manager";
import { apiGet, ApiError, setApiToken } from "@/lib/api/client";

type PrincipalResponse = { user_id: string; is_admin?: boolean };
type LocalAuth = { principal: string; isAdmin: boolean; signOut: () => void };
const LocalAuthContext = createContext<LocalAuth | null>(null);

export function useLocalAuth() {
  return useContext(LocalAuthContext);
}

export function ApiAuthGate({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const { locale, toggleLocale } = useI18n();
  const fa = locale === "fa";
  const label = (en: string, persian: string) => fa ? persian : en;
  const [token, setToken] = useState("");
  const [principal, setPrincipal] = useState<string | null>(null);
  const [isAdmin, setIsAdmin] = useState(false);
  const [error, setError] = useState<"rejected" | "unavailable" | "">("");
  const [checking, setChecking] = useState(false);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecking(true);
    setError("");
    setApiToken(token);
    try {
      const response = await apiGet<PrincipalResponse>("/api/auth/me");
      setPrincipal(response.user_id);
      setIsAdmin(response.is_admin === true);
      setToken("");
    } catch (cause) {
      setApiToken("");
      setError(
        cause instanceof ApiError && cause.status === 401
          ? "rejected"
          : "unavailable"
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
    setIsAdmin(false);
  }

  if (!principal) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-xl items-center px-5 py-10">
        <section className="w-full rounded-2xl border border-border bg-card p-6 shadow-xl sm:p-8">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-primary">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
              {label("Local access", "دسترسی محلی")}
            </div>
            <button type="button" onClick={toggleLocale} aria-label={label("Switch to Persian", "تغییر زبان به انگلیسی")} className="flex items-center gap-1 rounded-md border border-border px-2 py-1.5 text-xs text-muted-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring">
              <Globe className="h-4 w-4" aria-hidden="true" /> {fa ? "EN" : "FA"}
            </button>
          </div>
          <h1 className="mt-4 text-2xl font-semibold text-foreground">{label("Connect to ARIA", "اتصال به آریا")}</h1>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            {label("Enter an API key configured by the local ARIA administrator. The key stays in memory for this tab and is not saved in browser storage.", "کلید API تنظیم‌شده توسط مدیر محلی آریا را وارد کنید. کلید فقط در حافظه این زبانه می‌ماند و در مرورگر ذخیره نمی‌شود.")}
          </p>
          <form className="mt-6 space-y-4" onSubmit={signIn}>
            <label className="block text-sm font-medium text-foreground" htmlFor="aria-api-key">
              {label("API key", "کلید API")}
            </label>
            <input
              id="aria-api-key"
              type="password"
              dir="ltr"
              autoComplete="off"
              required
              value={token}
              onChange={(event) => setToken(event.target.value)}
              className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
              aria-describedby={error ? "aria-auth-error" : undefined}
            />
            {error ? (
              <p id="aria-auth-error" role="alert" className="text-sm text-destructive">
                {error === "rejected"
                  ? label("That API key was rejected. Check the local ARIA_API_AUTH_TOKENS setup.", "کلید API پذیرفته نشد. تنظیمات محلی ARIA_API_AUTH_TOKENS را بررسی کنید.")
                  : label("ARIA could not verify the key. Check that the local API is running.", "آریا نتوانست کلید را بررسی کند. از اجرای API محلی مطمئن شوید.")}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={checking || token.trim().length < 32}
              className="w-full rounded-lg bg-primary px-4 py-2.5 font-medium text-primary-foreground disabled:cursor-not-allowed disabled:opacity-50"
            >
              {checking ? label("Checking key…", "در حال بررسی…") : label("Connect", "اتصال")}
            </button>
          </form>
          <details className="mt-6 border-t border-border pt-4 text-xs leading-relaxed text-muted-foreground">
            <summary className="cursor-pointer font-medium text-foreground">{label("Administrator setup", "راهنمای تنظیمات مدیر")}</summary>
            <p className="mt-2">{label("Configure", "تنظیم کنید:")} <code dir="ltr" className="mx-1 break-all rounded bg-muted px-1">ARIA_API_AUTH_TOKENS</code> {label("in your local", "در فایل محلی")} <code dir="ltr" className="mx-1 rounded bg-muted px-1">.env</code>{label(", restart the API, and follow the Local API authentication guide. Never paste a real key into screenshots or shared files.", "؛ API را دوباره راه‌اندازی کنید و راهنمای احراز هویت محلی را بخوانید. کلید واقعی را در تصویر یا فایل مشترک قرار ندهید.")}</p>
          </details>
        </section>
      </main>
    );
  }

  return (
    <LocalAuthContext.Provider value={{ principal, isAdmin, signOut }}>
      {children}
    </LocalAuthContext.Provider>
  );
}
