"use client";

import { useTheme } from "next-themes";
import { usePathname } from "next/navigation";
import { Sun, Moon, Globe, Wifi, WifiOff, ChevronRight, Menu, LogOut, UserRound } from "lucide-react";
import { useAgentStore } from "@/stores/agent-store";
import { useI18n } from "@/lib/i18n/client";
import { useLocalAuth } from "@/components/auth/api-auth-gate";

const pageNames: Record<string, { key: string; fallback: string }> = {
  "/": { key: "nav.dashboard", fallback: "Dashboard" },
  "/tasks": { key: "nav.tasks", fallback: "Task View" },
  "/hitl": { key: "nav.hitl", fallback: "HITL Center" },
  "/jobs": { key: "nav.jobs", fallback: "Jobs" },
  "/analytics": { key: "nav.analytics", fallback: "Analytics" },
  "/artifacts": { key: "nav.artifacts", fallback: "Artifacts" },
  "/inspector": { key: "nav.inspector", fallback: "Inspector" },
  "/settings": { key: "nav.settings", fallback: "Settings" },
};

export function TopBar({ navigationOpen, onToggleNavigation }: { navigationOpen: boolean; onToggleNavigation: () => void }) {
  const { theme, setTheme } = useTheme();
  const connectionState = useAgentStore((s) => s.connectionState);
  const wsResolvedUrl = useAgentStore((s) => s.wsResolvedUrl);
  const wsLastError = useAgentStore((s) => s.wsLastError);
  const pathname = usePathname();
  const { locale, toggleLocale, t } = useI18n();
  const auth = useLocalAuth();
  const signOutLabel = locale === "fa" ? "خروج از حساب" : "Sign out";
  const signedInLabel = locale === "fa" ? "حساب فعال" : "Signed in as";

  const page = pageNames[pathname];
  const currentPage = page ? t(page.key, page.fallback) : "ARIA";
  const connectionText =
    connectionState === "connected"
      ? t("common.connected", "Connected")
      : t(`common.${connectionState}`, connectionState);
  const connectionTooltip = [
    connectionText,
    wsResolvedUrl ? `WS: ${wsResolvedUrl}` : "",
    wsLastError ? `Error: ${wsLastError}` : "",
  ]
    .filter(Boolean)
    .join(" | ");
  const nextLocale = locale === "en" ? "FA" : "EN";

  return (
    <header className="min-h-12 shrink-0 border-b border-border bg-card flex items-center justify-between gap-2 px-2 sm:px-4">
      {/* Left: Breadcrumb */}
      <div className="flex min-w-0 items-center gap-1.5 text-sm">
        <button type="button" className="shrink-0 rounded-md p-2 hover:bg-accent md:hidden"
          aria-controls="aria-navigation" aria-expanded={navigationOpen} onClick={onToggleNavigation}
          aria-label={locale === "fa" ? "باز کردن ناوبری" : "Open navigation"}>
          <Menu className="h-5 w-5" />
        </button>
        <span className="font-semibold text-foreground">ARIA</span>
        <ChevronRight className="shrink-0 w-3.5 h-3.5 text-muted-foreground rtl:rotate-180" />
        <span className="truncate text-muted-foreground">{currentPage}</span>
      </div>

      {/* Right: Actions */}
      <div className="flex shrink-0 items-center gap-1 sm:gap-2">
        {/* Connection Status */}
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground" title={connectionTooltip}>
          {connectionState === "connected" ? (
            <>
              <Wifi className="w-3.5 h-3.5 text-emerald-500" />
              <span className="hidden sm:inline">{connectionText}</span>
            </>
          ) : (
            <>
              <WifiOff className="w-3.5 h-3.5 text-red-500" />
              <span className="hidden sm:inline">{connectionText}</span>
            </>
          )}
        </div>

        {/* Kbd hint */}
        <kbd className="hidden md:inline-flex items-center gap-1 text-[10px] text-muted-foreground/50 bg-secondary px-1.5 py-0.5 rounded font-mono border border-border">
          Ctrl+K
        </kbd>

        {/* Theme Toggle */}
        <button
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="p-2 rounded-md text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          aria-label={locale === "fa" ? "تغییر تم" : "Toggle theme"}
        >
          <Sun className="hidden dark:block w-4 h-4" />
          <Moon className="block dark:hidden w-4 h-4" />
        </button>

        {/* Language Toggle */}
        <button
          type="button"
          onClick={toggleLocale}
          title={locale === "en" ? "Switch to Persian" : "Switch to English"}
          className="p-2 rounded-md text-muted-foreground hover:bg-accent hover:text-foreground transition-colors flex items-center gap-1"
          aria-label={locale === "fa" ? "تغییر زبان" : "Toggle language"}
        >
          <Globe className="w-4 h-4" />
          <span className="text-[10px] font-semibold hidden sm:inline">{nextLocale}</span>
        </button>
        {auth && (
          <div className="flex min-w-0 items-center gap-1 border-s border-border ps-1 sm:gap-2 sm:ps-2">
            <span className="hidden max-w-32 items-center gap-1.5 text-xs text-muted-foreground lg:flex" title={`${signedInLabel} ${auth.principal}`}>
              <UserRound className="h-4 w-4 shrink-0" aria-hidden="true" />
              <bdi className="truncate">{auth.principal}</bdi>
            </span>
            <button type="button" onClick={auth.signOut}
              aria-label={`${signOutLabel} (${auth.principal})`}
              title={`${signedInLabel} ${auth.principal} · ${signOutLabel}`}
              className="flex shrink-0 items-center gap-1 rounded-md p-2 text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring">
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span className="hidden text-xs font-medium xl:inline">{signOutLabel}</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
