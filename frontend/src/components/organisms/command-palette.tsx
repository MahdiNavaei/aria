"use client";

import React, { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  LayoutDashboard, Play, ShieldAlert, Briefcase, BarChart3,
  Boxes, Search, Settings, Sun, Moon, Globe,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useTheme } from "next-themes";
import { useI18n } from "@/lib/i18n/client";
import { useLocalAuth } from "@/components/auth/api-auth-gate";
import { canViewWorkspaceRoute } from "@/lib/auth/access-policy";

interface CommandItem {
  id: string;
  label: string;
  icon: React.ReactNode;
  action: () => void;
  group: string;
  keywords?: string;
}

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const router = useRouter();
  const { theme, setTheme } = useTheme();
  const { locale, toggleLocale } = useI18n();
  const isAdmin = useLocalAuth()?.isAdmin === true;

  const items: CommandItem[] = [
    { id: "dashboard", label: "Go to Dashboard", icon: <LayoutDashboard className="w-4 h-4" />, action: () => router.push("/"), group: "Navigation", keywords: "home main" },
    { id: "tasks", label: "Go to Task View", icon: <Play className="w-4 h-4" />, action: () => router.push("/tasks"), group: "Navigation", keywords: "task run execute" },
    { id: "hitl", label: "Go to HITL Center", icon: <ShieldAlert className="w-4 h-4" />, action: () => router.push("/hitl"), group: "Navigation", keywords: "human decision" },
    { id: "jobs", label: "Go to Jobs", icon: <Briefcase className="w-4 h-4" />, action: () => router.push("/jobs"), group: "Navigation", keywords: "job apply work" },
    { id: "analytics", label: "Go to Analytics", icon: <BarChart3 className="w-4 h-4" />, action: () => router.push("/analytics"), group: "Navigation", keywords: "chart metrics stats" },
    { id: "artifacts", label: "Go to Artifacts", icon: <Boxes className="w-4 h-4" />, action: () => router.push("/artifacts"), group: "Navigation", keywords: "skill policy learn" },
    { id: "inspector", label: "Go to Inspector", icon: <Search className="w-4 h-4" />, action: () => router.push("/inspector"), group: "Navigation", keywords: "why not explain" },
    { id: "settings", label: "Go to Settings", icon: <Settings className="w-4 h-4" />, action: () => router.push("/settings"), group: "Navigation", keywords: "config preference" },
    { id: "theme-toggle", label: `Switch to ${theme === "dark" ? "Light" : "Dark"} Mode`, icon: theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />, action: () => setTheme(theme === "dark" ? "light" : "dark"), group: "Actions", keywords: "theme dark light mode" },
    {
      id: "lang-toggle",
      label: `Switch to ${locale === "en" ? "Persian" : "English"}`,
      icon: <Globe className="w-4 h-4" />,
      action: () => toggleLocale(),
      group: "Actions",
      keywords: "language persian farsi english",
    },
  ];

  const accessible = items.filter((item) => canViewWorkspaceRoute(`/${item.id}`, isAdmin));
  const filtered = query
    ? accessible.filter((i) => {
        const q = query.toLowerCase();
        return i.label.toLowerCase().includes(q) || (i.keywords || "").includes(q);
      })
    : accessible;

  const groups = Array.from(new Set(filtered.map((i) => i.group)));

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setOpen((o) => !o);
        setQuery("");
      }
      if (e.key === "Escape") setOpen(false);
    },
    []
  );

  useEffect(() => {
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  const handleSelect = (item: CommandItem) => {
    item.action();
    setOpen(false);
    setQuery("");
  };

  const handleQueryChange = (value: string) => {
    setQuery(value);
    setSelectedIndex(0);
  };

  const handleInternalKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setSelectedIndex((i) => Math.min(i + 1, filtered.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSelectedIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && filtered[selectedIndex]) {
      handleSelect(filtered[selectedIndex]);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[800] flex items-start justify-center pt-[20vh]" onClick={() => setOpen(false)}>
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
      <div
        className="relative w-full max-w-lg bg-card border border-border rounded-xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Search Input */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-border">
          <Search className="w-4 h-4 text-muted-foreground shrink-0" />
          <input
            type="text"
            value={query}
            onChange={(e) => handleQueryChange(e.target.value)}
            onKeyDown={handleInternalKeyDown}
            placeholder="Type a command or search..."
            className="flex-1 bg-transparent text-sm focus:outline-none placeholder:text-muted-foreground/50"
            autoFocus
          />
          <kbd className="text-[10px] text-muted-foreground bg-secondary px-1.5 py-0.5 rounded font-mono">ESC</kbd>
        </div>

        {/* Results */}
        <div className="max-h-80 overflow-y-auto py-2">
          {filtered.length === 0 ? (
            <div className="px-4 py-8 text-center text-sm text-muted-foreground">No results found</div>
          ) : (
            groups.map((group) => (
              <div key={group}>
                <div className="px-4 py-1 text-[10px] font-medium text-muted-foreground uppercase tracking-wider">
                  {group}
                </div>
                {filtered
                  .filter((i) => i.group === group)
                  .map((item) => {
                    const flatIdx = filtered.indexOf(item);
                    return (
                      <button
                        key={item.id}
                        onClick={() => handleSelect(item)}
                        className={cn(
                          "w-full flex items-center gap-3 px-4 py-2 text-sm transition-colors",
                          flatIdx === selectedIndex
                            ? "bg-primary/10 text-primary"
                            : "text-foreground hover:bg-accent"
                        )}
                      >
                        <span className="text-muted-foreground">{item.icon}</span>
                        <span>{item.label}</span>
                      </button>
                    );
                  })}
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center gap-4 px-4 py-2 border-t border-border text-[10px] text-muted-foreground">
          <span><kbd className="bg-secondary px-1 rounded font-mono">↑↓</kbd> Navigate</span>
          <span><kbd className="bg-secondary px-1 rounded font-mono">↵</kbd> Select</span>
          <span><kbd className="bg-secondary px-1 rounded font-mono">Esc</kbd> Close</span>
        </div>
      </div>
    </div>
  );
}
