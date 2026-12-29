"use client";

import React from "react";
import { cn } from "@/lib/utils";
import { TrendingDown, TrendingUp, Info, Eye, HelpCircle, Zap, Crown } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api/client";
import { useI18n } from "@/lib/i18n/client";

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

type TrustLevel = "OBSERVE" | "ASSIST" | "ACT" | "DELEGATE";

interface CapabilityTrust {
  capability: string;
  level: TrustLevel;
  score: number; // 0-100
  trend: "rising" | "falling" | "stable";
  lastChange?: string;
  reason?: string;
}

/* ------------------------------------------------------------------ */
/* Constants                                                           */
/* ------------------------------------------------------------------ */

const TRUST_LEVELS: Record<TrustLevel, {
  label: string;
  description: string;
  color: string;
  bgColor: string;
  icon: React.ReactNode;
}> = {
  OBSERVE: {
    label: "Observe",
    description: "Agent only watches, never acts",
    color: "text-red-400",
    bgColor: "bg-red-500/10 border-red-500/20",
    icon: <Eye className="w-3.5 h-3.5" />,
  },
  ASSIST: {
    label: "Assist",
    description: "Agent suggests, user decides",
    color: "text-blue-400",
    bgColor: "bg-blue-500/10 border-blue-500/20",
    icon: <HelpCircle className="w-3.5 h-3.5" />,
  },
  ACT: {
    label: "Act",
    description: "Agent executes reversible actions",
    color: "text-amber-400",
    bgColor: "bg-amber-500/10 border-amber-500/20",
    icon: <Zap className="w-3.5 h-3.5" />,
  },
  DELEGATE: {
    label: "Delegate",
    description: "Full autonomy (high confidence)",
    color: "text-emerald-400",
    bgColor: "bg-emerald-500/10 border-emerald-500/20",
    icon: <Crown className="w-3.5 h-3.5" />,
  },
};

