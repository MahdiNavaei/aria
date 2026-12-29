"use client";

import React, { useMemo } from "react";
import { Brain, CheckCircle2, Hand, ShieldAlert, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";

type ProcessPhase = "idle" | "connecting" | "planning" | "executing" | "waiting_approval" | "completed" | "failed";

type StepConfig = {
  id: ProcessPhase;
  labelKey: string;
  labelFallback: string;
  icon: React.ComponentType<{ className?: string }>;
};

const STEPS: StepConfig[] = [
  { id: "planning", labelKey: "phase.planning", labelFallback: "Planning", icon: Brain },
  { id: "executing", labelKey: "phase.executing", labelFallback: "Acting", icon: Hand },
  { id: "waiting_approval", labelKey: "phase.waiting_approval", labelFallback: "HITL", icon: ShieldAlert },
  { id: "completed", labelKey: "phase.completed", labelFallback: "Done", icon: CheckCircle2 },
];

const PHASE_INDEX: Record<ProcessPhase, number> = {
  idle: -1,
  connecting: 0,
  planning: 0,
  executing: 1,
  waiting_approval: 2,
  completed: 3,
  failed: 3,
};

export function PhaseStepper({ phase }: { phase: ProcessPhase }) {
  const { t } = useI18n();
  const currentIndex = PHASE_INDEX[phase];

  const accentClass = useMemo(() => {
    if (phase === "failed") return "bg-red-500 border-red-500 text-red-400";
    if (phase === "completed") return "bg-emerald-500 border-emerald-500 text-emerald-400";
    return "bg-primary border-primary text-primary";
  }, [phase]);

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        {phase === "failed" ? <XCircle className="h-4 w-4 text-red-400" /> : null}
        <span className="text-xs font-medium text-muted-foreground">{t("phase.progress", "Execution Progress")}</span>
      </div>
      <div className="grid grid-cols-4 gap-2">
        {STEPS.map((step, index) => {
          const Icon = step.icon;
          const isActive = index === currentIndex;
          const isComplete = index < currentIndex || (phase === "completed" && index === currentIndex);
          return (
            <div key={step.id} className="space-y-1">
              <div
                key={isActive ? `${step.id}-${phase}` : step.id}
                className={cn(
                  "h-1.5 rounded-full border transition-all duration-300",
                  isActive || isComplete ? accentClass : "border-border bg-muted",
                  isActive && "animate-pulse",
                )}
              />
              <div className="flex items-center gap-1.5 text-[11px]">
                <Icon
                  className={cn(
                    "h-3.5 w-3.5",
                    isActive ? (phase === "failed" ? "text-red-400" : "text-primary") : isComplete ? "text-emerald-400" : "text-muted-foreground/60",
                  )}
                />
                <span
                  className={cn(
                    "truncate",
                    isActive ? "text-foreground" : "text-muted-foreground",
                  )}
                >
                  {t(step.labelKey, step.labelFallback)}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
