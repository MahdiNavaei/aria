"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Play,
  ShieldAlert,
  Briefcase,
  BarChart3,
  Boxes,
  Search,
  Settings,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";

import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";
import { useAgentStore } from "@/stores/agent-store";

type NavItem = {
  labelKey: string;
  fallback: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  group: "MAIN" | "WORKSPACE" | "SYSTEM";
};

const navItems: NavItem[] = [
  { labelKey: "nav.dashboard", fallback: "Dashboard", href: "/", icon: LayoutDashboard, group: "MAIN" },
  { labelKey: "nav.tasks", fallback: "Task View", href: "/tasks", icon: Play, group: "MAIN" },
  { labelKey: "nav.hitl", fallback: "HITL Center", href: "/hitl", icon: ShieldAlert, group: "MAIN" },
  { labelKey: "nav.jobs", fallback: "Jobs", href: "/jobs", icon: Briefcase, group: "WORKSPACE" },
  { labelKey: "nav.analytics", fallback: "Analytics", href: "/analytics", icon: BarChart3, group: "WORKSPACE" },
  { labelKey: "nav.artifacts", fallback: "Artifacts", href: "/artifacts", icon: Boxes, group: "WORKSPACE" },
  { labelKey: "nav.inspector", fallback: "Inspector", href: "/inspector", icon: Search, group: "WORKSPACE" },
  { labelKey: "nav.settings", fallback: "Settings", href: "/settings", icon: Settings, group: "SYSTEM" },
];

const groups: Array<"MAIN" | "WORKSPACE" | "SYSTEM"> = ["MAIN", "WORKSPACE", "SYSTEM"];

export function SidebarNavContent({
  collapsed,
  onNavigate,
  showFooter = true,
  onToggleCollapsed,
}: {
  collapsed: boolean;
  onNavigate?: () => void;
  showFooter?: boolean;
  onToggleCollapsed?: () => void;
}) {
  const pathname = usePathname();
  const { locale, t } = useI18n();
  const hitlCount = useAgentStore((s) => s.hitlRequests.length);

  const groupLabels: Record<string, string> = {
    MAIN: locale === "fa" ? "اصلی" : "MAIN",
    WORKSPACE: locale === "fa" ? "فضای کار" : "WORKSPACE",
    SYSTEM: locale === "fa" ? "سیستم" : "SYSTEM",
  };

  return (
    <>
      <nav className="flex-1 py-2 overflow-y-auto">
        {groups.map((group) => (
          <div key={group} className="mb-2">
            {!collapsed && (
              <div className="px-4 py-1 text-[10px] font-medium text-muted-foreground uppercase tracking-wider">
                {groupLabels[group] || group}
              </div>
            )}
            {navItems
              .filter((item) => item.group === group)
              .map((item) => {
                const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
                const Icon = item.icon;
                const showBadge = item.href === "/hitl" && hitlCount > 0;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={onNavigate}
                    className={cn(
                      "flex items-center gap-3 mx-2 px-3 py-2 rounded-md text-sm transition-colors relative",
                      isActive
                        ? "bg-primary/10 text-primary border-l-2 border-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground",
                    )}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    {!collapsed && <span>{t(item.labelKey, item.fallback)}</span>}
                    {showBadge && (
                      <span className="absolute -top-0.5 -right-1 min-w-[18px] h-[18px] flex items-center justify-center rounded-full bg-amber-500 text-[10px] font-bold text-white px-1">
                        {hitlCount}
                      </span>
                    )}
                  </Link>
                );
              })}
          </div>
        ))}
      </nav>

      {showFooter && (
        <div className="border-t border-border p-2">
          <button
            onClick={onToggleCollapsed}
            className="flex items-center justify-center w-full p-2 rounded-md text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
            disabled={!onToggleCollapsed}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>
      )}
    </>
  );
}
