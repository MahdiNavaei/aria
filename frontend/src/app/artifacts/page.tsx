"use client";

import React, { useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { ArtifactCard } from "@/components/molecules/artifact-card";
import { useLearningProgress } from "@/hooks/use-analytics";
import { usePendingReviews } from "@/hooks/use-teacher";
import { usePromoteArtifact, useRollbackArtifact } from "@/hooks/use-artifacts";
import { Boxes, MessageSquare } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

const TABS = ["skills", "policies", "rules", "feedback"] as const;

type TierFilter = "all" | "stable" | "experimental";

export default function ArtifactsPage() {
  const { t, locale, formatNumber, formatPercent } = useI18n();
  const [tab, setTab] = useState<string>("skills");
  const { data: learning, isLoading, error, refetch } = useLearningProgress();
  const { data: pendingReviews } = usePendingReviews();
  const [confirmAction, setConfirmAction] = useState<{type: string; name: string} | null>(null);
  const [confirmArtifactId, setConfirmArtifactId] = useState<string | null>(null);
  const [tierFilter, setTierFilter] = useState<TierFilter>("all");
  const [minConfidence, setMinConfidence] = useState(0);
  const promoteArtifact = usePromoteArtifact();
  const rollbackArtifact = useRollbackArtifact();

  const allSkills = learning?.skills || [];
  const policies = learning?.policies || [];

  // Apply filters to skills
  const skills = allSkills.filter((s) => {
    const tier = s.confidence >= 0.7 ? "stable" : "experimental";
    if (tierFilter !== "all" && tier !== tierFilter) return false;
    if (s.confidence < minConfidence) return false;
    return true;
  });

  return (
    <AppShell><div className="space-y-6">
            <div>
              <h1 className="text-2xl font-semibold">{t("artifacts.title", "Artifacts & Learning")}</h1>
              <p className="text-sm text-muted-foreground">{t("artifacts.subtitle", "Skills, policies, and learned behaviors")}</p>
            </div>

            {/* Tabs */}
            <div className="flex gap-1 border-b border-border">
              {TABS.map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`px-4 py-2 text-sm font-medium capitalize border-b-2 transition-colors ${
                    tab === t
                      ? "border-primary text-primary"
                      : "border-transparent text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {locale === "fa"
                    ? t === "skills"
                      ? "مهارت‌ها"
                      : t === "policies"
                        ? "سیاست‌ها"
                        : t === "rules"
                          ? "قوانین"
                          : "بازخورد"
                    : t}
                </button>
              ))}
            </div>

            {/* Filters */}
            {tab === "skills" && (
              <div className="flex items-center gap-4 text-xs">
                <div className="flex items-center gap-1.5">
                  <span className="text-muted-foreground">Tier:</span>
                  {(["all", "stable", "experimental"] as TierFilter[]).map((t) => (
                    <button
                      key={t}
                      onClick={() => setTierFilter(t)}
                      className={`px-2 py-0.5 rounded capitalize transition-colors ${
                        tierFilter === t ? "bg-primary/10 text-primary" : "text-muted-foreground hover:text-foreground"
                      }`}
                    >
                      {locale === "fa"
                        ? t === "all"
                          ? "همه"
                          : t === "stable"
                            ? "پایدار"
                            : "آزمایشی"
                        : t}
                    </button>
                  ))}
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="text-muted-foreground">{locale === "fa" ? "حداقل اطمینان" : "Min Confidence"}:</span>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={minConfidence * 100}
                    onChange={(e) => setMinConfidence(Number(e.target.value) / 100)}
                    className="w-20 h-1.5 accent-primary"
                  />
                  <span className="font-mono text-muted-foreground w-8">{formatPercent(Math.round(minConfidence * 100))}</span>
                </div>
              </div>
            )}

            {/* Error State */}
            {error && (
              <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-4 flex items-center justify-between">
                <span className="text-sm text-red-400">{t("artifacts.error_load", "Failed to load artifacts")}</span>
                <button onClick={() => refetch()} className="text-xs text-primary hover:underline">{t("common.retry", "Retry")}</button>
              </div>
            )}

            {/* Content */}
            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="rounded-lg border border-border bg-card p-4 animate-pulse">
                    <div className="h-4 w-2/3 bg-muted rounded mb-2" />
                    <div className="h-3 w-1/2 bg-muted rounded mb-3" />
                    <div className="h-2 w-full bg-muted rounded" />
                  </div>
                ))}
              </div>
            ) : tab === "skills" ? (
              skills.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {skills.map((s, i) => (
                    <ArtifactCard
                      key={i}
                      type="skill"
                      name={s.name}
                      confidence={s.confidence}
                      tier={s.confidence >= 0.7 ? "stable" : "experimental"}
                      lastValidated={s.last_used}
                      onPromote={() => {
                        setConfirmAction({ type: "promote", name: s.name });
                        setConfirmArtifactId(s.id);
                      }}
                      onRollback={() => {
                        setConfirmAction({ type: "rollback", name: s.name });
                        setConfirmArtifactId(s.id);
                      }}
                    />
                  ))}
                </div>
              ) : (
                <EmptyState />
              )
            ) : tab === "policies" ? (
              policies.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {policies.map((p, i) => (
                    <ArtifactCard
                      key={i}
                      type="policy"
                      name={p.name}
                      confidence={0.8}
                      tier="stable"
                      lastValidated={p.conditions}
                    />
                  ))}
                </div>
              ) : (
                <EmptyState />
              )
            ) : tab === "feedback" ? (
              pendingReviews && Array.isArray(pendingReviews.traces) && pendingReviews.traces.length > 0 ? (
                <div className="space-y-3">
                  <div className="text-xs text-muted-foreground mb-2">{formatNumber(pendingReviews.count)} {locale === "fa" ? "بازبینی در انتظار" : "pending reviews"}</div>
                  {pendingReviews.traces.map((review: { trace_id: string; summary: string; verdict: string }, i: number) => (
                    <div key={i} className="rounded-lg border border-border bg-card p-3">
                      <div className="flex items-center justify-between mb-1">
                        <code className="text-xs font-mono text-muted-foreground">{review.trace_id.slice(0, 12)}...</code>
                        <span className={`text-[10px] px-2 py-0.5 rounded font-medium ${
                          review.verdict === "good" ? "bg-emerald-500/10 text-emerald-400" :
                          review.verdict === "needs_improvement" ? "bg-amber-500/10 text-amber-400" :
                          "bg-red-500/10 text-red-400"
                        }`}>
                          {review.verdict}
                        </span>
                      </div>
                      <p className="text-sm truncate">{review.summary}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-16">
                  <MessageSquare className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
                  <h3 className="font-medium text-lg mb-1">{locale === "fa" ? "هنوز بازخوردی نیست" : "No feedback yet"}</h3>
                  <p className="text-sm text-muted-foreground">{locale === "fa" ? "بازخورد معلم بعد از تحلیل تسک‌ها نمایش داده می‌شود" : "Teacher feedback will appear after tasks are analyzed"}</p>
                </div>
              )
            ) : (
              <EmptyState />
            )}

            {/* Gated Action Confirmation Dialog */}
            {confirmAction && (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
                <div className="bg-card border border-border rounded-lg p-6 max-w-sm mx-4">
                  <h3 className="font-semibold mb-2">
                    {confirmAction.type === "promote"
                      ? (locale === "fa" ? "ارتقای Artifact؟" : "Promote Artifact?")
                      : (locale === "fa" ? "بازگشت Artifact؟" : "Rollback Artifact?")}
                  </h3>
                  <p className="text-sm text-muted-foreground mb-4">
                    {confirmAction.type === "promote"
                      ? (locale === "fa"
                          ? `آیا مطمئن هستید می‌خواهید «${confirmAction.name}» را به نسخه پایدار ارتقا دهید؟`
                          : `Are you sure you want to promote "${confirmAction.name}" to stable? This requires backend confirmation.`)
                      : (locale === "fa"
                          ? `آیا مطمئن هستید می‌خواهید «${confirmAction.name}» را به نسخه قبلی برگردانید؟`
                          : `Are you sure you want to rollback "${confirmAction.name}" to the previous version?`)}
                  </p>
                  <div className="flex gap-2 justify-end">
                    <button
                      onClick={() => {
                        setConfirmAction(null);
                        setConfirmArtifactId(null);
                      }}
                      className="px-3 py-1.5 text-sm bg-secondary rounded-md hover:bg-secondary/80 transition-colors"
                    >
                      {locale === "fa" ? "انصراف" : "Cancel"}
                    </button>
                    <button
                      onClick={async () => {
                        try {
                          if (confirmArtifactId) {
                            if (confirmAction.type === "promote") {
                              await promoteArtifact.mutateAsync(confirmArtifactId);
                            } else {
                              await rollbackArtifact.mutateAsync(confirmArtifactId);
                            }
                          }
                        } finally {
                          setConfirmAction(null);
                          setConfirmArtifactId(null);
                        }
                      }}
                      disabled={promoteArtifact.isPending || rollbackArtifact.isPending}
                      className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                        confirmAction.type === "promote"
                          ? "bg-primary text-primary-foreground hover:bg-primary/90"
                          : "bg-amber-500 text-white hover:bg-amber-600"
                      } disabled:opacity-50 disabled:cursor-not-allowed`}
                    >
                      {confirmAction.type === "promote"
                        ? (locale === "fa" ? "ارتقا" : "Promote")
                        : (locale === "fa" ? "بازگشت" : "Rollback")}
                    </button>
                  </div>
                </div>
              </div>
            )}
      </div>
    </AppShell>
  );
}

function EmptyState() {
  const { t } = useI18n();
  return (
    <div className="text-center py-16">
      <Boxes className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
      <h3 className="font-medium text-lg mb-1">{t("artifacts.no_artifacts", "No artifacts yet")}</h3>
      <p className="text-sm text-muted-foreground">
        {t("artifacts.no_artifacts_hint", "ARIA will learn skills and policies as tasks are completed")}
      </p>
    </div>
  );
}
