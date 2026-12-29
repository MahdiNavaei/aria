"use client";

import { cn } from "@/lib/utils";
import { WifiOff, AlertTriangle, RefreshCw } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

type BannerType = "offline" | "model_down" | "partial_failure" | "crash_recovery";

const bannerConfig: Record<BannerType, {
  icon: React.ElementType;
  title: string;
  description: string;
  color: string;
  action?: string;
}> = {
  offline: {
    icon: WifiOff,
    title: "Connection Lost",
    description: "Unable to reach the server. Actions are queued and will be sent when reconnected.",
    color: "border-red-500/30 bg-red-500/5 text-red-400",
    action: "Reconnect",
  },
  model_down: {
    icon: AlertTriangle,
    title: "Model Unavailable",
    description: "The LLM model is not responding. Some features may be limited.",
    color: "border-amber-500/30 bg-amber-500/5 text-amber-400",
  },
  partial_failure: {
    icon: AlertTriangle,
    title: "Partial Failure",
    description: "Some operations completed but others failed. Progress has been preserved.",
    color: "border-amber-500/30 bg-amber-500/5 text-amber-400",
  },
  crash_recovery: {
    icon: RefreshCw,
    title: "Recovered from Crash",
    description: "ARIA recovered from an unexpected interruption. Your previous task state has been restored.",
    color: "border-blue-500/30 bg-blue-500/5 text-blue-400",
    action: "Dismiss",
  },
};

interface DegradedBannerProps {
  type: BannerType;
  onAction?: () => void;
  onDismiss?: () => void;
  className?: string;
}

export function DegradedBanner({ type, onAction, onDismiss, className }: DegradedBannerProps) {
  const { locale } = useI18n();
  const config = bannerConfig[type];
  const Icon = config.icon;

  return (
    <div className={cn("rounded-lg border-2 p-4 flex items-start gap-3", config.color, className)}>
      <Icon className="w-5 h-5 shrink-0 mt-0.5" />
      <div className="flex-1 min-w-0">
        <h4 className="text-sm font-semibold">{config.title}</h4>
        <p className="text-xs opacity-80 mt-0.5">{config.description}</p>
      </div>
      <div className="flex gap-2 shrink-0">
        {config.action && onAction && (
          <button
            onClick={onAction}
            className="text-xs font-medium px-2 py-1 rounded bg-white/10 hover:bg-white/20 transition-colors"
          >
            {config.action}
          </button>
        )}
        {onDismiss && (
          <button
            onClick={onDismiss}
            className="text-xs opacity-60 hover:opacity-100 transition-opacity"
          >
            {locale === "fa" ? "بستن" : "Dismiss"}
          </button>
        )}
      </div>
    </div>
  );
}