// Fetch real trust data from backend
function useTrustData(locale: "en" | "fa"): CapabilityTrust[] {
  const defaultCapabilities: CapabilityTrust[] = locale === "fa"
    ? [
      { capability: "ناوبری وب", level: "ACT", score: 72, trend: "rising", lastChange: "2h ago", reason: "۳ ناوبری موفق اخیر" },
      { capability: "پر کردن فرم", level: "ASSIST", score: 55, trend: "stable", lastChange: "1d ago", reason: "حالت بازبینی دستی فعال است" },
      { capability: "ارسال درخواست شغلی", level: "OBSERVE", score: 25, trend: "falling", lastChange: "30m ago", reason: "آخرین تلاش ناموفق بود - نیاز به HITL" },
      { capability: "ورود داده", level: "DELEGATE", score: 92, trend: "rising", lastChange: "3h ago", reason: "۱۵ موفقیت پیاپی" },
      { capability: "ورود/احراز هویت", level: "OBSERVE", score: 10, trend: "stable", reason: "همیشه نیازمند نظارت انسانی است" },
      { capability: "آپلود فایل", level: "ASSIST", score: 48, trend: "falling", lastChange: "5h ago", reason: "نرخ خطا افزایش یافته است" },
    ]
    : [
      { capability: "Web Navigation", level: "ACT", score: 72, trend: "rising", lastChange: "2h ago", reason: "3 successful navigations" },
      { capability: "Form Filling", level: "ASSIST", score: 55, trend: "stable", lastChange: "1d ago", reason: "Manual review mode" },
      { capability: "Job Application Submit", level: "OBSERVE", score: 25, trend: "falling", lastChange: "30m ago", reason: "Last attempt failed - HITL intervention" },
      { capability: "Data Entry", level: "DELEGATE", score: 92, trend: "rising", lastChange: "3h ago", reason: "15 consecutive successes" },
      { capability: "Login / Authentication", level: "OBSERVE", score: 10, trend: "stable", reason: "Always requires human supervision" },
      { capability: "File Upload", level: "ASSIST", score: 48, trend: "falling", lastChange: "5h ago", reason: "Error rate increased" },
    ];

  const { data } = useQuery({
    queryKey: ["trust", "calibration", locale],
    queryFn: async (): Promise<CapabilityTrust[]> => {
      const [health, dashboard, failures] = await Promise.all([
        apiGet<{
          api?: string;
          kafka?: string;
          qdrant?: string;
          ollama?: string;
          llm_brain?: string;
          llm_eye?: string;
          llm_coder?: string;
          llm_adaptive_routing?: string;
          qlora_background_worker?: string;
        }>("/api/metrics/health"),
        apiGet<{ success_rate?: number; hitl_rate?: number; tasks_today?: number }>("/api/metrics/"),
        apiGet<{ health_score?: number; total_failures?: number }>("/api/failures/analysis?hours=168"),
      ]);

      const healthyCount = [
        health.api,
        health.kafka,
        health.qdrant,
        health.ollama,
      ].filter((v) => v === "healthy" || v === "registered").length;

      const modelReadyCount = [
        health.llm_brain,
        health.llm_eye,
        health.llm_coder,
      ].filter((v) => v === "healthy" || v === "registered").length;

      const successRate = dashboard.success_rate ?? 0;
      const failureHealth = Math.round((failures.health_score ?? 1) * 100);
      const hitlRate = dashboard.hitl_rate ?? 0;

      const toLevel = (score: number): TrustLevel => {
        if (score >= 85) return "DELEGATE";
        if (score >= 65) return "ACT";
        if (score >= 40) return "ASSIST";
        return "OBSERVE";
      };

      const routingEnabled = health.llm_adaptive_routing === "enabled";
      const qloraEnabled = health.qlora_background_worker === "enabled";

      return [
        {
          capability: locale === "fa" ? "زیرساخت هسته" : "Core Infrastructure",
          score: Math.min(100, Math.round((healthyCount / 4) * 100)),
          level: toLevel(Math.round((healthyCount / 4) * 100)),
          trend: "stable",
          reason: locale === "fa"
            ? `${healthyCount}/4 سرویس سالم`
            : `${healthyCount}/4 services healthy`,
        },
        {
          capability: locale === "fa" ? "اجرای مدل‌ها" : "Model Runtime",
          score: Math.min(100, Math.round((modelReadyCount / 3) * 100)),
          level: toLevel(Math.round((modelReadyCount / 3) * 100)),
          trend: "stable",
          reason: locale === "fa"
            ? `${modelReadyCount}/3 مدل آماده`
            : `${modelReadyCount}/3 models ready`,
        },
        {
          capability: locale === "fa" ? "اجرای خودکار" : "Autonomous Execution",
          score: Math.round(Math.max(0, Math.min(100, successRate - hitlRate * 0.3))),
          level: toLevel(Math.round(Math.max(0, Math.min(100, successRate - hitlRate * 0.3)))),
          trend: "stable",
          reason: locale === "fa"
            ? `موفقیت ${successRate.toFixed(1)}٪، HITL ${hitlRate.toFixed(1)}٪`
            : `Success ${successRate.toFixed(1)}%, HITL ${hitlRate.toFixed(1)}%`,
        },
        {
          capability: locale === "fa" ? "تاب‌آوری در خطا" : "Failure Resilience",
          score: failureHealth,
          level: toLevel(failureHealth),
          trend: "stable",
          reason: locale === "fa"
            ? `${failures.total_failures ?? 0} خطا (۷ روز)`
            : `${failures.total_failures ?? 0} failures (7d)`,
        },
        {
          capability: locale === "fa" ? "مسیردهی تطبیقی" : "Adaptive Routing",
          score: routingEnabled ? 85 : 35,
          level: routingEnabled ? "ACT" : "ASSIST",
          trend: "stable",
          reason: routingEnabled
            ? (locale === "fa" ? "در بک‌اند فعال است" : "Enabled in backend")
            : (locale === "fa" ? "در بک‌اند غیرفعال است" : "Disabled in backend"),
        },
        {
          capability: locale === "fa" ? "یادگیری پس‌زمینه" : "Background Learning",
          score: qloraEnabled ? 80 : 30,
          level: qloraEnabled ? "ACT" : "OBSERVE",
          trend: "stable",
          reason: qloraEnabled
            ? (locale === "fa" ? "ورکر QLoRA فعال است" : "QLoRA worker enabled")
            : (locale === "fa" ? "ورکر QLoRA غیرفعال است" : "QLoRA worker disabled"),
        },
      ];
    },
    refetchInterval: 30000,
  });
  if (Array.isArray(data) && data.length > 0) {
    return data;
  }
  return defaultCapabilities;
}

/* ------------------------------------------------------------------ */
/* Sub-components                                                      */
/* ------------------------------------------------------------------ */

function TrustBar({ score }: { score: number }) {
  const color =
    score >= 75 ? "bg-emerald-500" :
    score >= 50 ? "bg-amber-500" :
    score >= 25 ? "bg-blue-500" :
    "bg-red-500";

  return (
    <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden">
      <div
        className={cn("h-full rounded-full transition-all", color)}
        style={{ width: `${score}%` }}
      />
    </div>
  );
}

function TrendIcon({ trend }: { trend: string }) {
  if (trend === "rising") return <TrendingUp className="w-3 h-3 text-emerald-400" />;
  if (trend === "falling") return <TrendingDown className="w-3 h-3 text-red-400" />;
  return <span className="w-3 h-3 text-muted-foreground text-center">—</span>;
}

