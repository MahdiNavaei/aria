"use client";

import React, { useState } from "react";
import { cn } from "@/lib/utils";
import {
  Rocket, Shield, User, Briefcase,
  CheckCircle, X, ArrowRight,
} from "lucide-react";
import { useI18n } from "@/lib/i18n/client";

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

interface OnboardingStep {
  id: string;
  title: string;
  description: string;
  icon: React.ReactNode;
  required: boolean;
  content: React.ReactNode;
  primaryAction: string;
  secondaryAction?: string;
}

interface OnboardingModalProps {
  onComplete: () => void;
  onDismiss: () => void;
}

/* ------------------------------------------------------------------ */
/* Step definitions                                                     */
/* ------------------------------------------------------------------ */

type OnboardingLocale = "en" | "fa";

function buildSteps(locale: OnboardingLocale): OnboardingStep[] {
  const isFa = locale === "fa";

  return [
    {
      id: "welcome",
      title: isFa ? "به ARIA خوش آمدید" : "Welcome to ARIA",
      description: isFa ? "دستیار هوشمند شما برای درخواست شغلی" : "Your AI-powered job application assistant",
      icon: <Rocket className="w-8 h-8 text-primary" />,
      required: false,
      primaryAction: isFa ? "شروع کنیم" : "Get Started",
      secondaryAction: isFa ? "رد کردن راهنما" : "Skip Tour",
      content: (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {isFa
              ? "ARIA کمک می‌کند شغل‌های مناسب را پیدا کنید و با نظارت انسانی در هر مرحله درخواست بدهید."
              : "ARIA helps you find and apply to jobs intelligently, with human oversight at every step."}
          </p>
          <ul className="space-y-2">
            {[
              isFa ? "تطبیق هوشمند شغل بر اساس مهارت‌ها" : "Smart job matching based on your skills",
              isFa ? "تکمیل خودکار فرم‌ها با Vision AI" : "Automated form filling with vision AI",
              isFa ? "تصمیم نهایی همیشه با شماست (HITL)" : "You always have the final say (HITL)",
              isFa ? "یادگیری و بهبود بر اساس بازخورد شما" : "Learns and improves from your feedback",
            ].map((bullet, index) => (
              <li key={index} className="flex items-center gap-2 text-sm">
                <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>{bullet}</span>
              </li>
            ))}
          </ul>
        </div>
      ),
    },
    {
      id: "safety_intro",
      title: isFa ? "ایمنی و اعتماد" : "Safety & Trust",
      description: isFa ? "چطور ARIA کنترل را در اختیار شما نگه می‌دارد" : "How ARIA keeps you in control",
      icon: <Shield className="w-8 h-8 text-emerald-400" />,
      required: true,
      primaryAction: isFa ? "متوجه شدم" : "I Understand",
      content: (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {isFa
              ? "ARIA با ایمنی به‌عنوان یک اصل کلیدی طراحی شده است:"
              : "ARIA is designed with safety as a core principle:"}
          </p>
          <ul className="space-y-3">
            {[
              {
                icon: "🛡️",
                text: isFa
                  ? "ARIA در کارهای حساس بدون اجازه شما عمل نمی‌کند"
                  : "ARIA never acts without your permission on sensitive tasks",
              },
              {
                icon: "👁️",
                text: isFa
                  ? "همه اقدامات ثبت می‌شوند و در لاگ فعالیت قابل مشاهده‌اند"
                  : "All actions are logged and visible in the Activity Log",
              },
              {
                icon: "⏸️",
                text: isFa
                  ? "هر زمان بخواهید می‌توانید تسک را متوقف یا مکث کنید"
                  : "You can pause or stop any task at any time",
              },
              {
                icon: "🔒",
                text: isFa
                  ? "داده‌های شما رمزگذاری می‌شود و کنترل نگه‌داری آن با شماست"
                  : "Your data is encrypted and you control what is kept",
              },
            ].map((item, index) => (
              <li key={index} className="flex items-start gap-3 text-sm">
                <span className="text-lg shrink-0">{item.icon}</span>
                <span>{item.text}</span>
              </li>
            ))}
          </ul>
          <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3 text-xs text-amber-400">
            {isFa
              ? "این مرحله قابل رد کردن نیست. درک اصول ایمنی الزامی است."
              : "This step cannot be skipped. Understanding safety is required."}
          </div>
        </div>
      ),
    },
    {
      id: "profile_setup",
      title: isFa ? "پروفایل سریع" : "Quick Profile",
      description: isFa ? "به ARIA کمک کنید ترجیحات شما را بشناسد" : "Help ARIA understand your preferences",
      icon: <User className="w-8 h-8 text-blue-400" />,
      required: false,
      primaryAction: isFa ? "ادامه" : "Continue",
      secondaryAction: isFa ? "فعلاً رد کن" : "Skip for Now",
      content: (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {isFa
              ? "دنبال چه نوع موقعیت‌هایی هستید؟ (بعداً در تنظیمات قابل تغییر است)"
              : "What type of roles are you looking for? (You can change this later in Settings)"}
          </p>
          <div className="grid grid-cols-2 gap-2">
            {[
              { id: "frontend", label: isFa ? "توسعه‌دهنده فرانت‌اند" : "Frontend Dev", icon: "💻" },
              { id: "backend", label: isFa ? "توسعه‌دهنده بک‌اند" : "Backend Dev", icon: "⚙️" },
              { id: "fullstack", label: isFa ? "فول‌استک" : "Full Stack", icon: "🔄" },
              { id: "data", label: isFa ? "داده/یادگیری ماشین" : "Data/ML", icon: "📊" },
              { id: "devops", label: isFa ? "DevOps/SRE" : "DevOps/SRE", icon: "🚀" },
              { id: "other", label: isFa ? "سایر" : "Other", icon: "📋" },
            ].map((option) => (
              <button
                key={option.id}
                className="flex items-center gap-2 p-3 rounded-lg border border-border hover:border-primary/30 hover:bg-primary/5 transition-colors text-sm"
              >
                <span>{option.icon}</span>
                <span>{option.label}</span>
              </button>
            ))}
          </div>
        </div>
      ),
    },
    {
      id: "first_task",
      title: isFa ? "اولین تسک شما" : "Your First Task",
      description: isFa ? "یک دمو سریع با کمک ARIA" : "Let ARIA help you with a quick demo",
      icon: <Briefcase className="w-8 h-8 text-amber-400" />,
      required: false,
      primaryAction: isFa ? "شروع اولین تسک" : "Start First Task",
      secondaryAction: isFa ? "خودم بررسی می‌کنم" : "I'll Explore on My Own",
      content: (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {isFa ? "برای شروع با ARIA این مراحل را انجام دهید:" : "Ready to try ARIA? Here is how to start:"}
          </p>
          <div className="space-y-3">
            {[
              { step: "1", text: isFa ? "به داشبورد بروید و یک هدف وارد کنید" : "Go to the Dashboard and type a goal" },
              { step: "2", text: isFa ? "ARIA برنامه می‌سازد و اجرا را شروع می‌کند" : "ARIA will create a plan and start executing" },
              { step: "3", text: isFa ? "نمای مرورگر زنده و لاگ فعالیت را دنبال کنید" : "Watch the live browser view and activity log" },
              { step: "4", text: isFa ? "هنگام نیاز، به درخواست‌های HITL پاسخ دهید" : "Respond to HITL requests when ARIA needs your input" },
            ].map((item) => (
              <div key={item.step} className="flex items-center gap-3">
                <div className="w-6 h-6 rounded-full bg-primary/10 text-primary flex items-center justify-center text-xs font-bold shrink-0">
                  {item.step}
                </div>
                <span className="text-sm">{item.text}</span>
              </div>
            ))}
          </div>
          <div className="rounded-lg border border-blue-500/20 bg-blue-500/5 p-3 text-xs text-blue-400">
            {isFa
              ? "نکته: هر زمان می‌توانید تسک را متوقف کرده و از ARIA در چت سوال بپرسید."
              : "Tip: You can always pause and ask ARIA questions via chat."}
          </div>
        </div>
      ),
    },
  ];
}

