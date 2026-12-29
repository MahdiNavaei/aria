"use client";

import { useEffect, useMemo, useState } from "react";
import { useAgentStore } from "@/stores/agent-store";
import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";
import { Brain, CheckCircle2, CircleDot, Hand, Loader2, ShieldAlert, XCircle } from "lucide-react";
import { PhaseStepper } from "@/components/organisms/phase-stepper";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import Link from "next/link";

type ProcessPhase = "idle" | "planning" | "executing" | "waiting_approval" | "completed" | "failed";

function badgeClass(phase: string): string {
  if (phase === "failed") return "bg-red-500/10 text-red-400 border-red-500/30";
  if (phase === "waiting_approval") return "bg-amber-500/10 text-amber-300 border-amber-500/30";
  if (phase === "completed") return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
  if (phase === "idle") return "bg-muted/50 text-muted-foreground border-border";
  return "bg-primary/10 text-primary border-primary/30";
}

const phaseIconMap = {
  idle: CircleDot,
  connecting: Loader2,
  planning: Brain,
  executing: Hand,
  waiting_approval: ShieldAlert,
  completed: CheckCircle2,
  failed: XCircle,
} as const;

const phaseTooltipMap = {
  idle: { key: "phase.hint.idle", fallback: "Ready. No task running." },
  connecting: { key: "phase.hint.connecting", fallback: "Connecting to backend services and stream." },
  planning: { key: "phase.hint.planning", fallback: "Agent is planning the next steps." },
  executing: { key: "phase.hint.executing", fallback: "Agent is executing tools and actions." },
  waiting_approval: { key: "phase.hint.waiting_approval", fallback: "Waiting for your approval to continue." },
  completed: { key: "phase.hint.completed", fallback: "Task completed successfully." },
  failed: { key: "phase.hint.failed", fallback: "Task failed. Inspect and retry with changes." },
} as const;

export function ProcessStatusPanel({ className }: { className?: string }) {
  const { t } = useI18n();
  const {
    currentStepIndex,
    hitlRequests,
    planSteps,
    events,
    taskStatus,
  } = useAgentStore();
  const [nowTs, setNowTs] = useState<number>(() => Date.now());

  const processPhase: ProcessPhase = useMemo(() => {
    if (taskStatus === "completed") return "completed";
    if (taskStatus === "failed") return "failed";
    if (taskStatus === "idle") return "idle";
    if (hitlRequests.length > 0) return "waiting_approval";
    if (taskStatus === "blocked" || taskStatus === "paused") return "waiting_approval";
    if (planSteps.length === 0 || currentStepIndex <= 0) return "planning";
    return "executing";
  }, [currentStepIndex, hitlRequests.length, planSteps.length, taskStatus]);

  const processStepTotal = planSteps.length;
  const processStepIndex = processStepTotal > 0 ? Math.min(currentStepIndex + 1, processStepTotal) : 0;
  const processLabel = useMemo(() => {
    if (processPhase === "waiting_approval") return t("phase.waiting_approval", "Waiting approval");
    if (processPhase === "planning") return t("phase.planning", "Planning");
    if (processPhase === "executing") return t("phase.executing", "Acting");
    if (processPhase === "completed") return t("phase.completed", "Done");
    if (processPhase === "failed") return t("phase.failed", "Failed");
    return t("phase.idle", "Idle");
  }, [processPhase, t]);

  const progress = useMemo(() => {
    if (processStepTotal <= 0) return 0;
    return Math.max(0, Math.min(100, Math.round((processStepIndex / processStepTotal) * 100)));
  }, [processStepIndex, processStepTotal]);

  const recent = useMemo(
    () => events.slice(-4).reverse(),
    [events],
  );

  const latestEvent = useMemo(() => (events.length ? events[events.length - 1] : null), [events]);
  const lastActivityAt = latestEvent ? new Date(latestEvent.timestamp).getTime() : 0;
  const isAlivePulse = taskStatus === "running" && (processPhase === "planning" || processPhase === "executing");
  const isStaleWhileRunning = taskStatus === "running" && lastActivityAt > 0 && nowTs - lastActivityAt > 5000;
  const summary = latestEvent?.message || processLabel;
  const summaryAnimKey = latestEvent?.id || `${processPhase}-${processStepIndex}-${summary}`;

  useEffect(() => {
    const timer = window.setInterval(() => setNowTs(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const Icon = phaseIconMap[processPhase] || phaseIconMap.idle;
  const phaseHint = phaseTooltipMap[processPhase] || phaseTooltipMap.idle;

  return (
    <section className={cn("rounded-lg border border-border bg-card px-4 py-3 space-y-3", className)}>
      <PhaseStepper phase={processPhase} />

      <div className="rounded-md border border-border/70 bg-secondary/20 px-3 py-2">
        <p className="text-xs text-muted-foreground">{t("process.now", "Now")}</p>
        <p key={summaryAnimKey} className="text-sm animate-in fade-in slide-in-from-bottom-1 duration-300">
          {summary}
        </p>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <span className={cn("inline-flex items-center gap-1.5 text-xs px-2 py-0.5 rounded border font-medium uppercase tracking-wide", badgeClass(processPhase))}>
                  <Icon className="h-3.5 w-3.5" />
                  {processPhase.replace("_", " ")}
                </span>
              </TooltipTrigger>
              <TooltipContent>{t(phaseHint.key, phaseHint.fallback)}</TooltipContent>
            </Tooltip>
          </TooltipProvider>
          {isAlivePulse ? <span className="h-2.5 w-2.5 rounded-full bg-emerald-400 animate-pulse" /> : null}
          <span className="text-sm font-medium">{processLabel}</span>
        </div>
        <span className="text-xs text-muted-foreground">{taskStatus}</span>
      </div>

      {processStepTotal > 0 && (
        <div className="space-y-1">
          <div className="text-xs text-muted-foreground">
            {t("process.step_progress", "Step {current} / {total}", {
              current: Math.max(processStepIndex, 0),
              total: processStepTotal,
            })}
          </div>
          <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden">
            <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      <div className="space-y-1">
        {isStaleWhileRunning ? (
          <div className="space-y-1 py-1">
            <Skeleton className="h-3 w-2/3" />
            <Skeleton className="h-3 w-1/2" />
          </div>
        ) : recent.length === 0 ? (
          <p className="text-xs text-muted-foreground">{t("process.no_activity", "No activity yet")}</p>
        ) : (
          recent.map((item) => (
            <div key={item.id} className="flex items-center gap-2 text-xs text-muted-foreground">
              <p className="truncate flex-1">{item.message}</p>
              {item.traceId ? (
                <>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-6 px-1.5 text-[10px]"
                    onClick={() => {
                      void navigator.clipboard.writeText(item.traceId || "");
                    }}
                  >
                    {t("common.copy_trace", "Copy trace")}
                  </Button>
                  <Button asChild type="button" variant="link" size="sm" className="h-6 px-0 text-[10px]">
                    <Link href={`/inspector?trace=${encodeURIComponent(item.traceId)}`}>{t("common.inspect", "Inspect")}</Link>
                  </Button>
                </>
              ) : null}
            </div>
          ))
        )}
      </div>
    </section>
  );
}
