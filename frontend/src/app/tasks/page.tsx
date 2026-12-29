"use client";

import { AppShell } from "@/components/layout/app-shell";
import { PlanSteps } from "@/components/organisms/plan-steps";
import { VisionPanel } from "@/components/organisms/vision-panel";
import { ActivityLog } from "@/components/organisms/activity-log";
import { TaskControlPanel } from "@/components/organisms/task-control-panel";
import { useTaskHistory } from "@/hooks/use-tasks";
import { useAgentStore } from "@/stores/agent-store";
import { Play, Brain } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

export default function TaskViewPage() {
  const { taskStatus, taskGoal, planSteps, screenshot, currentUrl, events, reasoningTrace } = useAgentStore();
  const historyQuery = useTaskHistory();
  const taskHistory = historyQuery.data?.tasks || [];
  const { t } = useI18n();

  const completedSteps = planSteps.filter((s) => s.status === "completed").length;
  const progress = planSteps.length > 0 ? Math.round((completedSteps / planSteps.length) * 100) : 0;
  const currentStep = planSteps.find((s) => s.status === "running");
  const isIdle = taskStatus === "idle" || taskStatus === "completed" || taskStatus === "failed";

  return (
    <AppShell>
      <div className="space-y-4">
        <div>
          <h1 className="text-2xl font-semibold">{t("task.title", "Task View")}</h1>
          <p className="text-sm text-muted-foreground">{t("task.subtitle", "Monitor and control the active task")}</p>
        </div>

        <section className="rounded-lg border border-border bg-card p-4">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold">Task History</h2>
              <p className="text-xs text-muted-foreground">Persisted backend results from recent runs.</p>
            </div>
            <span className="font-mono text-xs text-muted-foreground">{taskHistory.length} tasks</span>
          </div>
          {taskHistory.length === 0 ? (
            <p className="text-sm text-muted-foreground">No persisted task history yet.</p>
          ) : (
            <div className="space-y-3">
              {taskHistory.slice(0, 5).map((task) => (
                <article key={task.task_id} className="rounded-md border border-border p-3">
                  <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                    <span className="font-mono text-foreground">{task.task_id}</span>
                    <span>{task.status}</span>
                    {task.domain ? <span>{task.domain}</span> : null}
                    {task.updated_at ? <span>{new Date(task.updated_at).toLocaleString()}</span> : null}
                  </div>
                  {task.goal ? <p className="mt-2 text-sm font-medium">{task.goal}</p> : null}
                  {task.last_response ? (
                    <p className="mt-2 whitespace-pre-wrap text-sm text-foreground">{task.last_response}</p>
                  ) : null}
                  {task.result ? (
                    <pre className="mt-2 max-h-48 overflow-auto rounded-md bg-muted p-2 text-xs">
                      {JSON.stringify(task.result, null, 2)}
                    </pre>
                  ) : null}
                  {task.evidence_bundle_ref ? (
                    <p className="mt-2 break-all text-xs text-muted-foreground">
                      Evidence: {JSON.stringify(task.evidence_bundle_ref)}
                    </p>
                  ) : null}
                </article>
              ))}
            </div>
          )}
        </section>

        {/* Empty state when no active task */}
        {isIdle && planSteps.length === 0 ? (
          <div className="rounded-lg border border-dashed border-border p-12 text-center">
            <Play className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
            <h3 className="font-medium text-lg mb-1">{t("task.no_active_task", "No active task")}</h3>
            <p className="text-sm text-muted-foreground mb-4">
              {t("task.no_active_task_hint", "Start a task from the Dashboard or enter a goal below to see the plan here.")}
            </p>
            <TaskControlPanel
              status={taskStatus}
              goal={taskGoal}
              onStart={(goal, domain) => useAgentStore.getState().startTask(goal, domain)}
              onPause={() => useAgentStore.getState().pauseTask()}
              onResume={() => useAgentStore.getState().resumeTask()}
              onStop={() => useAgentStore.getState().stopTask()}
            />
          </div>
        ) : (
          <>
            {/* Top: Plan Steps + Vision Panel */}
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
              <div className="lg:col-span-2">
                <PlanSteps steps={planSteps} />
              </div>
              <div className="lg:col-span-3">
                <VisionPanel screenshot={screenshot} currentUrl={currentUrl} />
              </div>
            </div>

            {/* Agent Reasoning (ReAct) */}
            {reasoningTrace && (
              <details className="rounded-lg border border-primary/20 bg-primary/5">
                <summary className="p-3 text-sm font-semibold cursor-pointer flex items-center gap-2">
                  <Brain className="w-4 h-4 text-primary" />
                  {t("task.agent_reasoning", "Agent Reasoning")}
                </summary>
                <div className="px-4 pb-3 text-sm text-muted-foreground whitespace-pre-wrap font-mono text-xs">
                  {reasoningTrace}
                </div>
              </details>
            )}

            {/* Activity Log */}
            <ActivityLog events={events} maxHeight="250px" />

            {/* Controls */}
            <TaskControlPanel
              status={taskStatus}
              goal={taskGoal}
              currentStep={currentStep?.name}
              progress={progress}
              onStart={(goal, domain) => useAgentStore.getState().startTask(goal, domain)}
              onPause={() => useAgentStore.getState().pauseTask()}
              onResume={() => useAgentStore.getState().resumeTask()}
              onStop={() => useAgentStore.getState().stopTask()}
            />
          </>
        )}
      </div>
    </AppShell>
  );
}
