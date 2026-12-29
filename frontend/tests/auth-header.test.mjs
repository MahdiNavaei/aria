import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, it, expect, vi } from "vitest";

vi.mock("next/navigation", () => ({ usePathname: () => "/tasks" }));
vi.mock("next-themes", () => ({ useTheme: () => ({ theme: "dark", setTheme: vi.fn() }) }));
vi.mock("@/components/auth/api-auth-gate", () => ({
  useLocalAuth: () => ({ principal: "example-local-user", signOut: vi.fn() }),
}));
const active = vi.hoisted(() => ({ locale: "en" }));
vi.mock("@/lib/i18n/client", () => ({
  useI18n: () => ({
    locale: active.locale, toggleLocale: vi.fn(), t: (_key, fallback) => fallback,
  }),
}));

import { TopBar } from "../src/components/layout/top-bar";

describe("local authentication in the top bar", () => {
  for (const [locale, label] of [["en", "Sign out"], ["fa", "خروج از حساب"]]) {
    it(`renders an accessible account action in the header (${locale})`, () => {
      active.locale = locale;
      const html = renderToStaticMarkup(React.createElement(TopBar, {
        navigationOpen: false, onToggleNavigation: vi.fn(),
      }));
      expect(html).toMatch(/^<header\b/);
      expect(html).toContain(`aria-label="${label} (example-local-user)"`);
      expect(html).toContain("example-local-user");
      expect(html).not.toContain("fixed right-3 top-3");
    });
  }
});
