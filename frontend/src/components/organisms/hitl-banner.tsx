"use client";

import React from "react";
import Link from "next/link";
import { ShieldAlert } from "lucide-react";
import { useAgentStore } from "@/stores/agent-store";
import { useI18n } from "@/lib/i18n/client";
import { useHitlPending } from "@/hooks/use-hitl-pending";

/**
 * Global sticky banner when HITL approval is required.
 * Shown when pending_count > 0.
 */
export function HitlBanner() {
  useHitlPending();
  const hitlRequests = useAgentStore((s) => s.hitlRequests);
  const { t } = useI18n();
  const pendingCount = hitlRequests.length;

  if (pendingCount === 0) return null;

  const reason = hitlRequests[0]?.reason ?? "approval_required";

  return (
    <div className="sticky top-0 z-50 flex items-center justify-between gap-4 bg-amber-500/15 border-b border-amber-500/30 px-4 py-2 text-sm">
      <div className="flex items-center gap-2">
        <ShieldAlert className="w-4 h-4 text-amber-600" />
        <span>
          {t("hitl.banner", "Approval required")}: {reason}. {t("hitl.open_center", "Open HITL Center.")}
        </span>
      </div>
      <Link
        href="/hitl"
        className="inline-flex items-center gap-1.5 rounded-md bg-amber-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-700 transition-colors"
      >
        {t("hitl.review_now", "Review now")}
      </Link>
    </div>
  );
}
