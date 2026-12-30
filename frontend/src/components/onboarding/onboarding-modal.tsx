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
              ? "ARIA یک نسخه پیش‌نمایش اتوماسیون محلی است. پیش از اجرا، بک‌اند و مدل را تنظیم کنید و اقدام‌های حساس را بررسی کنید."
              : "ARIA is a local-first automation preview. Configure your backend and model before running tasks, and review sensitive actions."}
          </p>
          <ul className="space-y-2">
            {[
              isFa ? "تطبیق هوشمند شغل بر اساس مهارت‌ها" : "Job matching with your configured profile",
              isFa ? "تکمیل خودکار فرم‌ها با Vision AI" : "Vision-assisted form interaction for supported workflows",
              isFa ? "بررسی اقدام‌های حساس پشتیبانی‌شده از طریق HITL" : "Review supported sensitive actions via HITL",
              isFa ? "بررسی بازخورد و سوابق یادگیری" : "Review feedback and learning records",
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
                  ? "پیش از تأیید اقدام‌های حساس، درخواست‌های مجوز را بررسی کنید."
                  : "Review approval requests before authorizing sensitive actions.",
              },
              {
                icon: "👁️",
                text: isFa
                  ? "سوابق اجرای موجود را در لاگ فعالیت بررسی کنید."
                  : "Inspect available execution records in the Activity Log.",
              },
              {
                icon: "⏸️",
                text: isFa
                  ? "در صورت پشتیبانی، از کنترل‌های مکث و توقف استفاده کنید."
                  : "Use the pause and stop controls where supported.",
              },
              {
                icon: "🔒",
                text: isFa
                  ? "داده‌های حساس را محلی نگه دارید و تنظیمات استقرار و نگه‌داری داده را بررسی کنید."
                  : "Keep sensitive data local; review your deployment and data-retention settings.",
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
          <div className="rounded-lg border border-border bg-muted/30 p-4 text-sm">
            {isFa ? "برای ثبت واقعی ترجیحات و رزومه، بخش تنظیمات ← پروفایل را باز کنید." : "To save your actual preferences and résumé, open Settings → Profile."}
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
      primaryAction: isFa ? "پایان راهنما" : "Finish tour",
      secondaryAction: isFa ? "خودم بررسی می‌کنم" : "I'll Explore on My Own",
      content: (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {isFa ? "برای شروع با ARIA این مراحل را انجام دهید:" : "Ready to try ARIA? Here is how to start:"}
          </p>
          <div className="space-y-3">
            {[
              { step: "1", text: isFa ? "به داشبورد بروید و یک هدف وارد کنید" : "Go to the Dashboard and type a goal" },
              { step: "2", text: isFa ? "با اتصال بک‌اند، ARIA می‌تواند تسک‌های پشتیبانی‌شده را برنامه‌ریزی و اجرا کند" : "With the backend connected, ARIA can plan and execute supported tasks" },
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
              ? "نکته: پیش از شروع، سلامت سیستم و قابلیت‌های قابل دسترسی را بررسی کنید."
              : "Tip: Check system health and available capabilities before starting."}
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
      <div role="dialog" aria-modal="true" aria-label={step.title} className="relative w-full max-w-lg max-h-[calc(100dvh-2rem)] overflow-y-auto bg-card border border-border rounded-xl shadow-2xl mx-4">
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
            disabled={currentIndex <= 1}
            className="p-1 rounded text-muted-foreground hover:text-foreground transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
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
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between p-4 sm:p-6 sm:pt-4 border-t border-border">
          <div className="text-xs text-muted-foreground">
            {locale === "fa"
              ? `مرحله ${currentIndex + 1} از ${steps.length}`
              : `Step ${currentIndex + 1} of ${steps.length}`}
            {step.required && <span className="text-amber-400 ml-2">{locale === "fa" ? "(الزامی)" : "(required)"}</span>}
          </div>
          <div className="flex flex-wrap justify-end gap-2">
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