/* ------------------------------------------------------------------ */
/* Main Component                                                      */
/* ------------------------------------------------------------------ */

interface TrustCalibrationPanelProps {
  className?: string;
}

export function TrustCalibrationPanel({ className }: TrustCalibrationPanelProps) {
  const { locale, formatRelativeTime } = useI18n();
  const capabilities = useTrustData(locale);
  const trustLevelLabels: Record<TrustLevel, string> = locale === "fa"
    ? {
      OBSERVE: "مشاهده",
      ASSIST: "کمک",
      ACT: "اقدام",
      DELEGATE: "واگذاری",
    }
    : {
      OBSERVE: "Observe",
      ASSIST: "Assist",
      ACT: "Act",
      DELEGATE: "Delegate",
    };

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold">{locale === "fa" ? "کالیبراسیون اعتماد" : "Trust Calibration"}</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            {locale === "fa"
              ? "سطح اعتماد به ازای هر قابلیت. مدیریت‌شده توسط سیستم بر اساس عملکرد."
              : "Per-capability trust levels. Managed by the system based on performance."}
          </p>
        </div>
        <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
          <Info className="w-3 h-3" />
          <span>{locale === "fa" ? "فقط خواندنی — اعتماد توسط سیستم مدیریت می‌شود" : "Read-only — Trust is system-managed"}</span>
        </div>
      </div>

      {/* Trust Level Legend */}
      <div className="flex items-center gap-3 text-[10px]">
        {(["OBSERVE", "ASSIST", "ACT", "DELEGATE"] as TrustLevel[]).map((level) => {
          const cfg = TRUST_LEVELS[level];
          return (
            <div key={level} className={cn("flex items-center gap-1 px-2 py-0.5 rounded border", cfg.bgColor)}>
              {cfg.icon}
              <span className={cfg.color}>{trustLevelLabels[level]}</span>
            </div>
          );
        })}
      </div>

      {/* Capability List */}
      <div className="space-y-2">
        {capabilities.map((cap) => {
          const cfg = TRUST_LEVELS[cap.level];
          return (
            <div key={cap.capability} className="rounded-lg border border-border bg-card p-3">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">{cap.capability}</span>
                  <TrendIcon trend={cap.trend} />
                </div>
                <div className={cn("flex items-center gap-1 px-2 py-0.5 rounded border text-[10px] font-bold", cfg.bgColor, cfg.color)}>
                  {cfg.icon}
                  {trustLevelLabels[cap.level]}
                </div>
              </div>

              <TrustBar score={cap.score} />

              <div className="flex items-center justify-between mt-1.5 text-[10px] text-muted-foreground">
                <span className="font-mono">{cap.score}/100</span>
                {cap.reason && <span>{cap.reason}</span>}
                {cap.lastChange && <span>{locale === "fa" ? "آخرین تغییر" : "Changed"}: {formatRelativeTime(cap.lastChange)}</span>}
              </div>
            </div>
          );
        })}
      </div>

      {/* Erosion/Repair explanation */}
      <div className="rounded-lg border border-border p-3 space-y-2">
        <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">{locale === "fa" ? "نحوه تغییر اعتماد" : "How Trust Changes"}</h4>
        <div className="grid grid-cols-2 gap-3 text-xs">
          <div>
            <div className="flex items-center gap-1 text-emerald-400 font-medium mb-1">
              <TrendingUp className="w-3 h-3" /> {locale === "fa" ? "اعتماد افزایش می‌یابد وقتی" : "Trust Increases When"}
            </div>
            <ul className="space-y-0.5 text-muted-foreground">
              <li>{locale === "fa" ? "تسک‌ها با موفقیت کامل شوند" : "Successful task completions"}</li>
              <li>{locale === "fa" ? "نیازی به مداخله انسانی نباشد" : "No HITL interventions needed"}</li>
              <li>{locale === "fa" ? "عملکرد در طول زمان پایدار باشد" : "Consistent performance over time"}</li>
            </ul>
          </div>
          <div>
            <div className="flex items-center gap-1 text-red-400 font-medium mb-1">
              <TrendingDown className="w-3 h-3" /> {locale === "fa" ? "اعتماد کاهش می‌یابد وقتی" : "Trust Decreases When"}
            </div>
            <ul className="space-y-0.5 text-muted-foreground">
              <li>{locale === "fa" ? "خطا یا شکست رخ دهد" : "Errors or failures occur"}</li>
              <li>{locale === "fa" ? "مداخله انسانی لازم باشد" : "HITL intervention needed"}</li>
              <li>{locale === "fa" ? "کاربر تصمیم عامل را override کند" : "User overrides agent decision"}</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
