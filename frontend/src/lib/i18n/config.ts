export const locales = ["en", "fa"] as const;
export type Locale = (typeof locales)[number];

export const defaultLocale: Locale = "en";

export interface LocaleConfig {
  name: string;
  nativeName: string;
  direction: "ltr" | "rtl";
  font: string;
  calendar: "gregorian" | "jalali";
  numberSystem: "latn" | "arabext";
}

export const localeConfigs: Record<Locale, LocaleConfig> = {
  en: {
    name: "English",
    nativeName: "English",
    direction: "ltr",
    font: "Inter",
    calendar: "gregorian",
    numberSystem: "latn",
  },
  fa: {
    name: "Persian",
    nativeName: "\u0641\u0627\u0631\u0633\u06cc",
    direction: "rtl",
    font: "Vazirmatn",
    calendar: "jalali",
    numberSystem: "arabext",
  },
};

export function getLocaleConfig(locale: string): LocaleConfig {
  return localeConfigs[locale as Locale] || localeConfigs.en;
}

export function isRTL(locale: string): boolean {
  return getLocaleConfig(locale).direction === "rtl";
}
