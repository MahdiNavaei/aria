"use client";

import { useCallback } from "react";
import enMessages from "@/messages/en.json";
import faMessages from "@/messages/fa.json";
import { getLocaleConfig, type Locale } from "@/lib/i18n/config";
import { useUIStore } from "@/stores/ui-store";

type MessageTree = Record<string, unknown>;
type MessageParams = Record<string, string | number>;

const catalogs: Record<Locale, MessageTree> = {
  en: enMessages as MessageTree,
  fa: faMessages as MessageTree,
};

function getByPath(tree: MessageTree, key: string): unknown {
  return key.split(".").reduce<unknown>((acc, segment) => {
    if (!acc || typeof acc !== "object") {
      return undefined;
    }
    return (acc as Record<string, unknown>)[segment];
  }, tree);
}

function formatTemplate(template: string, params?: MessageParams): string {
  if (!params) {
    return template;
  }
  return template.replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = params[name];
    return value === undefined ? `{${name}}` : String(value);
  });
}

export function translate(
  locale: Locale,
  key: string,
  fallback: string,
  params?: MessageParams,
): string {
  const catalog = catalogs[locale] || catalogs.en;
  const resolved = getByPath(catalog, key);
  if (typeof resolved !== "string") {
    return formatTemplate(fallback, params);
  }
  return formatTemplate(resolved, params);
}

export function useI18n() {
  const locale = useUIStore((state) => state.locale);
  const setLocale = useUIStore((state) => state.setLocale);

  const t = useCallback(
    (key: string, fallback: string, params?: MessageParams) => translate(locale, key, fallback, params),
    [locale],
  );

  const toggleLocale = useCallback(() => {
    setLocale(locale === "en" ? "fa" : "en");
  }, [locale, setLocale]);

  const formatNumber = useCallback(
    (value: number): string =>
      value.toLocaleString(locale === "fa" ? "fa-IR" : "en-US"),
    [locale],
  );

  const formatPercent = useCallback(
    (value: number): string =>
      `${value.toLocaleString(locale === "fa" ? "fa-IR" : "en-US", {
        minimumFractionDigits: value % 1 === 0 ? 0 : 1,
        maximumFractionDigits: 1,
      })}%`,
    [locale],
  );

  const formatRelativeTime = useCallback(
    (input: string | number | Date): string => {
      const now = Date.now();
      const ts =
        input instanceof Date
          ? input.getTime()
          : typeof input === "number"
            ? input
            : new Date(input).getTime();

      if (!Number.isFinite(ts)) {
        return String(input);
      }

      const diffMs = now - ts;
      const minute = 60_000;
      const hour = 60 * minute;
      const day = 24 * hour;

      if (diffMs < minute) {
        return t("time.just_now", locale === "fa" ? "همین حالا" : "just now");
      }
      if (diffMs < hour) {
        const value = Math.floor(diffMs / minute);
        return locale === "fa" ? `${formatNumber(value)} دقیقه پیش` : `${value}m ago`;
      }
      if (diffMs < day) {
        const value = Math.floor(diffMs / hour);
        return locale === "fa" ? `${formatNumber(value)} ساعت پیش` : `${value}h ago`;
      }
      const value = Math.floor(diffMs / day);
      return locale === "fa" ? `${formatNumber(value)} روز پیش` : `${value}d ago`;
    },
    [formatNumber, locale, t],
  );

  return {
    locale,
    direction: getLocaleConfig(locale).direction,
    setLocale,
    toggleLocale,
    formatNumber,
    formatPercent,
    formatRelativeTime,
    t,
  };
}
