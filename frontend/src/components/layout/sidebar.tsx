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

const navItems = [
  { labelKey: "nav.dashboard", fallback: "Dashboard", href: "/", icon: LayoutDashboard, group: "MAIN" },
  { labelKey: "nav.tasks", fallback: "Task View", href: "/tasks", icon: Play, group: "MAIN" },
  { labelKey: "nav.hitl", fallback: "HITL Center", href: "/hitl", icon: ShieldAlert, group: "MAIN" },
  { labelKey: "nav.jobs", fallback: "Jobs", href: "/jobs", icon: Briefcase, group: "WORKSPACE" },
  { labelKey: "nav.analytics", fallback: "Analytics", href: "/analytics", icon: BarChart3, group: "WORKSPACE" },
  { labelKey: "nav.artifacts", fallback: "Artifacts", href: "/artifacts", icon: Boxes, group: "WORKSPACE" },
  { labelKey: "nav.inspector", fallback: "Inspector", href: "/inspector", icon: Search, group: "WORKSPACE" },
  { labelKey: "nav.settings", fallback: "Settings", href: "/settings", icon: Settings, group: "SYSTEM" },
];

export function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = React.useState(false);
  const { locale, t } = useI18n();
  const hitlCount = useAgentStore((s) => s.hitlRequests.length);

  const groups = ["MAIN", "WORKSPACE", "SYSTEM"];
  const groupLabels: Record<string, string> = {
    MAIN: locale === "fa" ? "اصلی" : "MAIN",
    WORKSPACE: locale === "fa" ? "فضای کار" : "WORKSPACE",
    SYSTEM: locale === "fa" ? "سیستم" : "SYSTEM",
  };

  return (
    <aside
      className={cn(
        "flex flex-col border-r border-border bg-card transition-all duration-200",
        collapsed ? "w-[60px]" : "w-[280px]"
      )}
    >
      {/* Logo */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-border">
        <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground font-bold text-sm">
          A
        </div>
        {!collapsed && (
          <div>
            <div className="font-semibold text-sm">ARIA</div>
            <div className="text-[10px] text-muted-foreground">v0.1.0</div>
          </div>
        )}
      </div>

      {/* Navigation */}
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
                const isActive =
                  pathname === item.href ||
                  (item.href !== "/" && pathname.startsWith(item.href));
                const Icon = item.icon;
                const showBadge = item.href === "/hitl" && hitlCount > 0;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "flex items-center gap-3 mx-2 px-3 py-2 rounded-md text-sm transition-colors relative",
                      isActive
                        ? "bg-primary/10 text-primary border-l-2 border-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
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

      {/* Footer */}
      <div className="border-t border-border p-2">
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="flex items-center justify-center w-full p-2 rounded-md text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          {collapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <ChevronLeft className="w-4 h-4" />
          )}
        </button>
      </div>
    </aside>
  );
}
