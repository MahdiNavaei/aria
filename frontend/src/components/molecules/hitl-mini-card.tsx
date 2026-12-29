"use client";

import { cn } from "@/lib/utils";
import { ShieldAlert, Clock } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface HITLMiniCardProps {
  reason: string;
  riskLevel: "low" | "medium" | "high";
  timeout: number;
  className?: string;
  onClick?: () => void;
}

const riskColors = {
  low: "border-emerald-500/30",
  medium: "border-amber-500/30",
  high: "border-red-500/30",
};

export function HITLMiniCard({ reason, riskLevel, timeout, className, onClick }: HITLMiniCardProps) {
  const { t } = useI18n();
  const riskLabel = riskLevel === "high"
    ? t("hitl.risk_levels.high", "High")
    : riskLevel === "medium"
      ? t("hitl.risk_levels.medium", "Medium")
      : t("hitl.risk_levels.low", "Low");
  const reasonLabel = t(`hitl.reasons.${reason}`, reason.replace(/_/g, " "));

  return (
    <button
      onClick={onClick}
      className={cn(
        "w-full text-left rounded-lg border-2 p-3 transition-colors hover:bg-accent/50",
        riskColors[riskLevel],
        className
      )}
    >
      <div className="flex items-center gap-2 mb-1">
        <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
        <span className="text-sm font-medium capitalize">{reasonLabel}</span>
      </div>
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <Clock className="w-3 h-3" />
        <span>{t("hitl.timeout", "Timeout")}: {timeout}s</span>
        <span className="ml-auto text-[10px] uppercase font-bold">
          {riskLabel}
        </span>
      </div>
    </button>
  );
}
