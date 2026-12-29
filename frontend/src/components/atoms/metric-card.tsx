"use client";

import { cn } from "@/lib/utils";
import { ArrowUp, ArrowDown } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface MetricCardProps {
  title: string;
  value: string | number;
  change?: { value: number; direction: "up" | "down" };
  icon?: LucideIcon;
  loading?: boolean;
  className?: string;
}

export function MetricCard({ title, value, change, icon: Icon, loading, className }: MetricCardProps) {
  const { t, formatNumber, formatPercent } = useI18n();

  if (loading) {
    return (
      <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
        <div className="h-3 w-20 bg-muted rounded animate-pulse mb-3" />
        <div className="h-7 w-16 bg-muted rounded animate-pulse mb-2" />
        <div className="h-3 w-24 bg-muted rounded animate-pulse" />
      </div>
    );
  }

  const renderValue =
    typeof value === "number"
      ? formatNumber(value)
      : typeof value === "string" && value.endsWith("%")
        ? (() => {
            const parsed = Number(value.slice(0, -1));
            return Number.isFinite(parsed) ? formatPercent(parsed) : value;
          })()
        : value;

  return (
    <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs text-muted-foreground font-medium">{title}</span>
        {Icon && <Icon className="w-4 h-4 text-muted-foreground" />}
      </div>
      <div className="text-2xl font-bold font-mono">{renderValue}</div>
      {change && (
        <div className={cn("flex items-center gap-1 text-xs mt-1", change.direction === "up" ? "text-emerald-400" : "text-red-400")}>
          {change.direction === "up" ? <ArrowUp className="w-3 h-3" /> : <ArrowDown className="w-3 h-3" />}
          <span>{formatPercent(Math.abs(change.value))}</span>
          <span className="text-muted-foreground">{t("common.from_last_period", "from last period")}</span>
        </div>
      )}
    </div>
  );
}
