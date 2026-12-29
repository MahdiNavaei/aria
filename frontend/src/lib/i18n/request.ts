/**
 * next-intl request configuration.
 * This file provides the locale and messages for Server Components.
 * Currently a placeholder - full i18n routing ([locale]) can be added later.
 */

import { defaultLocale, type Locale } from "./config";

export function getRequestLocale(): Locale {
  // In a full i18n setup, this would read from the URL path segment
  // For now, return the default locale
  return defaultLocale;
}

export async function getMessages(locale: Locale = defaultLocale) {
  try {
    const messages = await import(`@/messages/${locale}.json`);
    return messages.default;
  } catch {
    // Fallback to English
    const messages = await import("@/messages/en.json");
    return messages.default;
  }
}
