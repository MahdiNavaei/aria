/**
 * Number formatting utilities.
 * Supports Latin (EN) and Persian/Arabic-Extended (FA) numeral systems.
 */

const persianDigits = [
  "\u06F0", "\u06F1", "\u06F2", "\u06F3", "\u06F4",
  "\u06F5", "\u06F6", "\u06F7", "\u06F8", "\u06F9",
];

/**
 * Convert a number or string of digits to Persian numerals.
 */
export function toPersianNumber(value: number | string): string {
  return String(value).replace(/[0-9]/g, (d) => persianDigits[parseInt(d)]);
}

/**
 * Format a number with locale-appropriate numerals and separators.
 */
export function formatNumber(value: number, locale: string = "en"): string {
  if (locale === "fa") {
    return toPersianNumber(value.toLocaleString("en-US"));
  }
  return value.toLocaleString("en-US");
}

/**
 * Format a percentage value.
 */
export function formatPercent(value: number, locale: string = "en"): string {
  const formatted = `${Math.round(value * 10) / 10}%`;
  if (locale === "fa") {
    return toPersianNumber(formatted) + "\u066A";
  }
  return formatted;
}

/**
 * Format a duration in seconds to human-readable format.
 */
export function formatDuration(seconds: number, locale: string = "en"): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);

  const parts: string[] = [];
  if (h > 0) parts.push(`${h}h`);
  if (m > 0) parts.push(`${m}m`);
  if (s > 0 || parts.length === 0) parts.push(`${s}s`);

  const result = parts.join(" ");
  return locale === "fa" ? toPersianNumber(result) : result;
}
