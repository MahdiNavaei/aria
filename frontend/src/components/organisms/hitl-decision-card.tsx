"use client";

import React, { useState, useEffect, useMemo, useRef } from "react";
import Image from "next/image";
import { cn } from "@/lib/utils";
import { ShieldAlert, Clock, CheckCircle, RotateCcw, SkipForward, XCircle } from "lucide-react";
import { formatDuration } from "@/lib/utils";
import { useI18n } from "@/lib/i18n/client";
import { normalizeHitlTimeout } from "@/lib/hitl/timeout";
import { apiClient, getApiToken } from "@/lib/api/client";
import { useLocalAuth } from "@/components/auth/api-auth-gate";
import { PrivateTextFillPreview, type PrivateTextFillPreviewData } from "./private-text-fill-preview";

interface HITLDecisionCardProps {
  id: string;
  reason: string;
  context: Record<string, unknown>;
  riskLevel: "low" | "medium" | "high";
  timeout: number;
  validActions: string[];
  onRespond: (action: string, reason?: string, reviewToken?: string) => void | Promise<void | { success: boolean; reason?: string }>;
  taskId?: string;
  className?: string;
  /** What action will happen */
  actionSummary?: string;
  /** Why approval is needed */
  riskDescription?: string;
  /** What happens if approved */
  ifApproved?: string;
  /** What happens if rejected */
  ifRejected?: string;
  /** Overall human-readable explanation */
  userExplanation?: string;
}

const riskColors = {
  low: "border-emerald-500/30 bg-emerald-500/5",
  medium: "border-amber-500/30 bg-amber-500/5",
  high: "border-red-500/30 bg-red-500/5",
};

const riskLabels = {
  low: { text: "LOW", color: "text-emerald-400 bg-emerald-500/10" },
  medium: { text: "MEDIUM", color: "text-amber-400 bg-amber-500/10" },
  high: { text: "HIGH", color: "text-red-400 bg-red-500/10" },
};

const actionIcons: Record<string, React.ReactNode> = {
  done: <CheckCircle className="w-3.5 h-3.5" />,
  retry: <RotateCcw className="w-3.5 h-3.5" />,
  skip: <SkipForward className="w-3.5 h-3.5" />,
  abort: <XCircle className="w-3.5 h-3.5" />,
};

