"use client";

import { useEffect, useState } from "react";
import { Sidebar } from "./sidebar";
import { TopBar } from "./top-bar";
import { ConnectionBar } from "./connection-bar";
import { HitlBanner } from "@/components/organisms/hitl-banner";

interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [navigationOpen, setNavigationOpen] = useState(false);
  useEffect(() => {
    if (!navigationOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setNavigationOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigationOpen]);
  return (
    <div className="flex h-dvh bg-background">
      {navigationOpen && (
        <button type="button" aria-label="Close navigation" onClick={() => setNavigationOpen(false)}
          className="fixed inset-0 z-30 bg-black/50 md:hidden" />
      )}
      <Sidebar mobileOpen={navigationOpen} onClose={() => setNavigationOpen(false)} />
      <div className="min-w-0 flex-1 flex flex-col overflow-hidden">
        <TopBar navigationOpen={navigationOpen} onToggleNavigation={() => setNavigationOpen((open) => !open)} />
        <HitlBanner />
        <main className="flex-1 overflow-y-auto overflow-x-hidden p-3 sm:p-6">
          <div className="max-w-[1280px] mx-auto">
            {children}
          </div>
        </main>
        <ConnectionBar />
      </div>
    </div>
  );
}
