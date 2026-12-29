"use client";

import React, { useState, useRef, useEffect } from "react";
import { cn } from "@/lib/utils";
import { TimelineEvent } from "@/components/molecules/timeline-event";
import { Search } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface Event {
  id: string;
  timestamp: string;
  type: string;
  source: "brain" | "eye" | "hand" | "user" | "system";
  message: string;
}

const FILTERS = ["all", "brain", "eye", "hand", "user", "error"] as const;

interface ActivityLogProps {
  events: Event[];
  maxHeight?: string;
  autoScroll?: boolean;
  className?: string;
}

export function ActivityLog({ events, maxHeight = "400px", autoScroll = true, className }: ActivityLogProps) {
  const { t, locale } = useI18n();
  const [filter, setFilter] = useState<string>("all");
  const [search, setSearch] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  const filtered = events.filter((e) => {
    if (filter !== "all" && e.source !== filter) return false;
    if (search && !e.message.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  useEffect(() => {
    if (autoScroll && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [filtered.length, autoScroll]);

  return (
    <div className={cn("rounded-lg border border-border bg-card", className)}>
      {/* Header */}
      <div className="flex items-center gap-2 p-3 border-b border-border">
        <h3 className="text-sm font-semibold flex-1">{t("activity.title", "Activity Log")}</h3>
        <div className="flex items-center gap-1 bg-secondary rounded-md px-2 py-1">
          <Search className="w-3.5 h-3.5 text-muted-foreground" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("activity.search", "Search...")}
            className="bg-transparent text-xs w-24 focus:w-36 transition-all focus:outline-none"
          />
        </div>
      </div>

      {/* Filters */}
      <div className="flex gap-1 p-2 border-b border-border overflow-x-auto">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={cn(
              "px-2 py-0.5 rounded text-[11px] font-medium capitalize transition-colors",
              filter === f ? "bg-primary/10 text-primary" : "text-muted-foreground hover:text-foreground"
            )}
          >
            {locale === "fa"
              ? f === "all"
                ? "همه"
                : f === "brain"
                  ? "مغز"
                  : f === "eye"
                    ? "چشم"
                    : f === "hand"
                      ? "دست"
                      : f === "user"
                        ? "کاربر"
                        : "خطا"
              : f}
          </button>
        ))}
      </div>

      {/* Events */}
      <div ref={scrollRef} className="overflow-y-auto px-3" style={{ maxHeight }}>
        {filtered.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">{t("activity.empty", "No events yet")}</div>
        ) : (
          filtered.map((e) => (
            <TimelineEvent key={e.id} timestamp={e.timestamp} source={e.source} message={e.message} type={e.type} />
          ))
        )}
      </div>
    </div>
  );
}