export function HITLDecisionCard({
  id, reason, context, riskLevel, timeout, validActions, onRespond, className, taskId,
  actionSummary, riskDescription, ifApproved, ifRejected, userExplanation,
}: HITLDecisionCardProps) {
  const { locale, t } = useI18n();
  const principal = useLocalAuth()?.principal;
  const effectiveTimeout = normalizeHitlTimeout(timeout);
  const [remaining, setRemaining] = useState(effectiveTimeout);
  const [rejectionReason, setRejectionReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [privateReview, setPrivateReview] = useState<{ data: PrivateTextFillPreviewData; principal: string; taskId: string; requestId: string } | null>(null);
  const [previewFailed, setPreviewFailed] = useState(false);
  const [previewAttempt, setPreviewAttempt] = useState(0);
  const [responseFailed, setResponseFailed] = useState(false);
  const previewAuth = useRef("");
  const exactReview = reason === "scoped_web_action_review";
  const binding = context.scoped_action_binding;
  const hasPrivatePreview = Boolean(binding && typeof binding === "object" && "review_preview_id" in binding);
  const preview = privateReview?.data;
  const previewCurrent = Boolean(remaining >= 1 && privateReview && principal && privateReview.principal === principal && privateReview.taskId === taskId && privateReview.requestId === id);

  useEffect(() => {
    setPrivateReview(null);
    setPreviewFailed(false);
    setResponseFailed(false);
    previewAuth.current = "";
    if (!exactReview) return;
    if (!taskId || !principal || !hasPrivatePreview || !getApiToken()) {
      setPreviewFailed(true);
      return;
    }
    const controller = new AbortController();
    const auth = getApiToken();
    void apiClient<PrivateTextFillPreviewData>(`/api/hitl/preview/${encodeURIComponent(taskId)}/${encodeURIComponent(id)}`, {
      method: "GET", cache: "no-store", signal: controller.signal,
    }).then((data) => {
      if (controller.signal.aborted || getApiToken() !== auth) return;
      if (typeof data.url !== "string" || typeof data.field !== "string" || typeof data.value !== "string"
          || typeof data.review_token !== "string" || !/^[a-f0-9]{64}$/.test(data.review_token)) {
        setPreviewFailed(true);
        return;
      }
      previewAuth.current = auth;
      setPrivateReview({ data, principal, taskId, requestId: id });
    }).catch(() => {
      if (!controller.signal.aborted) setPreviewFailed(true);
    });
    return () => { controller.abort(); previewAuth.current = ""; };
  }, [id, taskId, principal, exactReview, hasPrivatePreview, previewAttempt]);

  useEffect(() => {
    if (exactReview && remaining <= 0 && privateReview) {
      setPrivateReview(null);
      previewAuth.current = "";
    }
  }, [exactReview, remaining, privateReview]);

  const fallbackExplanation = useMemo(() => {
    const reasonText = reason.replace(/_/g, " ");
    if (locale === "fa") {
      return `عامل برای ادامه این مرحله نیاز به تایید شما دارد (${reasonText}). لطفا اگر ادامه این اقدام را مجاز می‌دانید «Approve» را بزنید، اگر باید متوقف شود «Reject» را بزنید، و اگر می‌خواهید تصمیم دوباره بررسی شود «Retry» را انتخاب کنید.`;
    }
    return `The agent needs your approval to continue this step (${reasonText}). Choose Approve to continue, Reject to stop this action, or Retry to request a re-evaluation.`;
  }, [locale, reason]);

  const explanationText = exactReview
    ? (locale === "fa" ? "جزئیات دقیق این عملیات را بررسی کنید؛ تایید به درخواست دیگری منتقل نمی‌شود." : "Inspect the exact action below. Approval never transfers to another request.")
    : userExplanation || fallbackExplanation;

  useEffect(() => {
    const timer = setInterval(() => {
      setRemaining((r) => Math.max(0, r - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [id]);

  const timeoutPercent = Math.round((remaining / effectiveTimeout) * 100);
  const screenshot = context.screenshot ? String(context.screenshot) : null;
  const screenshotSrc =
    screenshot && !screenshot.startsWith("data:") && !screenshot.startsWith("http") && !screenshot.startsWith("/")
      ? `data:image/png;base64,${screenshot}`
      : screenshot;

  return (
    <div className={cn("rounded-lg border-2 p-4", riskColors[riskLevel], className)}>
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-5 h-5 text-amber-400" />
          <span className="font-semibold text-sm">{t("hitl.decision_required", "HITL Decision Required")}</span>
        </div>
        <span className={cn("text-[10px] px-2 py-0.5 rounded font-bold", riskLabels[riskLevel].color)}>
          {locale === "fa"
            ? riskLevel === "high"
              ? "زیاد"
              : riskLevel === "medium"
                ? "متوسط"
                : "کم"
            : riskLabels[riskLevel].text}
        </span>
      </div>

      {/* User-facing explanation sections */}
      <div className="space-y-3 mb-3">
        <div>
          <span className="text-[10px] font-semibold text-muted-foreground uppercase">
            {locale === "fa" ? "توضیح تصمیم (LLM)" : "Decision Explanation (LLM)"}
          </span>
          <p className="text-sm text-foreground leading-6 mt-1">{explanationText}</p>
        </div>
        <code className="text-[10px] text-muted-foreground block">{t("hitl.decision", "Decision")}: {id}</code>

        {actionSummary && (
          <div>
            <span className="text-[10px] font-semibold text-muted-foreground uppercase">{t("hitl.what_action", "What will happen")}</span>
            <p className="text-xs text-foreground mt-0.5">{actionSummary}</p>
          </div>
        )}
        {riskDescription && (
          <div>
            <span className="text-[10px] font-semibold text-muted-foreground uppercase">{t("hitl.why_approval", "Why approval is needed")}</span>
            <p className="text-xs text-foreground mt-0.5">{riskDescription}</p>
          </div>
        )}
        {ifApproved && !exactReview && (
          <div>
            <span className="text-[10px] font-semibold text-emerald-500/80 uppercase">{t("hitl.if_approved", "If approved")}</span>
            <p className="text-xs text-foreground mt-0.5">{ifApproved}</p>
          </div>
        )}
        {ifRejected && (
          <div>
            <span className="text-[10px] font-semibold text-red-400/80 uppercase">{t("hitl.if_rejected", "If rejected")}</span>
            <p className="text-xs text-foreground mt-0.5">{ifRejected}</p>
          </div>
        )}

        {!actionSummary && context.action ? (
          <p className="text-xs text-muted-foreground">{t("hitl.action", "Action")}: {String(context.action)}</p>
        ) : null}
        {context.error ? (
          <p className="text-xs text-red-400 mt-1">{String(context.error)}</p>
        ) : null}
      </div>

      {exactReview ? (
        <div className="mb-3">
          {previewCurrent && preview ? <PrivateTextFillPreview preview={preview} locale={locale} /> : (
            <div className="rounded border border-border p-3 text-xs text-muted-foreground" role="status">
              <p>{remaining <= 0
                ? (locale === "fa" ? "مهلت بازبینی پایان یافته است." : "Review expired.")
                : previewFailed
                  ? (locale === "fa" ? "پیش‌نمایش خصوصی در دسترس نیست؛ تایید غیرفعال است." : "Private preview unavailable. Approval is disabled.")
                  : (locale === "fa" ? "در حال دریافت پیش‌نمایش خصوصی…" : "Loading private preview…")}</p>
              {previewFailed && remaining >= 1 && <button type="button" className="mt-2 text-primary underline" onClick={() => setPreviewAttempt((n) => n + 1)}>{locale === "fa" ? "بازخوانی وضعیت" : "Refresh preview"}</button>}
            </div>
          )}
        </div>
      ) : null}
      {responseFailed ? <p role="alert" className="mb-3 text-xs text-red-400">{locale === "fa" ? "نتیجه تایید نشده؛ وضعیت درخواست را دوباره بررسی کنید." : "The decision was not verified. Check the current request."}</p> : null}

      {/* Screenshot (if available) */}
      {screenshotSrc ? (
        <div className="mb-3 rounded border border-border overflow-hidden">
          <Image
            src={screenshotSrc}
            alt="Context screenshot"
            width={1280}
            height={512}
            unoptimized
            className="w-full h-32 object-contain bg-black/20"
          />
        </div>
      ) : null}

      {/* Timer */}
      <div className="flex items-center gap-2 mb-3">
        <Clock className="w-3.5 h-3.5 text-muted-foreground" />
        <span className="text-xs text-muted-foreground">{t("hitl.time_remaining", "Time remaining")}: {formatDuration(remaining)}</span>
        <div className="flex-1 h-1 rounded-full bg-muted overflow-hidden">
          <div
            className={cn("h-full rounded-full transition-all", remaining < 60 ? "bg-red-500" : "bg-amber-500")}
            style={{ width: `${timeoutPercent}%` }}
          />
        </div>
      </div>

      {/* Rejection reason */}
      <input
        type="text"
        value={rejectionReason}
        onChange={(e) => setRejectionReason(e.target.value)}
        placeholder={t("hitl.rejection_reason", "Rejection reason (optional)...")}
        className="w-full bg-secondary rounded-md px-3 py-1.5 text-xs mb-3 border border-border focus:border-primary focus:outline-none"
      />

      {/* Actions - first action is default (highlighted) */}
      <div className="flex gap-2 flex-wrap">
        {(exactReview ? ["approve", "reject", "cancel"] : validActions).map((action, idx) => {
          const isDefault = action === "approve" || idx === 0;
          const approvalBlocked = exactReview && action === "approve" && !previewCurrent;
          return (
            <button
              key={action}
              onClick={() => {
                if (submitting || remaining <= 0 || approvalBlocked || (exactReview && action === "approve" && previewAuth.current !== getApiToken())) return;
                void (async () => {
                  setSubmitting(true);
                  setResponseFailed(false);
                  try {
                    const outcome = await onRespond(action, rejectionReason || undefined, exactReview && action === "approve" ? preview?.review_token : undefined);
                    if (outcome && !outcome.success) {
                      setResponseFailed(true);
                      if (exactReview) { setPrivateReview(null); previewAuth.current = ""; setPreviewFailed(true); }
                    }
                  } catch {
                    setResponseFailed(true);
                    if (exactReview) { setPrivateReview(null); previewAuth.current = ""; setPreviewFailed(true); }
                  } finally {
                    setSubmitting(false);
                  }
                })();
              }}
              disabled={submitting || remaining <= 0 || approvalBlocked}
              className={cn(
                "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50",
                action === "done" || (isDefault && action !== "abort")
                  ? "bg-emerald-500 text-white hover:bg-emerald-600 ring-2 ring-emerald-500/30"
                  : action === "abort"
                  ? "bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20"
                  : "bg-secondary text-foreground border border-border hover:bg-secondary/80"
              )}
            >
              {actionIcons[action]}
              <span className="capitalize">{t(`hitl.actions.${action}`, action)}</span>
              {isDefault && <span className="text-[9px] opacity-70 ml-1">{locale === "fa" ? "(پیش‌فرض)" : "(default)"}</span>}
            </button>
          );
        })}
      </div>
    </div>
  );
}
