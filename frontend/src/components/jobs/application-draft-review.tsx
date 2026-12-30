"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Clock3, ExternalLink, FileCheck2, ShieldCheck, X } from "lucide-react";
import type { ApplicationDraft } from "@/hooks/use-jobs";

type ReviewProps = {
  draft: ApplicationDraft;
  locale: string;
  isPending: boolean;
  decisionError: boolean;
  onDecision: (action: "approve" | "reject") => void;
  onRefresh: () => void;
  onClose: () => void;
};

const asText = (value: unknown) => typeof value === "string" && value.trim() ? value : null;
const asRecords = (value: unknown): Record<string, unknown>[] => Array.isArray(value)
  ? value.filter((item): item is Record<string, unknown> => !!item && typeof item === "object" && !Array.isArray(item))
  : [];
const asTextList = (value: unknown): string[] => Array.isArray(value) ? value.filter((item): item is string => typeof item === "string" && !!item.trim()) : [];

function safeDestination(url: string) {
  try {
    const parsed = new URL(url);
    return ["http:", "https:"].includes(parsed.protocol) && !parsed.username && !parsed.password ? parsed.href : null;
  } catch { return null; }
}

export function ApplicationDraftReview({ draft, locale, isPending, decisionError, onDecision, onRefresh, onClose }: ReviewProps) {
  const fa = locale === "fa";
  const label = (en: string, persian: string) => fa ? persian : en;
  const sectionRef = useRef<HTMLElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      sectionRef.current?.scrollIntoView({ block: "start", behavior: "instant" });
      headingRef.current?.focus({ preventScroll: true });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [draft.task_id]);

  const remaining = typeof draft.expires_at === "number" && Number.isFinite(draft.expires_at)
    ? Math.max(0, Math.ceil(draft.expires_at - now / 1000)) : 0;
  const expired = draft.status === "expired" || (draft.status === "pending" && remaining === 0);
  const pending = draft.status === "pending" && !expired;
  const approved = draft.status === "approved_preview";
  const statusText = expired ? label("Expired", "منقضی شده")
    : pending ? label("Awaiting review", "در انتظار بازبینی")
      : approved ? label("Preview approved", "پیش‌نمایش تأیید شد")
        : draft.status === "rejected" ? label("Rejected", "رد شده") : label("Unavailable", "در دسترس نیست");
  const candidate = draft.candidate;
  const contact = [
    [label("Name", "نام"), asText(candidate.display_name)],
    [label("Email", "ایمیل"), asText(candidate.email)],
    [label("Phone", "تلفن"), asText(candidate.phone)],
    [label("Location", "موقعیت مکانی"), asText(candidate.location)],
  ];
  const skills = asTextList(candidate.skills);
  const experience = asRecords(candidate.experience);
  const education = asRecords(candidate.education);
  const links = candidate.links && typeof candidate.links === "object" && !Array.isArray(candidate.links)
    ? Object.entries(candidate.links as Record<string, unknown>).filter((entry) => asText(entry[1])) : [];
  const known = new Set(["display_name", "email", "phone", "location", "headline", "summary", "skills", "experience", "education", "links", "resume_attached"]);
  const extra = Object.entries(candidate).filter(([key]) => !known.has(key));
  const target = safeDestination(draft.target_url);

  return (
    <section ref={sectionRef} aria-labelledby="draft-review-heading" className="min-w-0 scroll-mt-24 overflow-hidden rounded-xl border border-border bg-card shadow-sm">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-border bg-secondary/25 p-4 sm:p-5">
        <div className="min-w-0 flex-1">
          <div className="mb-1 flex items-center gap-2 text-xs font-medium text-primary"><FileCheck2 className="h-4 w-4" aria-hidden="true" /> {label("Application draft review", "بازبینی پیش‌نویس درخواست")}</div>
          <h2 id="draft-review-heading" ref={headingRef} tabIndex={-1} className="break-words text-xl font-semibold text-foreground outline-none">{draft.title}</h2>
          <p className="mt-1 break-words text-sm text-muted-foreground">{draft.company}</p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <span className={`rounded-full border px-2.5 py-1 text-[11px] font-medium ${approved ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-300" : "border-border bg-background text-foreground"}`} role="status">{statusText}</span>
          <button type="button" onClick={onClose} aria-label={label("Close draft review", "بستن بازبینی پیش‌نویس")} className="rounded-md p-2 text-muted-foreground hover:bg-secondary hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring"><X className="h-4 w-4" /></button>
        </div>
      </header>
      <div className="space-y-5 p-4 sm:p-5">
        <div className="flex items-start gap-3 rounded-lg border border-primary/25 bg-primary/5 p-3 text-sm text-foreground">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
          <div><p className="font-medium">{label("Review only · nothing will be submitted", "فقط بازبینی · هیچ درخواستی ارسال نمی‌شود")}</p><p className="mt-1 text-xs leading-relaxed text-muted-foreground">{label("Confirm the exact candidate fields and destination shown here. Approval records this preview; it does not fill or submit an external form.", "اطلاعات و مقصد دقیق را بررسی کنید. تأیید فقط این پیش‌نمایش را ثبت می‌کند و فرمی خارج از ARIA ارسال نمی‌شود.")}</p></div>
        </div>
        <div className="min-w-0"><h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label("Destination", "مقصد")}</h3>
          {target ? <a href={target} target="_blank" rel="noopener noreferrer" dir="ltr" className="flex min-w-0 items-start gap-2 rounded-md border border-border bg-background p-3 text-sm text-primary hover:underline"><ExternalLink className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" /><span className="min-w-0 break-all">{draft.target_url}</span></a> : <p className="break-all text-sm text-destructive">{label("Invalid destination", "مقصد نامعتبر")}: {draft.target_url}</p>}
        </div>
        <div>
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label("Candidate fields", "اطلاعات نامزد")}</h3>
          <dl className="grid min-w-0 grid-cols-1 gap-2 sm:grid-cols-2">
            {contact.map(([key, value]) => <div key={key} className="min-w-0 rounded-md border border-border bg-background p-3"><dt className="text-[11px] text-muted-foreground">{key}</dt><dd className="mt-1 break-words text-sm font-medium" dir="auto">{value ?? label("Not provided", "وارد نشده")}</dd></div>)}
          </dl>
          {asText(candidate.headline) && <p className="mt-3 text-sm font-semibold" dir="auto">{asText(candidate.headline)}</p>}
          {asText(candidate.summary) && <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-relaxed text-muted-foreground" dir="auto">{asText(candidate.summary)}</p>}
        </div>
        {skills.length > 0 && <div><h3 className="mb-2 text-sm font-semibold">{label("Skills", "مهارت‌ها")}</h3><div className="flex flex-wrap gap-1.5">{skills.map((skill, i) => <span key={i} className="max-w-full break-words rounded-md border border-border bg-secondary/40 px-2 py-1 text-xs" dir="auto">{skill}</span>)}</div></div>}
        {experience.length > 0 && <div><h3 className="mb-2 text-sm font-semibold">{label("Experience", "سوابق کاری")}</h3><div className="space-y-2">{experience.map((item, i) => <article key={i} className="min-w-0 rounded-md border border-border bg-background p-3"><p className="break-words text-sm font-medium" dir="auto">{asText(item.title)} · {asText(item.company)}</p><p className="mt-1 text-xs text-muted-foreground" dir="auto">{asText(item.start_date) ?? ""} — {asText(item.end_date) ?? label("Current / unspecified", "جاری / نامشخص")}</p>{asText(item.description) && <p className="mt-2 whitespace-pre-wrap break-words text-xs leading-relaxed text-muted-foreground" dir="auto">{asText(item.description)}</p>}{asTextList(item.skills_used).length > 0 && <p className="mt-2 break-words text-xs" dir="auto">{asTextList(item.skills_used).join(" · ")}</p>}</article>)}</div></div>}
        {education.length > 0 && <div><h3 className="mb-2 text-sm font-semibold">{label("Education", "تحصیلات")}</h3><div className="space-y-2">{education.map((item, i) => <article key={i} className="min-w-0 rounded-md border border-border bg-background p-3"><p className="break-words text-sm font-medium" dir="auto">{asText(item.degree)} {asText(item.field_of_study) ?? asText(item.field)}</p><p className="mt-1 break-words text-xs text-muted-foreground" dir="auto">{asText(item.institution)} · {asText(item.end_date) ?? (typeof item.graduation_year === "number" ? String(item.graduation_year) : label("Date unspecified", "تاریخ نامشخص"))}</p>{typeof item.gpa === "number" && <p className="mt-1 text-xs" dir="auto">GPA: {item.gpa}</p>}{asText(item.start_date) && <p className="mt-1 text-xs text-muted-foreground" dir="auto">{label("Start", "شروع")}: {asText(item.start_date)}</p>}</article>)}</div></div>}
        {links.length > 0 && <div><h3 className="mb-2 text-sm font-semibold">{label("Profile links", "پیوندهای پروفایل")}</h3><dl className="space-y-1">{links.map(([key, value]) => <div key={key} className="flex flex-wrap gap-2 text-xs"><dt className="font-medium capitalize">{key}</dt><dd className="min-w-0 break-all text-muted-foreground" dir="ltr">{asText(value)}</dd></div>)}</dl></div>}
        <div className="flex items-start gap-2 rounded-md border border-border p-3 text-sm"><FileCheck2 className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" /> <div>{candidate.resume_attached ? label("A resume is referenced in the profile; no file is being uploaded.", "رزومه در پروفایل ثبت شده است؛ فایلی بارگذاری نمی‌شود.") : label("No resume file is referenced in this preview.", "در این پیش‌نمایش فایل رزومه ثبت نشده است.")}</div></div>
        {extra.length > 0 && <details open className="rounded-md border border-border p-3"><summary className="cursor-pointer text-xs font-semibold">{label("Additional fields", "اطلاعات دیگر")}</summary><dl className="mt-2 space-y-2">{extra.map(([key, value]) => <div key={key}><dt className="text-xs font-medium">{key}</dt><dd className="whitespace-pre-wrap break-all text-xs text-muted-foreground">{typeof value === "string" ? value : JSON.stringify(value)}</dd></div>)}</dl></details>}
        <div className="rounded-md bg-secondary/35 p-3"><p className="text-[11px] font-medium text-muted-foreground">{label("Content and target fingerprint", "اثر انگشت محتوا و مقصد")}</p><p dir="ltr" className="mt-1 break-all font-mono text-[11px] text-foreground">{draft.fingerprint}</p></div>
        {decisionError && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">{label("Decision could not be recorded. Reload the draft before trying again.", "ثبت تصمیم ناموفق بود. پیش‌نویس را دوباره بارگیری کنید.")}</p>}
        {approved && <div role="status" className="flex items-start gap-2 rounded-md border border-emerald-500/30 bg-emerald-500/5 p-3 text-sm text-emerald-700 dark:text-emerald-300"><CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />{label("Preview approved; no application was submitted.", "پیش‌نمایش تأیید شد؛ هیچ درخواستی ارسال نشده است.")}</div>}
      </div>
      {!approved && <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-border bg-secondary/25 p-4 sm:p-5">
        {pending ? <><div className="flex items-center gap-2 text-xs text-muted-foreground" aria-live="off"><Clock3 className="h-4 w-4" />{label("Review expires in", "زمان باقی‌مانده")}: <span dir="ltr" className="font-mono font-semibold text-foreground">{Math.floor(remaining / 60)}:{String(remaining % 60).padStart(2, "0")}</span></div><div className="flex w-full flex-wrap gap-2 sm:w-auto"><button type="button" onClick={() => onDecision("reject")} disabled={isPending} className="flex-1 rounded-md border border-border bg-background px-3 py-2.5 text-sm disabled:opacity-50 sm:flex-none">{label("Reject draft", "رد پیش‌نویس")}</button><button type="button" onClick={() => onDecision("approve")} disabled={isPending || !target} className="flex-1 rounded-md bg-primary px-3 py-2.5 text-sm font-semibold text-primary-foreground disabled:opacity-50 sm:flex-none">{label("Approve this exact preview", "تأیید همین پیش‌نمایش")}</button></div></> : !approved && <button type="button" onClick={onRefresh} disabled={isPending} className="rounded-md bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50">{label("Request a new review", "درخواست بازبینی جدید")}</button>}
      </footer>}
    </section>
  );
}
