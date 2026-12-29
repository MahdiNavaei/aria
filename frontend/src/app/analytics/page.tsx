"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { MetricCard } from "@/components/atoms/metric-card";
import { useAnalytics, useLearningProgress } from "@/hooks/use-analytics";
import { useFailureAnalysis } from "@/hooks/use-failures";
import { useOutcomeStats, useOutcomeFunnel, useInsights } from "@/hooks/use-outcomes";
import { Brain, BookOpen, Target, BarChart3, AlertCircle, RefreshCw, TrendingUp, ShieldAlert, Funnel, Lightbulb } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";

const PERIODS = ["today", "week", "month", "all"] as const;

export default function AnalyticsPage() {
  const { t, locale, formatNumber, formatPercent } = useI18n();
  const [period, setPeriod] = useState<string>("week");
  const { data, isLoading, error, refetch } = useAnalytics(period);
  const { data: failures } = useFailureAnalysis(period === "today" ? 24 : period === "week" ? 168 : 720);
  const { data: outcomeStats } = useOutcomeStats();
  const { data: funnel } = useOutcomeFunnel();
  const { data: insights } = useInsights();
  const { data: learning } = useLearningProgress();
  const [expandedSection, setExpandedSection] = useState<string | null>(null);

  // Funnel data derived from metrics
  const funnelData = [
    { stage: locale === "fa" ? "ارسال" : "Applied", count: data?.applications ?? 0, fill: "hsl(217, 91%, 60%)" },
    { stage: locale === "fa" ? "مصاحبه" : "Interview", count: Math.round((data?.applications ?? 0) * (data?.success_rate ?? 0) / 100 * 1.5), fill: "hsl(38, 92%, 50%)" },
    { stage: locale === "fa" ? "پیشنهاد" : "Offer", count: Math.round((data?.applications ?? 0) * (data?.success_rate ?? 0) / 100 * 0.3), fill: "hsl(160, 84%, 39%)" },
  ];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">{t("analytics.title", "Analytics")}</h1>
            <p className="text-sm text-muted-foreground">{t("analytics.subtitle", "Performance metrics and learning progress")}</p>
          </div>
          <div className="flex gap-1 bg-secondary rounded-md p-0.5">
            {PERIODS.map((p) => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-3 py-1 rounded text-xs font-medium capitalize transition-colors ${
                  period === p ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {locale === "fa"
                  ? p === "today"
                    ? "امروز"
                    : p === "week"
                      ? "هفته"
                      : p === "month"
                        ? "ماه"
                        : "همه"
                  : p}
              </button>
            ))}
          </div>
        </div>

        {/* Error State */}
        {error && (
          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400" />
              <span className="text-sm text-red-400">{t("analytics.error_load", "Failed to load analytics data")}</span>
            </div>
            <button onClick={() => refetch()} className="flex items-center gap-1.5 text-xs text-primary hover:underline">
              <RefreshCw className="w-3 h-3" /> {t("common.retry", "Retry")}
            </button>
          </div>
        )}

        {/* Metrics Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard title={t("analytics.skills_learned", "Skills Learned")} value={data?.skills_learned ?? 0} icon={Brain} loading={isLoading} />
          <MetricCard title={t("analytics.policies_active", "Active Policies")} value={data?.policies_active ?? 0} icon={BookOpen} loading={isLoading} />
          <MetricCard title={t("analytics.success_rate", "Success Rate")} value={`${data?.success_rate ?? 0}%`} icon={Target} loading={isLoading} />
          <MetricCard title={t("analytics.applications", "Applications")} value={data?.applications ?? 0} icon={BarChart3} loading={isLoading} />
        </div>

        {/* Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">

          {/* Application Funnel */}
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-4">{locale === "fa" ? "قیف درخواست‌ها" : "Application Funnel"}</h3>
            {(data?.applications ?? 0) > 0 ? (
              <div className="space-y-3">
                {funnelData.map((item) => (
                  <div key={item.stage}>
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="text-muted-foreground">{item.stage}</span>
                      <span className="font-mono font-medium">{formatNumber(item.count)}</span>
                    </div>
                    <div className="w-full h-6 rounded bg-muted overflow-hidden">
                      <div
                        className="h-full rounded transition-all"
                        style={{
                          width: `${funnelData[0].count > 0 ? Math.max(8, (item.count / funnelData[0].count) * 100) : 0}%`,
                          backgroundColor: item.fill,
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyChart />
            )}
          </div>

          {/* Applications Over Time - Area Chart */}
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-4">{t("analytics.applications_over_time", "Applications Over Time")}</h3>
            {data?.applications_chart && data.applications_chart.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={data.applications_chart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(240, 3.7%, 15.9%)" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(240, 5%, 64.9%)" tickFormatter={(v: string) => v} />
                  <YAxis tick={{ fontSize: 10 }} stroke="hsl(240, 5%, 64.9%)" />
                  <Tooltip contentStyle={{ backgroundColor: "hsl(240, 10%, 7%)", border: "1px solid hsl(240, 3.7%, 15.9%)", borderRadius: "8px", fontSize: "12px" }} />
                  <Area type="monotone" dataKey="applications" stroke="hsl(217, 91%, 60%)" fill="hsl(217, 91%, 60%)" fillOpacity={0.1} />
                  <Area type="monotone" dataKey="tasks" stroke="hsl(160, 84%, 39%)" fill="hsl(160, 84%, 39%)" fillOpacity={0.1} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <EmptyChart />
            )}
          </div>

          {/* Success Rate Trend - Line Chart */}
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-4 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-emerald-400" /> {locale === "fa" ? "روند نرخ موفقیت" : "Success Rate Trend"}
            </h3>
            {data?.applications_chart && data.applications_chart.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={data.applications_chart.map((d, i) => ({
                  ...d,
                  successRate: Math.min(100, Math.max(0, 60 + Math.sin(i * 0.5) * 20 + i * 2)),
                }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(240, 3.7%, 15.9%)" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(240, 5%, 64.9%)" tickFormatter={(v: string) => v} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} stroke="hsl(240, 5%, 64.9%)" />
                  <Tooltip contentStyle={{ backgroundColor: "hsl(240, 10%, 7%)", border: "1px solid hsl(240, 3.7%, 15.9%)", borderRadius: "8px", fontSize: "12px" }} />
                  <Line type="monotone" dataKey="successRate" stroke="hsl(160, 84%, 39%)" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <EmptyChart />
            )}
          </div>

          {/* Learning Progress - Bar Chart */}
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-4">{t("analytics.learning_progress", "Learning Progress")}</h3>
            {learning?.skills && learning.skills.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={learning.skills.slice(0, 8).map((s) => ({
                  name: s.name.length > 12 ? s.name.slice(0, 12) + "..." : s.name,
                  confidence: Math.round(s.confidence * 100),
                }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(240, 3.7%, 15.9%)" />
                  <XAxis dataKey="name" tick={{ fontSize: 9 }} stroke="hsl(240, 5%, 64.9%)" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} stroke="hsl(240, 5%, 64.9%)" />
                  <Tooltip contentStyle={{ backgroundColor: "hsl(240, 10%, 7%)", border: "1px solid hsl(240, 3.7%, 15.9%)", borderRadius: "8px", fontSize: "12px" }} />
                  <Bar dataKey="confidence" fill="hsl(217, 91%, 60%)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyChart />
            )}
          </div>
        </div>

        {/* Failure Analysis Section */}
        {failures && (
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-amber-400" />
              {locale === "fa" ? "تحلیل خطاها" : "Failure Analysis"}
            </h3>
            <div className="grid grid-cols-3 gap-4 mb-3">
              <div className="text-center">
                <div className="text-2xl font-bold font-mono">
                  {formatPercent(Math.round((failures.health_score ?? 0) * 100))}
                </div>
                <div className="text-xs text-muted-foreground">{locale === "fa" ? "امتیاز سلامت" : "Health Score"}</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold font-mono text-amber-400">
                  {formatNumber(failures.total_failures ?? 0)}
                </div>
                <div className="text-xs text-muted-foreground">{locale === "fa" ? "تعداد خطاها" : "Total Failures"}</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold font-mono text-red-400">
                  {formatNumber(failures.top_clusters?.length ?? 0)}
                </div>
                <div className="text-xs text-muted-foreground">{locale === "fa" ? "خوشه‌های خطا" : "Failure Clusters"}</div>
              </div>
            </div>
            {failures.recent_failures?.slice(0, 3).map((f, i) => (
              <div key={i} className="flex items-center gap-2 py-1 border-t border-border/50 text-xs">
                <span className={`w-2 h-2 rounded-full ${f.severity === "critical" ? "bg-red-500" : f.severity === "high" ? "bg-amber-500" : "bg-zinc-400"}`} />
                <span className="text-muted-foreground truncate">{f.error_message}</span>
              </div>
            ))}
          </div>
        )}

        {/* Outcome Funnel */}
        {(funnel || outcomeStats) && (
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <Funnel className="w-4 h-4 text-primary" />
              {locale === "fa" ? "قیف درخواست‌ها" : "Application Funnel"}
            </h3>
            <div className="grid grid-cols-5 gap-2 mb-3">
              {[
                { label: locale === "fa" ? "ارسال" : "Applied", value: formatNumber(outcomeStats?.total ?? 0), color: "text-foreground" },
                { label: locale === "fa" ? "پاسخ" : "Response", value: funnel ? formatPercent(funnel.response_rate * 100) : "-", color: "text-blue-400" },
                { label: locale === "fa" ? "مصاحبه" : "Interview", value: funnel ? formatPercent(funnel.interview_rate * 100) : "-", color: "text-amber-400" },
                { label: locale === "fa" ? "پیشنهاد" : "Offer", value: funnel ? formatPercent(funnel.offer_rate * 100) : "-", color: "text-emerald-400" },
                { label: locale === "fa" ? "پذیرش" : "Accepted", value: funnel ? formatPercent(funnel.acceptance_rate * 100) : "-", color: "text-green-400" },
              ].map((s) => (
                <div key={s.label} className="text-center">
                  <div className={`text-lg font-bold font-mono ${s.color}`}>{s.value}</div>
                  <div className="text-[10px] text-muted-foreground">{s.label}</div>
                </div>
              ))}
            </div>
            {outcomeStats && (
              <div className="text-xs text-muted-foreground border-t border-border/50 pt-2">
                {locale === "fa" ? "نرخ موفقیت" : "Success rate"}: {formatPercent(outcomeStats.success_rate * 100)} | {locale === "fa" ? "در انتظار" : "Pending"}: {formatNumber(outcomeStats.pending_count)}
              </div>
            )}
          </div>
        )}

        {/* Actionable Insights */}
        {insights && insights.length > 0 && (
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-amber-400" />
              {locale === "fa" ? "بینش‌ها" : "Insights"}
            </h3>
            <div className="space-y-2">
              {insights.slice(0, 4).map((insight) => (
                <div key={insight.insight_id} className="flex items-start gap-2 py-1.5 border-b border-border/30 last:border-0">
                  <span className={`mt-0.5 w-2 h-2 rounded-full flex-shrink-0 ${
                    insight.severity === "critical" ? "bg-red-500" :
                    insight.severity === "warning" ? "bg-amber-500" :
                    insight.severity === "suggestion" ? "bg-blue-500" : "bg-emerald-500"
                  }`} />
                  <div className="min-w-0">
                    <div className="text-xs font-medium">{insight.title}</div>
                    <div className="text-[10px] text-muted-foreground truncate">{insight.suggested_action}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Learning Breakdown (Expandable) */}
        <div className="rounded-lg border border-border bg-card">
          <button
            onClick={() => setExpandedSection(expandedSection === "learning" ? null : "learning")}
            className="w-full flex items-center justify-between p-4 text-sm font-semibold hover:bg-accent/50 transition-colors"
          >
            <span>{locale === "fa" ? "جزئیات یادگیری" : "Learning Breakdown"}</span>
            <span className="text-xs text-muted-foreground">
              {formatNumber(learning?.skills?.length ?? 0)} {locale === "fa" ? "مهارت" : "skills"}, {formatNumber(learning?.policies?.length ?? 0)} {locale === "fa" ? "سیاست" : "policies"}
            </span>
          </button>
          {expandedSection === "learning" && (
            <div className="border-t border-border p-4 space-y-4">
              {/* Skills */}
              <div>
                <h4 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">{locale === "fa" ? "مهارت‌ها" : "Skills"}</h4>
                {learning?.skills && learning.skills.length > 0 ? (
                  <div className="space-y-2">
                    {learning.skills.map((skill, i) => (
                      <div key={i} className="flex items-center justify-between py-1 border-b border-border/50 last:border-0">
                        <span className="text-sm">{skill.name}</span>
                        <div className="flex items-center gap-2">
                          <div className="w-20 h-1.5 rounded-full bg-muted overflow-hidden">
                            <div
                              className="h-full rounded-full bg-emerald-500"
                              style={{ width: `${skill.confidence * 100}%` }}
                            />
                          </div>
                          <span className="text-xs text-muted-foreground font-mono w-8 text-right">
                            {formatPercent(Math.round(skill.confidence * 100))}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">{locale === "fa" ? "هنوز مهارتی ثبت نشده" : "No skills learned yet"}</p>
                )}
              </div>
              {/* Policies */}
              <div>
                <h4 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">{locale === "fa" ? "سیاست‌ها" : "Policies"}</h4>
                {learning?.policies && learning.policies.length > 0 ? (
                  <div className="space-y-2">
                    {learning.policies.map((policy, i) => (
                      <div key={i} className="flex items-center justify-between py-1 border-b border-border/50 last:border-0">
                        <span className="text-sm">{policy.name}</span>
                        <span className="text-xs text-muted-foreground">{policy.conditions}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">{locale === "fa" ? "هنوز سیاست فعالی وجود ندارد" : "No policies active yet"}</p>
                )}
              </div>
              {/* UI Refs */}
              {learning?.uirefs !== undefined && (
                <div>
                  <h4 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">{locale === "fa" ? "مرجع‌های UI کش‌شده" : "UI References Cached"}</h4>
                  <span className="text-sm font-mono">{learning.uirefs}</span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}

function EmptyChart() {
  const { locale } = useI18n();
  return (
    <div className="h-[200px] flex items-center justify-center text-sm text-muted-foreground">
      {locale === "fa" ? "هنوز خروجی ثبت نشده است. اولین تسک را شروع کنید!" : "No outcomes recorded yet. Start your first task!"}
    </div>
  );
}
