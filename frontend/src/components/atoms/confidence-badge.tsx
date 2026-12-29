"use client";

import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";

function getLevel(confidence: number): { label: string; color: string; barColor: string } {
  if (confidence >= 0.7) return { label: "Reliable", color: "text-emerald-400", barColor: "bg-emerald-500" };
  if (confidence >= 0.4) return { label: "Caution", color: "text-amber-400", barColor: "bg-amber-500" };
  if (confidence >= 0.2) return { label: "Uncertain", color: "text-zinc-400", barColor: "bg-zinc-500" };
  return { label: "Disabled", color: "text-red-400", barColor: "bg-red-500" };
}

interface ConfidenceBadgeProps {
  confidence: number;
  showLabel?: boolean;
  showBar?: boolean;
  size?: "sm" | "md";
  className?: string;
}

export function ConfidenceBadge({
  confidence,
  showLabel = true,
  showBar = true,
  size = "sm",
  className,
}: ConfidenceBadgeProps) {
  const { t } = useI18n();
  const level = getLevel(confidence);
  const localized =
    level.label === "Reliable"
      ? t("confidence.reliable", "Reliable")
      : level.label === "Caution"
        ? t("confidence.caution", "Caution")
        : level.label === "Uncertain"
          ? t("confidence.uncertain", "Uncertain")
          : t("confidence.disabled", "Disabled");

  return (
    <div className={cn("flex items-center gap-2", className)}>
      {showBar && (
        <div className={cn("rounded-full bg-muted overflow-hidden", size === "sm" ? "w-16 h-1.5" : "w-24 h-2")}>
          <div
            className={cn("h-full rounded-full transition-all", level.barColor)}
            style={{ width: `${Math.round(confidence * 100)}%` }}
          />
        </div>
      )}
      {showLabel && (
        <span className={cn("font-mono font-medium", level.color, size === "sm" ? "text-[11px]" : "text-xs")}>
          {localized}
        </span>
      )}
    </div>
  );
}
