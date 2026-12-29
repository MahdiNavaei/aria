"use client";

import { Sidebar } from "./sidebar";
import { TopBar } from "./top-bar";
import { ConnectionBar } from "./connection-bar";
import { HitlBanner } from "@/components/organisms/hitl-banner";

interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="flex h-screen bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <HitlBanner />
        <main className="flex-1 overflow-y-auto p-6">
          <div className="max-w-[1280px] mx-auto">
            {children}
          </div>
        </main>
        <ConnectionBar />
      </div>
    </div>
  );
}
