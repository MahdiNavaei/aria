"use client";

import { useEffect } from "react";
import type { ReactNode } from "react";
import { useUIStore } from "@/stores/ui-store";

const LOCALE_STORAGE_KEY = "aria_locale";

export function LocaleProvider({ children }: { children: ReactNode }) {
  const locale = useUIStore((state) => state.locale);
  const setLocale = useUIStore((state) => state.setLocale);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    const stored = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    if (stored === "en" || stored === "fa") {
      setLocale(stored);
    }
  }, [setLocale]);

  useEffect(() => {
    if (typeof document === "undefined") {
      return;
    }
    const dir = locale === "fa" ? "rtl" : "ltr";
    document.documentElement.lang = locale;
    document.documentElement.dir = dir;
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  }, [locale]);

  return <>{children}</>;
}
