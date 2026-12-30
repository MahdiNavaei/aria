"use client";


import { AppShell } from "@/components/layout/app-shell";
import { HITLDecisionCard } from "@/components/organisms/hitl-decision-card";
import { useAgentStore } from "@/stores/agent-store";
import { ShieldAlert } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

export default function HITLCenterPage() {
  const { hitlRequests, respondToHitl } = useAgentStore();
  const { t, locale } = useI18n();

  const handleRespond = (id: string, action: string, reason?: string, reviewToken?: string) =>
    respondToHitl(id, action, reason, reviewToken);

  return (
    <AppShell><div className="space-y-6">
            <div>
              <h1 className="text-2xl font-semibold">{t("hitl.title", "HITL Center")}</h1>
              <p className="text-sm text-muted-foreground">{t("hitl.subtitle", "Human-in-the-loop decision center")}</p>
            </div>

            {hitlRequests.length === 0 ? (
              <div className="text-center py-20">
                <ShieldAlert className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
                <h3 className="font-medium text-lg mb-1">{t("hitl.no_pending_title", "No pending decisions")}</h3>
                <p className="text-sm text-muted-foreground">
                  {t("hitl.no_pending", "The agent is operating autonomously. You will be notified when a decision is needed.")}
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Decision List */}
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold text-muted-foreground">
                    {locale === "fa" ? "در انتظار" : "Pending"} ({hitlRequests.length})
                  </h3>
                  {hitlRequests.map((req, i) => (
                    <div
                      key={req.id}
                      className={`rounded-lg border p-3 text-sm transition-colors ${
                        i === 0
                          ? "border-primary/30 bg-primary/5"
                          : "border-border opacity-50 cursor-not-allowed"
                      }`}
                    >
                      <div className="font-medium capitalize">{req.reason.replace(/_/g, " ")}</div>
                      <div className="text-xs text-muted-foreground mt-0.5">
                        {locale === "fa" ? "ریسک" : "Risk"}: {req.riskLevel} | {locale === "fa" ? "مهلت" : "Timeout"}: {req.timeout}s
                      </div>
                      {i > 0 && (
                        <div className="text-[10px] text-muted-foreground/50 mt-1 italic">
                          {locale === "fa" ? "در صف — ابتدا تصمیم فعال را تعیین کنید" : "Queued — resolve active decision first"}
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Active Decision */}
                <div className="lg:col-span-2">
                  {hitlRequests[0] && (
                    <HITLDecisionCard
                      key={hitlRequests[0].id}
                      id={hitlRequests[0].id}
                      taskId={hitlRequests[0].taskId || (typeof hitlRequests[0].context.task_id === "string" ? hitlRequests[0].context.task_id : undefined)}
                      reason={hitlRequests[0].reason}
                      context={hitlRequests[0].context}
                      riskLevel={hitlRequests[0].riskLevel}
                      timeout={hitlRequests[0].timeout}
                      validActions={hitlRequests[0].validActions}
                      actionSummary={hitlRequests[0].actionSummary}
                      riskDescription={hitlRequests[0].riskDescription}
                      ifApproved={hitlRequests[0].ifApproved}
                      ifRejected={hitlRequests[0].ifRejected}
                      userExplanation={hitlRequests[0].userExplanation}
                      onRespond={(action, reason, reviewToken) => handleRespond(hitlRequests[0].id, action, reason, reviewToken)}
                    />
                  )}
                </div>
              </div>
            )}
      </div>
    </AppShell>
  );
}
