"use client";

import { cn } from "@/lib/utils";
import { StatusBadge } from "@/components/atoms/status-badge";
import { MapPin, Building2, ExternalLink } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

interface JobCardProps {
  title: string;
  company: string;
  location?: string;
  status: string;
  matchScore?: number;
  matchLabel?: string;
  matchDecision?: string;
  recommendation?: string;
  url?: string;
  className?: string;
}

export function JobCard({
  title,
  company,
  location,
  status,
  matchScore,
  matchLabel,
  matchDecision,
  recommendation,
  url,
  className,
}: JobCardProps) {
  const { locale, formatNumber } = useI18n();
  return (
    <div className={cn("rounded-lg border border-border bg-card p-4 hover:border-primary/30 transition-colors", className)}>
      <div className="flex items-start justify-between mb-2">
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold text-sm truncate">{title}</h3>
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground mt-0.5">
            <Building2 className="w-3 h-3" />
            <span>{company}</span>
            {location && (
              <>
                <span className="text-border">|</span>
                <MapPin className="w-3 h-3" />
                <span>{location}</span>
              </>
            )}
          </div>
        </div>
        {url && (
          <a href={url} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-foreground">
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        )}
      </div>
      {matchScore !== undefined && (
        <div className="mb-2">
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="text-muted-foreground">{locale === "fa" ? "انطباق" : "Match"}</span>
            <span className="font-mono">{formatNumber(matchScore)}%</span>
          </div>
          <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden">
            <div
              className={cn("h-full rounded-full", matchScore >= 80 ? "bg-emerald-500" : matchScore >= 50 ? "bg-amber-500" : "bg-zinc-500")}
              style={{ width: `${matchScore}%` }}
            />
          </div>
        </div>
      )}
      {(matchLabel || matchDecision) && (
        <div className="mb-2 flex flex-wrap gap-1.5 text-[10px] uppercase tracking-wide">
          {matchLabel && (
            <span className="rounded bg-primary/10 px-1.5 py-0.5 text-primary">{matchLabel}</span>
          )}
          {matchDecision && (
            <span className="rounded bg-secondary px-1.5 py-0.5 text-muted-foreground">{matchDecision}</span>
          )}
        </div>
      )}
      {recommendation && (
        <p className="mb-2 text-xs text-muted-foreground line-clamp-2">{recommendation}</p>
      )}
      <StatusBadge status={status} />
    </div>
  );
}