/* ------------------------------------------------------------------ */
/* Component                                                           */
/* ------------------------------------------------------------------ */

export function OnboardingModal({ onComplete, onDismiss }: OnboardingModalProps) {
  const { locale } = useI18n();
  const steps = buildSteps(locale === "fa" ? "fa" : "en");
  const [currentIndex, setCurrentIndex] = useState(0);

  const step = steps[currentIndex];
  const isLast = currentIndex === steps.length - 1;
  const progress = ((currentIndex + 1) / steps.length) * 100;

  const handlePrimary = () => {
    if (isLast) {
      onComplete();
    } else {
      setCurrentIndex((i) => i + 1);
    }
  };

  const handleSecondary = () => {
    if (step.required) return; // Cannot skip required steps
    if (isLast) {
      onComplete();
    } else {
      setCurrentIndex((i) => i + 1);
    }
  };

  return (
    <div className="fixed inset-0 z-[900] flex items-center justify-center bg-black/70 backdrop-blur-sm">
      <div className="relative w-full max-w-lg bg-card border border-border rounded-xl shadow-2xl overflow-hidden mx-4">
        {/* Progress bar */}
        <div className="h-1 bg-muted">
          <div
            className="h-full bg-primary transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>

        {/* Header */}
        <div className="flex items-center gap-4 p-6 pb-4">
          <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
            {step.icon}
          </div>
          <div className="flex-1">
            <h2 className="text-lg font-semibold">{step.title}</h2>
            <p className="text-xs text-muted-foreground">{step.description}</p>
          </div>
          <button
            onClick={onDismiss}
            className="p-1 rounded text-muted-foreground hover:text-foreground transition-colors"
            aria-label={locale === "fa" ? "بستن راهنمای شروع" : "Dismiss onboarding"}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Step indicator */}
        <div className="flex items-center gap-1.5 px-6 mb-4">
          {steps.map((s, i) => (
            <div
              key={s.id}
              className={cn(
                "h-1 flex-1 rounded-full transition-colors",
                i < currentIndex ? "bg-primary" :
                i === currentIndex ? "bg-primary/60" :
                "bg-muted"
              )}
            />
          ))}
        </div>

        {/* Content */}
        <div className="px-6 pb-4 min-h-[200px]">
          {step.content}
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between p-6 pt-4 border-t border-border">
          <div className="text-xs text-muted-foreground">
            {locale === "fa"
              ? `مرحله ${currentIndex + 1} از ${steps.length}`
              : `Step ${currentIndex + 1} of ${steps.length}`}
            {step.required && <span className="text-amber-400 ml-2">{locale === "fa" ? "(الزامی)" : "(required)"}</span>}
          </div>
          <div className="flex gap-2">
            {step.secondaryAction && !step.required && (
              <button
                onClick={handleSecondary}
                className="px-4 py-2 text-sm text-muted-foreground hover:text-foreground transition-colors"
              >
                {step.secondaryAction}
              </button>
            )}
            <button
              onClick={handlePrimary}
              className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 transition-colors"
            >
              {step.primaryAction}
              {!isLast && <ArrowRight className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
