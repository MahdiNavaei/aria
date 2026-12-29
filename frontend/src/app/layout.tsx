import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Script from "next/script";
import "./globals.css";
import { Providers } from "@/components/providers/providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "ARIA Control Room",
  description: "Adaptive Reasoning and Intelligent Automation - Control Panel",
  icons: {
    icon: "/images/aria-logo.svg",
  },
};

const PRE_HYDRATION_SANITIZER = `
(() => {
  try {
    const nodes = document.querySelectorAll("[data-cursor-ref]");
    for (const node of nodes) {
      node.removeAttribute("data-cursor-ref");
    }
  } catch (_error) {
    // Best-effort cleanup for extension-injected attributes.
  }
})();
`;

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        suppressHydrationWarning
        className={`${inter.variable} ${jetbrainsMono.variable} font-sans antialiased`}
      >
        <Script id="sanitize-cursor-extension-attrs" strategy="beforeInteractive">
          {PRE_HYDRATION_SANITIZER}
        </Script>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
