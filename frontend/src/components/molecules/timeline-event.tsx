"use client";

import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";

const sourceColors: Record<string, string> = {
  brain: "bg-violet-500",
  eye: "bg-cyan-500",
  hand: "bg-amber-500",
  user: "bg-emerald-500",
  system: "bg-zinc-500",
};

interface TimelineEventProps {
  timestamp: string;
  source: string;
  message: string;
  type?: string;
}

export function TimelineEvent({ timestamp, source, message, type }: TimelineEventProps) {
  const { locale } = useI18n();
  const time = new Date(timestamp).toLocaleTimeString(locale === "fa" ? "fa-IR" : "en-US", {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return (
    <div className="flex items-start gap-3 py-1.5 group">
      <div className="flex flex-col items-center pt-1">
        <div className={cn("w-2 h-2 rounded-full shrink-0", sourceColors[source] || "bg-zinc-500")} />
        <div className="w-px h-full bg-border" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 text-[11px]">
          <span className="text-muted-foreground font-mono">{time}</span>
          <span className="text-muted-foreground/60 uppercase tracking-wider">[{source}]</span>
          {type && <span className="text-muted-foreground/40">{type}</span>}
        </div>
        <p className="text-sm text-foreground/90 truncate">{message}</p>
      </div>
    </div>
  );
}
