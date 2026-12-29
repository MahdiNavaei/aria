"use client";

import Image from "next/image";
import { cn } from "@/lib/utils";
import { Globe, Shield } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface VisionPanelProps {
  screenshot: string | null;
  currentUrl?: string;
  className?: string;
}

export function VisionPanel({ screenshot, currentUrl, className }: VisionPanelProps) {
  const { t } = useI18n();
  const screenshotSrc = screenshot
    ? screenshot.startsWith("data:")
      ? screenshot
      : `data:image/png;base64,${screenshot}`
    : null;

  return (
    <div className={cn("rounded-lg border border-border bg-card overflow-hidden", className)}>
      {/* URL Bar */}
      <div className="flex items-center gap-2 p-2 border-b border-border bg-secondary/50">
        <Shield className="w-3.5 h-3.5 text-emerald-400" />
        <span className="text-xs text-muted-foreground font-mono truncate flex-1">
          {currentUrl || t("task.no_page_loaded", "No page loaded")}
        </span>
      </div>

      {/* Screenshot */}
      <div className="aspect-video bg-black/20 flex items-center justify-center">
        {screenshotSrc ? (
          <Image
            src={screenshotSrc}
            alt="Live browser view"
            width={1280}
            height={720}
            unoptimized
            className="w-full h-full object-contain"
          />
        ) : (
          <div className="text-center text-muted-foreground">
            <Globe className="w-10 h-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">{t("task.no_browser_view", "No browser view available")}</p>
            <p className="text-xs text-muted-foreground/60">{t("task.start_for_live", "Start a task to see live updates")}</p>
          </div>
        )}
      </div>
    </div>
  );
}
