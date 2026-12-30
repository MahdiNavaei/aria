"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useLocalAuth } from "./api-auth-gate";
import { useI18n } from "@/lib/i18n/client";
import { canViewWorkspaceRoute } from "@/lib/auth/access-policy";

export function WorkspaceAccessGate({ children }: { children: ReactNode }) {
  const auth = useLocalAuth();
  const pathname = usePathname();
  const { locale } = useI18n();
  const fa = locale === "fa";
  if (canViewWorkspaceRoute(pathname || "/", auth?.isAdmin === true)) return <>{children}</>;
  return (
    <AppShell>
      <section className="rounded-lg border border-border bg-card p-6 space-y-3">
        <ShieldAlert className="h-6 w-6 text-muted-foreground" aria-hidden="true" />
        <h1 className="text-xl font-semibold">{fa ? "دسترسی مدیر لازم است" : "Administrator access required"}</h1>
        <p className="text-sm text-muted-foreground">{fa ? "این بخش اطلاعات کلی سیستم را نمایش می‌دهد. از فضای کار شخصی خود استفاده کنید." : "This area contains system-wide information. Your personal workspace remains available."}</p>
        <Link href="/tasks" className="inline-block text-sm font-medium text-primary underline">{fa ? "بازگشت به تسک‌ها" : "Go to your tasks"}</Link>
      </section>
    </AppShell>
  );
}
