"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { useWhyNotTrace } from "@/hooks/use-inspector";
import { Search, AlertCircle, Lightbulb, Shield, Loader2, SearchX } from "lucide-react";
import { cn } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";

const constraintColors: Record<string, string> = {
  PRECONDITION: "text-amber-400 bg-amber-500/10",
  SAFETY: "text-red-400 bg-red-500/10",
  TRUST: "text-blue-400 bg-blue-500/10",
  TIMEOUT: "text-zinc-400 bg-zinc-500/10",
  UI_UNKNOWN: "text-violet-400 bg-violet-500/10",
};

export default function InspectorPage() {
  const { t, locale } = useI18n();
  const [traceId, setTraceId] = useState<string>("");
  const [activeTraceId, setActiveTraceId] = useState<string | null>(null);
  const { data: explanations, isLoading, error } = useWhyNotTrace(activeTraceId);

  const handleSearch = () => {
    if (traceId.trim()) {
      setActiveTraceId(traceId.trim());
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold">{t("inspector.title", "Why NOT? Inspector")}</h1>
          <p className="text-sm text-muted-foreground">
            {t("inspector.subtitle", "Understanding what ARIA chose not to do and why")}
          </p>
        </div>

        {/* Info banner */}
        <div className="rounded-lg border border-blue-500/20 bg-blue-500/5 p-4 flex items-start gap-3">
          <Lightbulb className="w-5 h-5 text-blue-400 shrink-0 mt-0.5" />
          <p className="text-sm">
            {t(
              "inspector.info",
              "This page shows actions ARIA considered but decided not to execute. This transparency helps build trust in the system's decision-making."
            )}
          </p>
        </div>

        {/* Trace ID Search */}
        <div className="flex gap-2">
          <div className="flex items-center gap-2 bg-secondary rounded-md px-3 py-2 flex-1 border border-border focus-within:border-primary transition-colors">
            <Search className="w-4 h-4 text-muted-foreground shrink-0" />
            <input
              type="text"
              value={traceId}
              onChange={(e) => setTraceId(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder={t("inspector.trace_placeholder", "Enter a trace ID to inspect...")}
              className="bg-transparent text-sm flex-1 focus:outline-none font-mono"
            />
          </div>
          <button
            onClick={handleSearch}
            disabled={!traceId.trim()}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-40 transition-colors"
          >
            {t("inspector.inspect", "Inspect")}
          </button>
        </div>

        {/* Results */}
        {isLoading && (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-6 text-center">
            <AlertCircle className="w-8 h-8 mx-auto mb-2 text-red-400" />
            <p className="text-sm text-red-400">{locale === "fa" ? "بارگذاری داده‌های بازرسی ناموفق بود" : "Failed to load inspection data"}</p>
            <p className="text-xs text-muted-foreground mt-1">{locale === "fa" ? "درستی trace ID و اجرای API را بررسی کنید" : "Check if the trace ID is correct and the API is running"}</p>
          </div>
        )}

        {!activeTraceId && !isLoading && (
          <div className="text-center py-16">
            <SearchX className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
            <h3 className="font-medium text-lg mb-1">{locale === "fa" ? "ترِیسی انتخاب نشده" : "No trace selected"}</h3>
            <p className="text-sm text-muted-foreground">{locale === "fa" ? "برای دیدن دلیل عدم اجرا، trace ID را وارد کنید" : "Enter a trace ID above to see why actions were not executed"}</p>
          </div>
        )}

        {explanations && Array.isArray(explanations) && explanations.length === 0 && (
          <div className="text-center py-16">
            <Lightbulb className="w-12 h-12 mx-auto mb-4 text-emerald-400/30" />
            <h3 className="font-medium text-lg mb-1">{locale === "fa" ? "موردی یافت نشد" : "All clear"}</h3>
            <p className="text-sm text-muted-foreground">{locale === "fa" ? "اکشن بلاک‌شده‌ای برای این trace یافت نشد" : "No blocked actions found for this trace"}</p>
          </div>
        )}

        {explanations && Array.isArray(explanations) && explanations.length > 0 && (
          <div className="space-y-3">
            {explanations.map((exp, i) => (
              <div key={i} className="rounded-lg border border-border bg-card p-4">
                <div className="flex items-center gap-3 mb-2">
                  <div className="w-2 h-2 rounded-full bg-zinc-400" />
                  <code className="text-sm font-mono font-medium">{exp.action}</code>
                  <span className="text-[10px] text-muted-foreground border border-border rounded px-1.5 py-0.5">
                    {exp.status}
                  </span>
                </div>
                <div className="ml-5 space-y-2">
                  {exp.reasons?.map((r: { type: string; description: string; constraint?: string }, ri: number) => (
                    <div key={ri}>
                      <div className="flex items-start gap-2">
                        <AlertCircle className="w-3.5 h-3.5 text-muted-foreground mt-0.5 shrink-0" />
                        <span className="text-sm">{r.description}</span>
                      </div>
                      {r.constraint && (
                        <div className="flex items-center gap-2 mt-1 ml-5">
                          <Shield className="w-3.5 h-3.5 text-muted-foreground shrink-0" />
                          <span className={cn("text-[10px] px-1.5 py-0.5 rounded font-medium", constraintColors[r.constraint] || "text-zinc-400 bg-zinc-500/10")}>
                            {r.constraint}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                  {exp.suggestion && (
                    <div className="flex items-start gap-2">
                      <Lightbulb className="w-3.5 h-3.5 text-blue-400 mt-0.5 shrink-0" />
                      <span className="text-sm text-blue-400">{exp.suggestion}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
