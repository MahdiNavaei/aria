"use client";

import { AppShell } from "@/components/layout/app-shell";
import { MetricCard } from "@/components/atoms/metric-card";
import { SystemHealth } from "@/components/organisms/system-health";
import { ActivityLog } from "@/components/organisms/activity-log";
import { TaskControlPanel } from "@/components/organisms/task-control-panel";
import { useDashboardMetrics } from "@/hooks/use-metrics";
import { useTaskHistory } from "@/hooks/use-tasks";
import { useAgentStore } from "@/stores/agent-store";
import { Activity, CheckCircle, ShieldAlert, Briefcase, AlertCircle, RefreshCw, Rocket, History, FileText } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";
import Link from "next/link";

export default function DashboardPage() {
  const { data: metrics, isLoading, error, refetch } = useDashboardMetrics();
  const historyQuery = useTaskHistory();
  const { taskStatus, taskGoal, events, hitlRequests } = useAgentStore();
  const { t } = useI18n();
  const taskHistory = historyQuery.data?.tasks ?? [];
  const recentDemoRuns = taskHistory.slice(0, 3);

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Page Header */}
        <div>
          <h1 className="text-2xl font-semibold">{t("dashboard.title", "Dashboard")}</h1>
          <p className="text-sm text-muted-foreground">{t("dashboard.subtitle", "System overview at a glance")}</p>
        </div>

        {/* Error State */}
        {error && (
          <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400" />
              <span className="text-sm text-red-400">{t("common.error", "Something went wrong")}</span>
            </div>
            <button
              onClick={() => refetch()}
              className="flex items-center gap-1.5 text-xs text-primary hover:underline"
            >
              <RefreshCw className="w-3 h-3" /> {t("common.retry", "Retry")}
            </button>
          </div>
        )}

        {/* Metrics Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard
            title={t("dashboard.tasks_today", "Tasks Today")}
            value={metrics?.tasks_today ?? 0}
            change={metrics?.tasks_delta ? { value: metrics.tasks_delta, direction: metrics.tasks_delta > 0 ? "up" : "down" } : undefined}
            icon={Activity}
            loading={isLoading}
          />
          <MetricCard
            title={t("analytics.success_rate", "Success Rate")}
            value={`${metrics?.success_rate ?? 0}%`}
            change={metrics?.success_delta ? { value: metrics.success_delta, direction: metrics.success_delta > 0 ? "up" : "down" } : undefined}
            icon={CheckCircle}
            loading={isLoading}
          />
          <MetricCard
            title={t("dashboard.hitl_interventions", "HITL Interventions")}
            value={`${metrics?.hitl_rate ?? 0}%`}
            icon={ShieldAlert}
            loading={isLoading}
          />
          <MetricCard
            title={t("dashboard.jobs_applied", "Jobs Applied")}
            value={metrics?.jobs_applied ?? 0}
            change={metrics?.jobs_delta ? { value: metrics.jobs_delta, direction: metrics.jobs_delta > 0 ? "up" : "down" } : undefined}
            icon={Briefcase}
            loading={isLoading}
          />
        </div>

        {/* Active Task + System Health */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2">
            <TaskControlPanel
              status={taskStatus}
              goal={taskGoal}
              onStart={(goal, domain) => useAgentStore.getState().startTask(goal, domain)}
              onPause={() => useAgentStore.getState().pauseTask()}
              onResume={() => useAgentStore.getState().resumeTask()}
              onStop={() => useAgentStore.getState().stopTask()}
            />
          </div>
          <SystemHealth />
        </div>

        {/* Backend Task History */}
        <section className="rounded-lg border border-border bg-card">
          <div className="flex flex-col gap-3 border-b border-border p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-primary" />
              <div>
                <h2 className="text-sm font-semibold">{t("dashboard.recent_demo_runs", "Recent Demo Runs")}</h2>
                <p className="text-xs text-muted-foreground">
                  {t("dashboard.recent_demo_runs_hint", "Backend task history retained after reload")}
                </p>
              </div>
            </div>
            <Link href="/tasks" className="text-xs text-primary hover:underline">
              {t("dashboard.view_all_tasks", "View all tasks")} &rarr;
            </Link>
          </div>
          <div className="divide-y divide-border">
            {historyQuery.isLoading && (
              <div className="p-4 text-sm text-muted-foreground">
                {t("common.loading", "Loading...")}
              </div>
            )}
            {!historyQuery.isLoading && recentDemoRuns.length === 0 && (
              <div className="p-4 text-sm text-muted-foreground">
                {t("dashboard.no_persisted_tasks", "No persisted backend tasks yet.")}
              </div>
            )}
            {recentDemoRuns.map((task) => {
              const result = task.result ?? {};
              const visibleFields = Object.entries(result).filter(([, value]) => typeof value === "string" && value.trim().length > 0).slice(0, 4);
              return (
                <article key={task.task_id} className="p-4">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs text-muted-foreground">{task.task_id}</span>
                        <span className="rounded border border-border px-2 py-0.5 text-xs capitalize text-muted-foreground">
                          {task.status}
                        </span>
                        {task.domain && (
                          <span className="rounded border border-border px-2 py-0.5 text-xs text-muted-foreground">
                            {task.domain}
                          </span>
                        )}
                      </div>
                      <p className="mt-2 line-clamp-2 text-sm">{task.goal}</p>
                      {visibleFields.length > 0 && (
                        <dl className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                          {visibleFields.map(([key, value]) => (
                            <div key={key} className="min-w-0">
                              <dt className="text-[11px] uppercase text-muted-foreground">{key.replace(/_/g, " ")}</dt>
                              <dd className="truncate text-xs">{String(value)}</dd>
                            </div>
                          ))}
                        </dl>
                      )}
                    </div>
                    {task.evidence_bundle_ref && (
                      <div className="flex shrink-0 items-center gap-1 text-xs text-muted-foreground">
                        <FileText className="h-3.5 w-3.5" />
                        <span>{t("dashboard.evidence_attached", "Evidence attached")}</span>
                      </div>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        {/* Empty State - when idle and no activity */}
        {taskStatus === "idle" && events.length === 0 && !isLoading && (
          <div className="rounded-lg border border-dashed border-border p-8 text-center">
            <Rocket className="w-10 h-10 mx-auto mb-3 text-muted-foreground/30" />
            <h3 className="font-medium text-lg mb-1">{t("dashboard.no_active_tasks_title", "No active tasks")}</h3>
            <p className="text-sm text-muted-foreground mb-4">
              {t("dashboard.no_active_tasks_hint", "Start a new goal to begin. ARIA will plan, execute, and learn from the task.")}
            </p>
          </div>
        )}

        {/* Pending HITL */}
        {hitlRequests.length > 0 && (
          <div className="rounded-lg border-2 border-amber-500/30 bg-amber-500/5 p-4">
            <div className="flex items-center gap-2 mb-2">
              <ShieldAlert className="w-4 h-4 text-amber-400" />
              <span className="font-semibold text-sm">
                {t("dashboard.pending_hitl", "{count} Pending HITL Decision(s)", { count: hitlRequests.length })}
              </span>
            </div>
            <a href="/hitl" className="text-xs text-primary hover:underline">
              {t("dashboard.go_to_hitl", "Go to HITL Center")} &rarr;
            </a>
          </div>
        )}

        {/* Recent Activity */}
        {events.length > 0 && (
          <ActivityLog events={events} maxHeight="300px" />
        )}
      </div>
    </AppShell>
  );
}
