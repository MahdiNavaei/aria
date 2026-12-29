"use client";

import React, { useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { JobCard } from "@/components/molecules/job-card";
import {
  useExtractJob,
  useGenerateCoverLetter,
  useJobs,
  useMatchJob,
  useSearchJobs,
  usePrepareApplicationDraft,
  useDecideApplicationDraft,
  type ApplicationDraft,
  type Job,
} from "@/hooks/use-jobs";
import { Search, Plus, Briefcase, Loader2, MapPin, Globe, FileText, X } from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

const STATUSES = ["all", "new", "matched", "applied", "interview", "rejected"] as const;

type SortKey = "date" | "match" | "company";

export default function JobsPage() {
  const { t, locale, formatNumber } = useI18n();
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [search, setSearch] = useState("");
  const [jobUrl, setJobUrl] = useState("");
  const [sortBy, setSortBy] = useState<SortKey>("date");

  const [searchTerm, setSearchTerm] = useState("");
  const [searchLocation, setSearchLocation] = useState("");
  const [coverLetterText, setCoverLetterText] = useState<string | null>(null);
  const [coverLetterJob, setCoverLetterJob] = useState<string>("");
  const [applicationDraft, setApplicationDraft] = useState<ApplicationDraft | null>(null);

  const { data: jobs, isLoading, error: jobsError, refetch } = useJobs(statusFilter === "all" ? undefined : statusFilter);
  const searchJobs = useSearchJobs();
  const generateCover = useGenerateCoverLetter();
  const matchJob = useMatchJob();
  const extractJob = useExtractJob();
  const prepareApplicationDraft = usePrepareApplicationDraft();
  const decideApplicationDraft = useDecideApplicationDraft();

  const allJobs = jobs || [];

  // Stats
  const statsTotal = allJobs.length;
  const statsApplied = allJobs.filter((j) => j.status === "applied").length;
  const statsInterview = allJobs.filter((j) => j.status === "interview").length;
  const statsOffer = allJobs.filter((j) => j.status === "offer").length;

  // Filter + Sort
  const filtered = allJobs
    .filter((j) => {
      if (search) {
        const s = search.toLowerCase();
        return j.title.toLowerCase().includes(s) || j.company.toLowerCase().includes(s);
      }
      return true;
    })
    .sort((a, b) => {
      if (sortBy === "match") return (b.match_score ?? 0) - (a.match_score ?? 0);
      if (sortBy === "company") return a.company.localeCompare(b.company);
      // date (default) - newest first
      return (b.created_at ?? "").localeCompare(a.created_at ?? "");
    });

  const handleExtract = () => {
    if (jobUrl.trim()) {
      extractJob.mutate(jobUrl.trim());
      setJobUrl("");
    }
  };

  const handleSearch = () => {
    if (searchTerm.trim()) {
      searchJobs.mutate({ search_term: searchTerm.trim(), location: searchLocation || undefined, results_wanted: 20 });
    }
  };

  const handlePrepareApplicationDraft = (job: Job) => {
    prepareApplicationDraft.mutate(job.job_id, {
      onSuccess: (draft) => setApplicationDraft(draft),
    });
  };

  const handleDraftDecision = (action: "approve" | "reject") => {
    if (!applicationDraft) return;
    decideApplicationDraft.mutate(
      {
        job_id: applicationDraft.job_id,
        task_id: applicationDraft.task_id,
        request_id: applicationDraft.request_id,
        fingerprint: applicationDraft.fingerprint,
        action,
      },
      { onSuccess: (draft) => setApplicationDraft(draft) },
    );
  };

  const handleGenerateCoverLetter = (job: Job) => {
    setCoverLetterJob(job.title);
    generateCover.mutate(
      {
        job_id: job.id,
        job_title: job.title,
        company: job.company,
        description: job.description ?? job.url,
      },
      {
        onSuccess: (data) => setCoverLetterText(data.cover_letter),
        onError: () =>
          setCoverLetterText(
            locale === "fa"
              ? "تولید کاورلتر ناموفق بود. لطفاً دوباره تلاش کنید."
              : "Failed to generate cover letter. Please try again.",
          ),
      },
    );
  };

  return (
    <AppShell><div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-semibold">{t("jobs.title", "Jobs")}</h1>
                <p className="text-sm text-muted-foreground">{t("jobs.subtitle", "Manage and track job applications")}</p>
              </div>
            </div>

            {/* Job Search (JobSpy Backend) */}
            <div className="rounded-lg border border-border bg-card p-4">
              <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Globe className="w-4 h-4" /> {t("jobs.search_platforms", "Search Jobs Across Platforms")}
              </h3>
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                  placeholder={t("jobs.search", "Search jobs...")}
                  className="flex-1 bg-secondary rounded-md px-3 py-2 text-sm border border-border focus:border-primary focus:outline-none"
                />
                <div className="flex items-center gap-1 bg-secondary rounded-md px-2 border border-border">
                  <MapPin className="w-3.5 h-3.5 text-muted-foreground" />
                  <input
                    type="text"
                    value={searchLocation}
                    onChange={(e) => setSearchLocation(e.target.value)}
                    placeholder={t("jobs.location", "Location")}
                    className="bg-transparent text-sm w-28 focus:outline-none"
                  />
                </div>
                <button
                  onClick={handleSearch}
                  disabled={!searchTerm.trim() || searchJobs.isPending}
                  className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-40 transition-colors"
                >
                  {searchJobs.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
                  {t("jobs.search_action", "Search")}
                </button>
              </div>
              {searchJobs.data && (
                <div className="text-xs text-muted-foreground">
                  {t("jobs.search_found", "Found {count} jobs across {sites}", {
                    count: searchJobs.data.metadata?.total_results ?? 0,
                    sites: searchJobs.data.metadata?.sites?.join(", ") ?? t("jobs.multi_platforms", "multiple platforms"),
                  })}
                </div>
              )}
              {searchJobs.data?.error && (
                <div className="text-xs text-red-400 mt-1">{searchJobs.data.error}</div>
              )}
            </div>

            {/* Search Results */}
            {searchJobs.data?.jobs && searchJobs.data.jobs.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold mb-2">{locale === "fa" ? "نتایج جستجو" : "Search Results"}</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {searchJobs.data.jobs.map((job, i) => (
                    <div key={i} className="rounded-lg border border-border bg-card p-3 hover:border-primary/30 transition-colors">
                      <h4 className="font-medium text-sm truncate">{job.title}</h4>
                      <div className="text-xs text-muted-foreground mt-0.5">{job.company} - {job.location}</div>
                      <div className="text-[10px] text-muted-foreground/60 mt-1">{job.source} | {job.date_posted}</div>
                      {job.is_remote && <span className="text-[10px] text-emerald-400">{locale === "fa" ? "دورکار" : "Remote"}</span>}
                      <div className="flex gap-2 mt-2">
                        <a href={job.url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary hover:underline">{locale === "fa" ? "مشاهده" : "View"}</a>
                        <button
                          onClick={() => extractJob.mutate(job.url)}
                          className="text-xs text-muted-foreground hover:text-foreground"
                        >
                          {locale === "fa" ? "+ افزودن به شغل‌ها" : "+ Add to Jobs"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Add Job URL */}
            <div className="flex gap-2">
              <input
                type="text"
                value={jobUrl}
                onChange={(e) => setJobUrl(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleExtract()}
                placeholder={t("jobs.add_url", "Paste a job URL to extract details...")}
                className="flex-1 bg-secondary rounded-md px-3 py-2 text-sm border border-border focus:border-primary focus:outline-none"
              />
              <button
                onClick={handleExtract}
                disabled={!jobUrl.trim() || extractJob.isPending}
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-40 transition-colors"
              >
                {extractJob.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                {t("jobs.add_job", "Add Job")}
              </button>
            </div>

            {/* Error States */}
            {jobsError && (
              <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 flex items-center justify-between">
                <span className="text-sm text-red-400">{t("jobs.error_load", "Failed to load jobs")}</span>
                <button onClick={() => refetch()} className="text-xs text-primary hover:underline">{t("common.retry", "Retry")}</button>
              </div>
            )}
            {extractJob.isError && (
              <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-3">
                <span className="text-sm text-red-400">{t("jobs.error_extract", "Failed to extract job from URL. Please check the URL and try again.")}</span>
              </div>
            )}

            {/* Filters */}
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1 bg-secondary rounded-md px-2.5 py-1.5">
                <Search className="w-3.5 h-3.5 text-muted-foreground" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder={t("jobs.search", "Search jobs...")}
                  className="bg-transparent text-sm w-40 focus:outline-none"
                />
              </div>
              <div className="flex gap-1">
                {STATUSES.map((s) => (
                  <button
                    key={s}
                    onClick={() => setStatusFilter(s)}
                    className={`px-2.5 py-1 rounded-md text-xs font-medium capitalize transition-colors ${
                      statusFilter === s ? "bg-primary/10 text-primary" : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    {locale === "fa"
                      ? s === "all"
                        ? "همه"
                        : s === "new"
                          ? "جدید"
                          : s === "matched"
                            ? "همخوان"
                            : s === "applied"
                              ? "ارسال‌شده"
                              : s === "interview"
                                ? "مصاحبه"
                                : "رد‌شده"
                      : s}
                  </button>
                ))}
              </div>

              {/* Sort */}
              <div className="ml-auto flex items-center gap-1.5 text-xs text-muted-foreground">
                <span>{locale === "fa" ? "مرتب‌سازی" : "Sort"}:</span>
                {(["date", "match", "company"] as SortKey[]).map((s) => (
                  <button
                    key={s}
                    onClick={() => setSortBy(s)}
                    className={`px-2 py-0.5 rounded capitalize transition-colors ${
                      sortBy === s ? "bg-primary/10 text-primary" : "hover:text-foreground"
                    }`}
                  >
                    {locale === "fa"
                      ? s === "date"
                        ? "تاریخ"
                        : s === "match"
                          ? "انطباق"
                          : "شرکت"
                      : s}
                  </button>
                ))}
              </div>
            </div>

            {/* Stats Bar */}
            <div className="flex items-center gap-6 py-2 px-3 rounded-lg bg-secondary/50 border border-border text-xs">
              <div><span className="text-muted-foreground">{locale === "fa" ? "کل" : "Total"}:</span> <span className="font-mono font-medium">{formatNumber(statsTotal)}</span></div>
              <div><span className="text-muted-foreground">{locale === "fa" ? "ارسال‌شده" : "Applied"}:</span> <span className="font-mono font-medium text-blue-400">{formatNumber(statsApplied)}</span></div>
              <div><span className="text-muted-foreground">{locale === "fa" ? "مصاحبه" : "Interview"}:</span> <span className="font-mono font-medium text-amber-400">{formatNumber(statsInterview)}</span></div>
              <div><span className="text-muted-foreground">{locale === "fa" ? "پیشنهاد" : "Offer"}:</span> <span className="font-mono font-medium text-emerald-400">{formatNumber(statsOffer)}</span></div>
            </div>

            {/* Job Grid */}
            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[1, 2, 3, 4, 5, 6].map((i) => (
                  <div key={i} className="rounded-lg border border-border bg-card p-4 animate-pulse">
                    <div className="h-4 w-3/4 bg-muted rounded mb-2" />
                    <div className="h-3 w-1/2 bg-muted rounded mb-3" />
                    <div className="h-2 w-full bg-muted rounded" />
                  </div>
                ))}
              </div>
            ) : filtered.length === 0 ? (
              <div className="text-center py-16">
                <Briefcase className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
                <h3 className="font-medium text-lg mb-1">{t("jobs.no_jobs", "No jobs found")}</h3>
                <p className="text-sm text-muted-foreground">{t("jobs.no_jobs_hint", "Add a job URL above to get started")}</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {filtered.map((job) => (
                  <div key={job.id}>
                    <JobCard
                      title={job.title}
                      company={job.company}
                      location={job.location}
                      status={job.status}
                      matchScore={job.match_score}
                      matchLabel={job.match_label ?? undefined}
                      matchDecision={job.match_decision ?? undefined}
                      recommendation={job.recommendation ?? undefined}
                      url={job.url}
                    />
                    <div className="mt-1 grid grid-cols-2 gap-1">
                      <button
                        onClick={() => handlePrepareApplicationDraft(job)}
                        disabled={prepareApplicationDraft.isPending}
                        className="col-span-2 flex items-center justify-center gap-1.5 px-2 py-1.5 text-xs text-primary hover:bg-primary/5 rounded transition-colors disabled:opacity-40"
                      >
                        {prepareApplicationDraft.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <FileText className="w-3 h-3" />}
                        {locale === "fa" ? "بازبینی پیش‌نویس درخواست" : "Review application draft"}
                      </button>
                      <button
                        onClick={() => matchJob.mutate({ job_id: job.id, user_id: "default", use_llm: true })}
                        disabled={matchJob.isPending}
                        className="flex items-center justify-center gap-1.5 px-2 py-1 text-xs text-primary hover:bg-primary/5 rounded transition-colors disabled:opacity-40"
                      >
                        {matchJob.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Briefcase className="w-3 h-3" />}
                        {matchJob.isPending
                          ? (locale === "fa" ? "در حال تطبیق..." : "Matching...")
                          : (locale === "fa" ? "اجرای تطبیق" : "Run Match")}
                      </button>
                      <button
                        onClick={() => handleGenerateCoverLetter(job)}
                        disabled={generateCover.isPending}
                        className="flex items-center justify-center gap-1.5 px-2 py-1 text-xs text-primary hover:bg-primary/5 rounded transition-colors disabled:opacity-40"
                      >
                        <FileText className="w-3 h-3" />
                        {generateCover.isPending && coverLetterJob === job.title
                          ? (locale === "fa" ? "در حال تولید..." : "Generating...")
                          : (locale === "fa" ? "کاورلتر" : "Cover Letter")}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
            {applicationDraft && (
              <section className="rounded-lg border border-border bg-card p-4 sm:p-5" aria-live="polite">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="font-semibold">
                      {locale === "fa" ? "پیش‌نویس بازبینی درخواست" : "Application draft review"}
                    </h2>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {applicationDraft.title} · {applicationDraft.company}
                    </p>
                  </div>
                  <span className="rounded bg-secondary px-2 py-1 text-xs font-medium">
                    {applicationDraft.status}
                  </span>
                </div>
                <p className="mt-3 text-sm text-muted-foreground">{applicationDraft.message}</p>
                <a className="mt-2 block break-all text-xs text-primary underline" href={applicationDraft.target_url} target="_blank" rel="noopener noreferrer">
                  {applicationDraft.target_url}
                </a>
                <div className="mt-3 rounded-md border border-border bg-background p-3">
                  <p className="mb-2 text-xs font-semibold">
                    {locale === "fa" ? "اطلاعات نامزد" : "Candidate fields"}
                  </p>
                  <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs text-muted-foreground">
                    {JSON.stringify(applicationDraft.candidate, null, 2)}
                  </pre>
                </div>
                <p className="mt-3 break-all font-mono text-[10px] text-muted-foreground">
                  {locale === "fa" ? "اثر انگشت محتوا و مقصد" : "Content and target fingerprint"}: {applicationDraft.fingerprint}
                </p>
                {applicationDraft.status === "pending" && (
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleDraftDecision("approve")}
                      disabled={decideApplicationDraft.isPending}
                      className="rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
                    >
                      {locale === "fa" ? "تأیید همین پیش‌نمایش" : "Approve this exact preview"}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDraftDecision("reject")}
                      disabled={decideApplicationDraft.isPending}
                      className="rounded-md border border-border px-3 py-2 text-sm disabled:opacity-50"
                    >
                      {locale === "fa" ? "رد پیش‌نویس" : "Reject draft"}
                    </button>
                  </div>
                )}
                {applicationDraft.status === "approved_preview" && (
                  <p className="mt-3 rounded-md border border-emerald-500/30 bg-emerald-500/5 p-3 text-sm text-emerald-300">
                    {locale === "fa" ? "پیش‌نمایش تأیید شد؛ هیچ درخواستی ارسال نشده است." : "Preview approved; no application was submitted."}
                  </p>
                )}
                {decideApplicationDraft.isError && (
                  <p role="alert" className="mt-3 text-sm text-destructive">
                    {locale === "fa" ? "ثبت تصمیم ناموفق بود؛ پیش‌نویس دوباره بارگیری کنید." : "Decision could not be recorded. Reload the draft before trying again."}
                  </p>
                )}
              </section>
            )}

            {/* Cover Letter Modal */}
            {coverLetterText && (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
                <div className="bg-card border border-border rounded-lg p-6 max-w-lg mx-4 max-h-[80vh] overflow-y-auto">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold flex items-center gap-2">
                      <FileText className="w-4 h-4 text-primary" />
                      {locale === "fa" ? "کاورلتر" : "Cover Letter"}: {coverLetterJob}
                    </h3>
                    <button onClick={() => setCoverLetterText(null)} className="text-muted-foreground hover:text-foreground">
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="whitespace-pre-wrap text-sm leading-relaxed border border-border rounded-lg p-4 bg-secondary/30">
                    {coverLetterText}
                  </div>
                  <div className="flex gap-2 mt-4 justify-end">
                    <button
                      onClick={() => { navigator.clipboard.writeText(coverLetterText); }}
                      className="px-3 py-1.5 text-sm bg-primary text-primary-foreground rounded-md hover:bg-primary/90 transition-colors"
                    >
                      {locale === "fa" ? "کپی در کلیپ‌بورد" : "Copy to Clipboard"}
                    </button>
                    <button
                      onClick={() => setCoverLetterText(null)}
                      className="px-3 py-1.5 text-sm bg-secondary rounded-md hover:bg-secondary/80 transition-colors"
                    >
                      {locale === "fa" ? "بستن" : "Close"}
                    </button>
                  </div>
                </div>
              </div>
            )}
      </div>
    </AppShell>
  );
}
