"use client";

import { AppShell } from "@/components/layout/app-shell";
import { useTaskStatus } from "@/hooks/use-tasks";
import Link from "next/link";
import { useParams } from "next/navigation";
import { FileText, Lock, RefreshCw } from "lucide-react";

function formatLabel(value: string) {
  return value.replace(/_/g, " ");
}

function stringifyValue(value: unknown) {
  if (typeof value === "string") {
    return value;
  }
  if (value === null || value === undefined) {
    return "";
  }
  return JSON.stringify(value, null, 2);
}

export default function TaskDetailReadOnlyPage() {
  const params = useParams<{ taskId: string }>();
  const taskId = typeof params.taskId === "string" ? params.taskId : "";
  const taskQuery = useTaskStatus(taskId);
  const task = taskQuery.data;
  const resultEntries = task?.result ? Object.entries(task.result) : [];

  return (
    <AppShell>
      <div className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <div className="mb-2 flex items-center gap-2 text-xs font-medium uppercase text-muted-foreground">
              <Lock className="h-3.5 w-3.5" />
              <span>Read-only proof view</span>
            </div>
            <h1 className="text-2xl font-semibold">Task Details</h1>
            <p className="mt-1 break-all font-mono text-xs text-muted-foreground">{taskId}</p>
          </div>
          <Link href="/tasks" className="text-sm text-primary hover:underline">
            Back to task history
          </Link>
        </div>

        {taskQuery.isLoading ? (
          <section className="rounded-lg border border-border bg-card p-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span>Loading task state...</span>
            </div>
          </section>
        ) : null}

        {taskQuery.error ? (
          <section className="rounded-lg border border-red-500/30 bg-red-500/5 p-4 text-sm text-red-300">
            Could not load the task from the backend. Confirm the backend is running and the task id exists.
          </section>
        ) : null}

        {task ? (
          <>
            <section className="rounded-lg border border-border bg-card p-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <div className="text-xs uppercase text-muted-foreground">Status</div>
                  <div className="mt-1 text-sm font-medium capitalize">{task.status}</div>
                </div>
                <div>
                  <div className="text-xs uppercase text-muted-foreground">Domain</div>
                  <div className="mt-1 text-sm font-medium">{task.domain || "unknown"}</div>
                </div>
                <div>
                  <div className="text-xs uppercase text-muted-foreground">Updated</div>
                  <div className="mt-1 text-sm font-medium">
                    {task.updated_at ? new Date(task.updated_at).toLocaleString() : "unknown"}
                  </div>
                </div>
              </div>
              {task.goal ? (
                <div className="mt-4">
                  <div className="text-xs uppercase text-muted-foreground">Goal</div>
                  <p className="mt-1 text-sm">{task.goal}</p>
                </div>
              ) : null}
              {task.last_response ? (
                <div className="mt-4">
                  <div className="text-xs uppercase text-muted-foreground">Last Response</div>
                  <p className="mt-1 whitespace-pre-wrap text-sm">{task.last_response}</p>
                </div>
              ) : null}
            </section>

            <section className="rounded-lg border border-border bg-card p-4">
              <div className="mb-3 flex items-center gap-2">
                <FileText className="h-4 w-4 text-primary" />
                <h2 className="text-sm font-semibold">Structured Result</h2>
              </div>
              {resultEntries.length === 0 ? (
                <p className="text-sm text-muted-foreground">No structured result is attached to this task.</p>
              ) : (
                <dl className="grid grid-cols-1 gap-3 lg:grid-cols-2">
                  {resultEntries.map(([key, value]) => (
                    <div key={key} className="min-w-0 rounded-md border border-border p-3">
                      <dt className="text-xs uppercase text-muted-foreground">{formatLabel(key)}</dt>
                      <dd className="mt-1 whitespace-pre-wrap break-words font-mono text-xs">
                        {stringifyValue(value)}
                      </dd>
                    </div>
                  ))}
                </dl>
              )}
            </section>

            {task.evidence_bundle_ref ? (
              <section className="rounded-lg border border-border bg-card p-4">
                <h2 className="text-sm font-semibold">Evidence Bundle Reference</h2>
                <pre className="mt-2 max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">
                  {JSON.stringify(task.evidence_bundle_ref, null, 2)}
                </pre>
              </section>
            ) : null}
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
