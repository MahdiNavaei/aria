/**
 * Performance monitoring for ARIA Frontend.
 * Reports Core Web Vitals and custom metrics.
 */

interface WebVitalMetric {
  name: string;
  value: number;
  label: string;
  id: string;
}

// Performance budget thresholds (from phase-extra-01 spec)
const BUDGETS = {
  LCP: 1500,   // Largest Contentful Paint: < 1.5s
  FID: 50,     // First Input Delay: < 50ms
  CLS: 0.05,   // Cumulative Layout Shift: < 0.05
  INP: 100,    // Interaction to Next Paint: < 100ms
  TTFB: 200,   // Time to First Byte: < 200ms
};

export function reportWebVitals(metric: WebVitalMetric): void {
  const budget = BUDGETS[metric.name as keyof typeof BUDGETS];

  if (budget !== undefined && metric.value > budget) {
    console.warn(
      `[Performance] ${metric.name} exceeded budget: ${Math.round(metric.value)}ms (budget: ${budget}ms)`
    );
  }

  // Log in development
  if (process.env.NODE_ENV === "development") {
    console.debug(
      `[Web Vital] ${metric.name}: ${Math.round(metric.value)}${metric.name === "CLS" ? "" : "ms"} (${metric.label})`
    );
  }

  // In production, send to backend analytics
  if (process.env.NODE_ENV === "production" && typeof navigator !== "undefined" && navigator.sendBeacon) {
    const body = JSON.stringify({
      name: metric.name,
      value: metric.value,
      label: metric.label,
      id: metric.id,
      url: window.location.pathname,
      timestamp: Date.now(),
    });

    try {
      navigator.sendBeacon("/api/metrics/web-vitals", body);
    } catch {
      // Silently fail - metrics are best-effort
    }
  }
}

/**
 * Track a custom performance mark.
 */
export function markPerformance(name: string): void {
  if (typeof performance !== "undefined") {
    performance.mark(`aria-${name}`);
  }
}

/**
 * Measure time between two marks.
 */
export function measurePerformance(name: string, startMark: string, endMark: string): number | null {
  if (typeof performance === "undefined") return null;

  try {
    performance.measure(`aria-${name}`, `aria-${startMark}`, `aria-${endMark}`);
    const entries = performance.getEntriesByName(`aria-${name}`);
    return entries.length > 0 ? entries[entries.length - 1].duration : null;
  } catch {
    return null;
  }
}
