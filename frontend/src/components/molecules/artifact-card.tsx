"use client";

import { cn } from "@/lib/utils";
import { ConfidenceBadge } from "@/components/atoms/confidence-badge";
import { Boxes, ArrowUpCircle, RotateCcw } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface ArtifactCardProps {
  type: "skill" | "policy" | "rule";
  name: string;
  confidence: number;
  modelSource?: string;
  tier: "stable" | "experimental";
  lastValidated?: string;
  onPromote?: () => void;
  onRollback?: () => void;
  className?: string;
}

export function ArtifactCard({
  type, name, confidence, modelSource, tier, lastValidated, onPromote, onRollback, className,
}: ArtifactCardProps) {
  const isQuarantined = confidence < 0.2;
  const { t } = useI18n();

  const typeLabel = type === "skill"
    ? t("artifacts.type.skill", "Skill")
    : type === "policy"
      ? t("artifacts.type.policy", "Policy")
      : t("artifacts.type.rule", "Rule");

  const tierLabel = tier === "stable"
    ? t("artifacts.tier.stable", "Stable")
    : t("artifacts.tier.experimental", "Experimental");

  return (
    <div className={cn(
      "rounded-lg border bg-card p-4",
      isQuarantined ? "border-red-500/40 opacity-60" : "border-border",
      className
    )}>
      <div className="flex items-center gap-2 mb-2">
        <Boxes className="w-4 h-4 text-muted-foreground" />
        <span className="font-semibold text-sm">{name}</span>
        <span className={cn(
          "text-[10px] px-1.5 py-0.5 rounded font-medium",
          tier === "stable" ? "bg-emerald-500/10 text-emerald-400" : "bg-amber-500/10 text-amber-400"
        )}>
          {tierLabel}
        </span>
      </div>
      <div className="text-xs text-muted-foreground mb-2">
        {t("common.type", "Type")}: {typeLabel} {modelSource && `· ${t("common.model", "Model")}: ${modelSource}`}
      </div>
      <ConfidenceBadge confidence={confidence} showBar showLabel size="sm" className="mb-2" />
      {lastValidated && (
        <div className="text-[11px] text-muted-foreground/60 mb-3">
          {t("common.updated", "Updated")}: {lastValidated}
        </div>
      )}
      {(onPromote || onRollback) && !isQuarantined && (
        <div className="flex gap-2">
          {onPromote && (
            <button onClick={onPromote} className="flex items-center gap-1 text-xs text-primary hover:text-primary/80 transition-colors">
              <ArrowUpCircle className="w-3.5 h-3.5" /> {t("artifacts.promote", "Promote")}
            </button>
          )}
          {onRollback && (
            <button onClick={onRollback} className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors">
              <RotateCcw className="w-3.5 h-3.5" /> {t("artifacts.rollback", "Rollback")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
