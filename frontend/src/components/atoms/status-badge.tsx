"use client";

import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";

type Status = "idle" | "running" | "paused" | "completed" | "failed" | "blocked";
type Severity = "normal" | "warning" | "error" | "success";

const statusConfig: Record<Status, { label: string; defaultSeverity: Severity; pulse?: boolean }> = {
  idle: { label: "Idle", defaultSeverity: "normal" },
  running: { label: "Running", defaultSeverity: "normal", pulse: true },
  paused: { label: "Paused", defaultSeverity: "warning" },
  completed: { label: "Completed", defaultSeverity: "success" },
  failed: { label: "Failed", defaultSeverity: "error" },
  blocked: { label: "Waiting for approval", defaultSeverity: "warning" },
};

const severityColors: Record<Severity, string> = {
  normal: "bg-zinc-500/10 text-zinc-400 border-zinc-500/30",
  warning: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  error: "bg-red-500/10 text-red-400 border-red-500/30",
  success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
};

interface StatusBadgeProps {
  status: string;
  severity?: Severity;
  size?: "sm" | "md" | "lg";
  className?: string;
}

export function StatusBadge({ status, severity, size = "sm", className }: StatusBadgeProps) {
  const { locale } = useI18n();
  const config = statusConfig[status as Status] || statusConfig.idle;
  const effectiveSeverity = severity || config.defaultSeverity;
  const colorClass = severityColors[effectiveSeverity];
  const label =
    locale === "fa"
      ? status === "running"
        ? "در حال اجرا"
        : status === "paused"
          ? "متوقف"
          : status === "completed"
            ? "تکمیل"
            : status === "failed"
              ? "ناموفق"
              : status === "blocked"
                ? "نیازمند تصمیم"
                : "آماده"
      : config.label;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border font-mono font-medium",
        size === "sm" ? "px-2 py-0.5 text-[11px]" : size === "md" ? "px-2.5 py-1 text-xs" : "px-3 py-1.5 text-sm",
        colorClass,
        config.pulse && "animate-pulse-dot",
        className
      )}
      role="status"
      aria-label={locale === "fa" ? `وضعیت: ${label}` : `Status: ${label}`}
    >
      <span className={cn("w-1.5 h-1.5 rounded-full", config.pulse ? "bg-current" : "bg-current/60")} />
      {label}
    </span>
  );
}
