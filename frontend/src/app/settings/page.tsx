"use client";

import React, { useState } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { useTheme } from "next-themes";
import { useHealth } from "@/hooks/use-health";
import { useDeleteData, useExportSummary, useResetSkills, useRevokeAccess } from "@/hooks/use-data-controls";
import { useFeatureFlags, useUpdateFeatureFlag } from "@/hooks/use-features";
import { useUpdatePreferences, useUploadResume, useUserContext } from "@/hooks/use-user-context";
import { Settings, Zap, Shield, Database, Wrench, User, Upload, Briefcase } from "lucide-react";
import { Select, SelectTrigger, SelectContent, SelectItem, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { TrustCalibrationPanel } from "@/components/trust/trust-calibration-panel";
import { useI18n } from "@/lib/i18n/client";
import { MCPPanel } from "@/components/settings/mcp-panel";

const TABS = [
  { id: "profile", label: "Profile", labelFa: "پروفایل", icon: User },
  { id: "general", label: "General", labelFa: "عمومی", icon: Settings },
  { id: "automation", label: "Automation", labelFa: "اتوماسیون", icon: Zap },
  { id: "trust", label: "Trust & Safety", labelFa: "اعتماد و ایمنی", icon: Shield },
  { id: "data", label: "Data", labelFa: "داده", icon: Database },
  { id: "advanced", label: "Advanced", labelFa: "پیشرفته", icon: Wrench },
] as const;

export default function SettingsPage() {
  const [tab, setTab] = useState("general");
  const { theme, setTheme } = useTheme();
  const [themeMounted, setThemeMounted] = useState(false);
  React.useEffect(() => setThemeMounted(true), []);
  const { locale, setLocale, t } = useI18n();
  const updatePreferences = useUpdatePreferences();
  const { data: health, isLoading: healthLoading, error: healthError } = useHealth();
  const { data: features, isLoading: featuresLoading } = useFeatureFlags();
  const updateFeatureFlag = useUpdateFeatureFlag();
  const [rollouts, setRollouts] = React.useState<Record<string, number>>({});

  React.useEffect(() => {
    if (!features) return;
    const next: Record<string, number> = {};
    for (const [name, flag] of Object.entries(features)) {
      next[name] = flag.rollout_percent;
    }
    setRollouts(next);
  }, [features]);

  const orderedFeatures = React.useMemo(
    () => Object.entries(features || {}).sort(([a], [b]) => a.localeCompare(b)),
    [features]
  );

  const toggleFeature = (flagName: string, enabled: boolean) => {
    updateFeatureFlag.mutate({ flagName, enabled });
  };

  const saveRollout = (flagName: string) => {
    const value = Math.max(0, Math.min(100, rollouts[flagName] ?? 100));
    updateFeatureFlag.mutate({ flagName, rollout_percent: value });
  };

  return (
    <AppShell><div className="space-y-6">
            <div>
              <h1 className="text-2xl font-semibold">{t("settings.title", "Settings")}</h1>
              <p className="text-sm text-muted-foreground">{t("settings.subtitle", "Configure ARIA preferences")}</p>
            </div>

            <div className="flex flex-col gap-4 lg:flex-row lg:gap-6">
              {/* Settings Nav */}
              <div className="grid grid-cols-2 gap-1 sm:grid-cols-3 lg:block lg:w-48 lg:shrink-0 lg:space-y-1">
                {TABS.map((t) => {
                  const Icon = t.icon;
                  return (
                    <button
                      key={t.id}
                      onClick={() => setTab(t.id)}
                      className={`min-w-0 w-full flex items-center gap-2 px-2 sm:px-3 py-2 rounded-md text-sm transition-colors ${
                        tab === t.id
                          ? "bg-primary/10 text-primary"
                          : "text-muted-foreground hover:bg-accent hover:text-foreground"
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      {locale === "fa" ? t.labelFa : t.label}
                    </button>
                  );
                })}
              </div>

              {/* Settings Content */}
              <div className="min-w-0 flex-1 rounded-lg border border-border bg-card p-4 sm:p-6">
                {tab === "profile" && <ProfileTab />}

                {tab === "general" && (
                  <div className="space-y-6">
                    <div>
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "زبان" : "Language"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">{locale === "fa" ? "زبان دلخواه خود را انتخاب کنید" : "Choose your preferred language"}</p>
                      <Select
                        value={locale}
                        onValueChange={(value) => {
                          const next = value === "fa" ? "fa" : "en";
                          setLocale(next);
                          updatePreferences.mutate({ language: next });
                        }}
                      >
                        <SelectTrigger className="w-full max-w-48">
                          <SelectValue placeholder={locale === "fa" ? "انتخاب زبان" : "Select language"} />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="en">English</SelectItem>
                          <SelectItem value="fa">Persian</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "تم" : "Theme"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">{locale === "fa" ? "ظاهر و رنگ‌بندی" : "Appearance and color scheme"}</p>
                      <Select value={themeMounted ? theme : undefined} disabled={!themeMounted} onValueChange={(v) => setTheme(v)}>
                        <SelectTrigger className="w-full max-w-48">
                          <SelectValue placeholder={locale === "fa" ? "انتخاب تم" : "Select theme"} />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="dark">{locale === "fa" ? "تاریک" : "Dark"}</SelectItem>
                          <SelectItem value="light">{locale === "fa" ? "روشن" : "Light"}</SelectItem>
                          <SelectItem value="system">{locale === "fa" ? "سیستم" : "System"}</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "اعلان‌ها" : "Notifications"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">{locale === "fa" ? "تنظیمات هشدار" : "Alert preferences"}</p>
                      <div className="space-y-2">
                        <label className="flex items-center gap-3 cursor-pointer">
                          <input type="checkbox" defaultChecked className="w-4 h-4 rounded border-border" />
                          <span className="text-sm">{locale === "fa" ? "هشدار صوتی برای درخواست‌های HITL" : "Sound alerts for HITL requests"}</span>
                        </label>
                        <label className="flex items-center gap-3 cursor-pointer">
                          <input type="checkbox" className="w-4 h-4 rounded border-border" />
                          <span className="text-sm">{locale === "fa" ? "اعلان دسکتاپ" : "Desktop notifications"}</span>
                        </label>
                      </div>
                    </div>
                  </div>
                )}

                {tab === "automation" && (
                  <div className="space-y-6">
                    <div>
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "اقدام خودکار" : "Auto-Apply"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">
                        {locale === "fa" ? "ارسال خودکار درخواست برای موقعیت‌های با انطباق بالا" : "Automatically submit applications to high-match jobs"}
                      </p>
                      <label className="flex items-center gap-3 cursor-pointer">
                        <input type="checkbox" className="w-4 h-4 rounded border-border" />
                        <span className="text-sm">{locale === "fa" ? "فعال‌سازی ارسال خودکار" : "Enable auto-apply"}</span>
                      </label>
                    </div>
                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "آستانه انطباق" : "Match Threshold"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">{locale === "fa" ? "حداقل امتیاز انطباق برای ارسال خودکار" : "Minimum match score for auto-apply"}</p>
                      <input type="range" min="50" max="100" defaultValue="80" className="w-full" />
                      <div className="text-xs text-muted-foreground mt-1">80%</div>
                    </div>
                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "منابع شغلی" : "Job Sources"}</h3>
                      <div className="space-y-2 mt-3">
                        {["LinkedIn", "Indeed", "Glassdoor", "Company Sites"].map((s) => (
                          <label key={s} className="flex items-center gap-3 cursor-pointer">
                            <input type="checkbox" defaultChecked={s !== "Glassdoor"} className="w-4 h-4 rounded border-border" />
                            <span className="text-sm">{locale === "fa"
                              ? s === "LinkedIn"
                                ? "لینکدین"
                                : s === "Indeed"
                                  ? "ایندیید"
                                  : s === "Glassdoor"
                                    ? "گلس‌دور"
                                    : "سایت شرکت‌ها"
                              : s}</span>
                          </label>
                        ))}
                      </div>
                    </div>

                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "Feature Flag های runtime" : "Runtime Feature Flags"}</h3>
                      <p className="text-sm text-muted-foreground mb-3">
                        {locale === "fa"
                          ? "کنترل زنده قابلیت‌ها با همگام‌سازی از بک‌اند (`/api/features`)"
                          : "Live feature controls synced from backend (`/api/features`)"}
                      </p>

                      {featuresLoading ? (
                        <div className="space-y-2">
                          <div className="h-12 rounded-md bg-muted animate-pulse" />
                          <div className="h-12 rounded-md bg-muted animate-pulse" />
                        </div>
                      ) : orderedFeatures.length === 0 ? (
                        <div className="text-sm text-muted-foreground">{locale === "fa" ? "هیچ Feature Flagی موجود نیست." : "No feature flags available."}</div>
                      ) : (
                        <div className="space-y-3">
                          {orderedFeatures.map(([name, flag]) => (
                            <div key={name} className="rounded-lg border border-border p-3 space-y-2">
                              <div className="flex items-center justify-between gap-3">
                                <div>
                                  <div className="text-sm font-medium">{name}</div>
                                  <div className="text-xs text-muted-foreground">{flag.description || (locale === "fa" ? "بدون توضیح" : "No description")}</div>
                                </div>
                                <Switch
                                  checked={flag.enabled}
                                  onCheckedChange={(checked) => toggleFeature(name, checked)}
                                  aria-label={locale === "fa" ? `تغییر وضعیت ${name}` : `Toggle ${name}`}
                                />
                              </div>

                              <div className="flex items-center gap-3">
                                <input
                                  type="range"
                                  min={0}
                                  max={100}
                                  value={rollouts[name] ?? flag.rollout_percent}
                                  onChange={(e) =>
                                    setRollouts((prev) => ({
                                      ...prev,
                                      [name]: Number(e.target.value),
                                    }))
                                  }
                                  className="flex-1"
                                />
                                <span className="text-xs font-mono w-12 text-right">
                                  {(rollouts[name] ?? flag.rollout_percent)}%
                                </span>
                                <button
                                  onClick={() => saveRollout(name)}
                                  className="px-2 py-1 text-xs rounded border border-border hover:bg-accent transition-colors"
                                >
                                  {locale === "fa" ? "ذخیره" : "Save"}
                                </button>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {tab === "trust" && (
                  <div className="space-y-4">
                    <TrustCalibrationPanel />
                  </div>
                )}

                {tab === "data" && (
                  <DataTransparencyTab />
                )}

                {tab === "advanced" && (
                  <div className="space-y-6">
                    <div>
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "حالت دیباگ" : "Debug Mode"}</h3>
                      <label className="flex items-center gap-3 cursor-pointer">
                        <input type="checkbox" className="w-4 h-4 rounded border-border" />
                        <span className="text-sm">{locale === "fa" ? "فعال‌سازی لاگ دیباگ" : "Enable debug logging"}</span>
                      </label>
                    </div>
                    <div className="border-t border-border pt-6">
                      <h3 className="font-semibold mb-1">{locale === "fa" ? "اطلاعات سیستم" : "System Info"}</h3>
                      {healthLoading ? (
                        <div className="space-y-2 mt-2">
                          <div className="h-4 w-48 bg-muted rounded animate-pulse" />
                          <div className="h-4 w-36 bg-muted rounded animate-pulse" />
                          <div className="h-4 w-40 bg-muted rounded animate-pulse" />
                        </div>
                      ) : healthError ? (
                        <div className="text-sm text-red-400 mt-2">{locale === "fa" ? "بارگذاری اطلاعات سیستم ناموفق بود" : "Failed to load system info"}</div>
                      ) : (
                        <div className="text-sm space-y-1 mt-2 font-mono">
                          <div className="flex justify-between">
                            <span className="text-muted-foreground">{locale === "fa" ? "وضعیت API" : "API Status"}</span>
                            <span>{health?.status || (locale === "fa" ? "نامشخص" : "unknown")}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-muted-foreground">{locale === "fa" ? "نسخه" : "Version"}</span>
                            <span>{health?.version || "0.1.0"}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-muted-foreground">{locale === "fa" ? "فرانت‌اند" : "Frontend"}</span>
                            <span>Next.js + React</span>
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="border-t border-border pt-6">
                      <MCPPanel />
                    </div>
                  </div>
                )}
              </div>
            </div>
      </div>
    </AppShell>
  );
}

/* Data Transparency Sub-component */
function DataTransparencyTab() {
  const { locale } = useI18n();
  const [confirmAction, setConfirmAction] = React.useState<string | null>(null);
  const deleteData = useDeleteData();
  const resetSkills = useResetSkills();
  const revokeAccess = useRevokeAccess();
  const exportSummary = useExportSummary();

  const dataCategories = [
    { name: locale === "fa" ? "داده‌های آپلودشده" : "Uploaded Data", desc: locale === "fa" ? "رزومه، ترجیحات و تاریخچه شغلی" : "Resumes, preferences, job history", retention: locale === "fa" ? "تا زمان درخواست حذف" : "Until deletion requested", items: "N/A" },
    { name: locale === "fa" ? "مهارت‌های یادگرفته‌شده" : "Learned Skills", desc: locale === "fa" ? "الگوهای استخراج‌شده از اجرای موفق تسک‌ها" : "Patterns from successful task executions", retention: locale === "fa" ? "۹۰ روز بدون فعالیت" : "90 days of inactivity", items: "N/A" },
    { name: locale === "fa" ? "سیاست‌های فعال" : "Active Policies", desc: locale === "fa" ? "قواعد مشتق‌شده از جریان‌های کاری موفق" : "Rules derived from successful workflows", retention: locale === "fa" ? "۹۰ روز بدون فعالیت" : "90 days of inactivity", items: "N/A" },
    { name: locale === "fa" ? "آرتیفکت‌های موقت" : "Temporary Artifacts", desc: locale === "fa" ? "اسکرین‌شات، لاگ اجرا و تریس" : "Screenshots, execution logs, traces", retention: locale === "fa" ? "۷ روز" : "7 days", items: "N/A" },
    { name: locale === "fa" ? "اعتبارنامه‌ها و اسرار" : "Credentials & Secrets", desc: locale === "fa" ? "توکن‌های ورود و API Key ها (رمزنگاری‌شده)" : "Login tokens, API keys (encrypted)", retention: locale === "fa" ? "تا زمان لغو دسترسی" : "Until revoked", items: "N/A" },
  ];

  const handleAction = (action: string) => {
    setConfirmAction(action);
  };

  const executeAction = () => {
    if (confirmAction === "delete") {
      deleteData.mutate("all");
    } else if (confirmAction === "reset") {
      resetSkills.mutate();
    } else if (confirmAction === "revoke") {
      revokeAccess.mutate();
    } else if (confirmAction === "export") {
      exportSummary.mutate();
    }
    setConfirmAction(null);
  };

  return (
    <div className="space-y-6">
      <h3 className="font-semibold">{locale === "fa" ? "شفافیت داده" : "Data Transparency"}</h3>
      <p className="text-sm text-muted-foreground">
        {locale === "fa" ? "ببینید ARIA از چه داده‌ای استفاده می‌کند، چه‌قدر نگه می‌دارد و چه کنترل‌هایی دارید." : "Understand what data ARIA uses, how long it is kept, and your controls."}
      </p>

      {/* Data Categories */}
      <div className="space-y-3">
        {dataCategories.map((cat, i) => (
          <div key={i} className="rounded-lg border border-border p-3">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-medium">{cat.name}</h4>
              <span className="text-[10px] text-muted-foreground/60 font-mono">{cat.items}</span>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">{cat.desc}</p>
            <p className="text-[11px] text-muted-foreground/50 mt-1">{locale === "fa" ? "مدت نگهداری" : "Retained for"}: {cat.retention}</p>
          </div>
        ))}
      </div>

      {/* What Cannot Be Deleted */}
      <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3">
        <h4 className="text-sm font-medium text-amber-400 mb-1">{locale === "fa" ? "چه چیزی قابل حذف نیست" : "What Cannot Be Deleted"}</h4>
        <p className="text-xs text-muted-foreground">
          {locale === "fa"
            ? "لاگ‌های ممیزی برای انطباق نگه‌داری می‌شوند اما اطلاعات شخصی از آن‌ها حذف می‌شود. حذف کامل ممکن نیست اما داده هویتی ندارند."
            : "Audit logs are retained for compliance but are redacted (personal data removed). They cannot be fully deleted but contain no identifying information."}
        </p>
      </div>

      {/* Actions */}
      <div className="space-y-2">
        <h4 className="text-sm font-semibold">{locale === "fa" ? "کنترل‌های شما" : "Your Controls"}</h4>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => handleAction("delete")} className="px-3 py-1.5 text-sm bg-red-500/10 text-red-400 border border-red-500/20 rounded-md hover:bg-red-500/20 transition-colors">
            {locale === "fa" ? "حذف داده‌های من" : "Delete My Data"}
          </button>
          <button onClick={() => handleAction("reset")} className="px-3 py-1.5 text-sm bg-amber-500/10 text-amber-400 border border-amber-500/20 rounded-md hover:bg-amber-500/20 transition-colors">
            {locale === "fa" ? "بازنشانی مهارت‌ها" : "Reset Skills"}
          </button>
          <button onClick={() => handleAction("revoke")} className="px-3 py-1.5 text-sm bg-red-500/10 text-red-400 border border-red-500/20 rounded-md hover:bg-red-500/20 transition-colors">
            {locale === "fa" ? "لغو دسترسی" : "Revoke Access"}
          </button>
          <button onClick={() => handleAction("export")} className="px-3 py-1.5 text-sm bg-secondary border border-border rounded-md hover:bg-secondary/80 transition-colors">
            {locale === "fa" ? "خروجی خلاصه" : "Export Summary"}
          </button>
        </div>
      </div>

      {/* Confirmation Dialog */}
      {confirmAction && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-card border border-border rounded-lg p-6 max-w-sm mx-4">
            <h3 className="font-semibold mb-2">
              {confirmAction === "delete" && (locale === "fa" ? "حذف همه داده‌ها؟" : "Delete All Data?")}
              {confirmAction === "reset" && (locale === "fa" ? "بازنشانی همه مهارت‌ها؟" : "Reset All Skills?")}
              {confirmAction === "revoke" && (locale === "fa" ? "لغو تمام دسترسی‌ها؟" : "Revoke All Access?")}
              {confirmAction === "export" && (locale === "fa" ? "خروجی خلاصه داده‌ها؟" : "Export Data Summary?")}
            </h3>
            <p className="text-sm text-muted-foreground mb-4">
              {confirmAction === "delete" && (locale === "fa" ? "این کار همه داده‌های آپلودی، مهارت‌های یادگرفته‌شده و آرتیفکت‌ها را دائمی حذف می‌کند." : "This will permanently delete all your uploaded data, learned skills, and artifacts. This action cannot be undone.")}
              {confirmAction === "reset" && (locale === "fa" ? "این کار همه مهارت‌ها و سیاست‌های یادگرفته‌شده را حذف می‌کند." : "This will remove all learned skills and policies. ARIA will need to re-learn from scratch.")}
              {confirmAction === "revoke" && (locale === "fa" ? "این کار تمام اعتبارنامه‌ها و API tokenهای ذخیره‌شده را لغو می‌کند." : "This will revoke all saved credentials and API tokens. You will need to re-authenticate.")}
              {confirmAction === "export" && (locale === "fa" ? "این کار یک خلاصه از داده‌های شما در ARIA تولید می‌کند." : "This will generate a summary of all data ARIA has about you.")}
            </p>
            <div className="flex gap-2 justify-end">
              <button onClick={() => setConfirmAction(null)} className="px-3 py-1.5 text-sm bg-secondary rounded-md hover:bg-secondary/80 transition-colors">
                {locale === "fa" ? "انصراف" : "Cancel"}
              </button>
              <button
                onClick={executeAction}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  confirmAction === "export"
                    ? "bg-primary text-primary-foreground hover:bg-primary/90"
                    : "bg-red-500 text-white hover:bg-red-600"
                }`}
              >
                {confirmAction === "export"
                  ? (locale === "fa" ? "خروجی" : "Export")
                  : (locale === "fa" ? "تأیید" : "Confirm")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/* Profile Tab */
function ProfileTab() {
  const { locale, formatNumber } = useI18n();
  const [resumeStatus, setResumeStatus] = React.useState<string | null>(null);
  const fileRef = React.useRef<HTMLInputElement>(null);
  const userContext = useUserContext();
  const uploadResume = useUploadResume();

  const profile = userContext.data?.profile;
  const prefs = userContext.data?.preferences;

  const handleFileUpload = () => {
    const file = fileRef.current?.files?.[0];
    if (file) {
      uploadResume.mutate(file);
      setResumeStatus(locale === "fa" ? "در حال پردازش..." : "Parsing...");
    }
  };

  return (
    <div className="space-y-6">
      <h3 className="font-semibold">{locale === "fa" ? "پروفایل و رزومه" : "Profile & Resume"}</h3>

      {/* Resume Upload */}
      <div className="rounded-lg border border-dashed border-border p-4">
        <div className="flex items-center gap-3 mb-3">
          <Upload className="w-5 h-5 text-muted-foreground" />
          <div>
            <div className="text-sm font-medium">{locale === "fa" ? "آپلود رزومه" : "Upload Resume"}</div>
            <div className="text-xs text-muted-foreground">{locale === "fa" ? "PDF یا DOCX. مهارت و سابقه به‌صورت خودکار استخراج می‌شود." : "PDF or DOCX. Skills and experience will be extracted automatically."}</div>
          </div>
        </div>
        <div className="flex gap-2">
          <input ref={fileRef} type="file" accept=".pdf,.docx,.doc,.txt" className="text-sm file:mr-2 file:py-1 file:px-3 file:rounded file:border-0 file:bg-primary/10 file:text-primary file:text-xs" />
          <button onClick={handleFileUpload} disabled={uploadResume.isPending} className="px-3 py-1 text-xs bg-primary text-primary-foreground rounded hover:bg-primary/90 disabled:opacity-40">
            {uploadResume.isPending
              ? (locale === "fa" ? "در حال پردازش..." : "Parsing...")
              : (locale === "fa" ? "تحلیل رزومه" : "Parse Resume")}
          </button>
        </div>
        {resumeStatus && <div className="text-xs text-muted-foreground mt-2">{resumeStatus}</div>}
      </div>

      {/* Profile Display */}
      {profile ? (
        <div className="space-y-4">
          <div className="rounded-lg border border-border p-4">
            <div className="text-lg font-semibold">{profile.display_name}</div>
            {profile.headline && <div className="text-sm text-muted-foreground">{profile.headline}</div>}
          </div>

          {/* Skills */}
          {profile.skills && profile.skills.length > 0 && (
            <div>
              <h4 className="text-sm font-medium mb-2">{locale === "fa" ? "مهارت‌ها" : "Skills"} ({formatNumber(profile.skills.length)})</h4>
              <div className="flex flex-wrap gap-1.5">
                {profile.skills.slice(0, 20).map((s) => (
                  <span key={s.name} className={`text-xs px-2 py-0.5 rounded-full border ${s.level === "expert" ? "bg-primary/10 text-primary border-primary/30" : s.level === "advanced" ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/30" : "bg-secondary border-border"}`}>
                    {s.name}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Experience */}
          {profile.experience && profile.experience.length > 0 && (
            <div>
              <h4 className="text-sm font-medium mb-2 flex items-center gap-1.5"><Briefcase className="w-3.5 h-3.5" /> {locale === "fa" ? "سوابق شغلی" : "Experience"}</h4>
              <div className="space-y-2">
                {profile.experience.map((exp, i) => (
                  <div key={i} className="text-sm border-l-2 border-primary/30 pl-3">
                    <div className="font-medium">{exp.title}</div>
                    <div className="text-xs text-muted-foreground">{exp.company} | {exp.start_date} - {exp.end_date || (locale === "fa" ? "اکنون" : "Present")}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Education */}
          {profile.education && profile.education.length > 0 && (
            <div>
              <h4 className="text-sm font-medium mb-2">{locale === "fa" ? "تحصیلات" : "Education"}</h4>
              {profile.education.map((edu, i) => (
                <div key={i} className="text-sm text-muted-foreground">
                  {edu.degree} - {edu.institution}
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="text-center py-8 text-muted-foreground">
          <User className="w-10 h-10 mx-auto mb-2 opacity-30" />
          <div className="text-sm">{locale === "fa" ? "هنوز پروفایلی وجود ندارد. رزومه را آپلود کنید." : "No profile yet. Upload your resume to get started."}</div>
        </div>
      )}

      {/* Current Preferences Summary */}
      {prefs && (
        <div className="rounded-lg border border-border p-4">
          <h4 className="text-sm font-medium mb-2">{locale === "fa" ? "ترجیحات" : "Preferences"}</h4>
          <div className="grid grid-cols-3 gap-3 text-xs">
            <div><span className="text-muted-foreground">{locale === "fa" ? "زبان" : "Language"}:</span> {prefs.language}</div>
            <div><span className="text-muted-foreground">{locale === "fa" ? "سبک" : "Style"}:</span> {prefs.response_style}</div>
            <div><span className="text-muted-foreground">{locale === "fa" ? "آستانه ارسال خودکار" : "Auto-apply"}:</span> {prefs.auto_apply_threshold}+</div>
          </div>
        </div>
      )}
    </div>
  );
}
