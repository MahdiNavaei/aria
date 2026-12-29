"use client";

import { cn } from "@/lib/utils";
import { Check, Circle, Loader2, X } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface PlanStep {
  name: string;
  status: "pending" | "running" | "completed" | "failed";
}

interface PlanStepsProps {
  steps: PlanStep[];
  className?: string;
}

const icons: Record<string, React.ReactNode> = {
  pending: <Circle className="w-4 h-4 text-muted-foreground/40" />,
  running: <Loader2 className="w-4 h-4 text-primary animate-spin" />,
  completed: <Check className="w-4 h-4 text-emerald-400" />,
  failed: <X className="w-4 h-4 text-red-400" />,
};

export function PlanSteps({ steps, className }: PlanStepsProps) {
  const { t, formatNumber } = useI18n();

  if (steps.length === 0) {
    return (
      <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
        <h3 className="text-sm font-semibold mb-3">{t("task.plan_steps", "Plan Steps")}</h3>
        <p className="text-sm text-muted-foreground text-center py-4">{t("task.no_plan", "No plan available")}</p>
      </div>
    );
  }

  const completedCount = steps.filter((s) => s.status === "completed").length;
  const progress = Math.round((completedCount / steps.length) * 100);

  return (
    <div className={cn("rounded-lg border border-border bg-card p-4", className)}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold">{t("task.plan_steps", "Plan Steps")}</h3>
        <span className="text-xs text-muted-foreground font-mono">
          {formatNumber(completedCount)}/{formatNumber(steps.length)}
        </span>
      </div>

      {/* Progress bar */}
      <div className="w-full h-1 rounded-full bg-muted mb-3 overflow-hidden">
        <div className="h-full bg-primary rounded-full transition-all" style={{ width: `${progress}%` }} />
      </div>

      {/* Steps */}
      <div className="space-y-1">
        {steps.map((step, i) => (
          <div
            key={i}
            className={cn(
              "flex items-center gap-2.5 py-1.5 px-2 rounded text-sm",
              step.status === "running" && "bg-primary/5",
              step.status === "completed" && "text-muted-foreground"
            )}
          >
            {icons[step.status]}
            <span className="flex-1 truncate">{step.name}</span>
            <span className="text-[10px] text-muted-foreground/50">{formatNumber(i + 1)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
