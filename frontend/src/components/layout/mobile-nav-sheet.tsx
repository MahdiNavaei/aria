"use client";

import React from "react";
import { useI18n } from "@/lib/i18n/client";
import { useUIStore } from "@/stores/ui-store";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { SidebarNavContent } from "./sidebar-nav-content";

export function MobileNavSheet() {
  const { locale } = useI18n();
  const mobileNavOpen = useUIStore((s) => s.mobileNavOpen);
  const setMobileNavOpen = useUIStore((s) => s.setMobileNavOpen);
  const sheetSide = locale === "fa" ? "right" : "left";

  return (
    <Sheet open={mobileNavOpen} onOpenChange={setMobileNavOpen}>
      <SheetContent
        side={sheetSide as "left" | "right"}
        className="w-[280px] sm:max-w-[280px] p-0 flex flex-col"
        aria-describedby={undefined}
      >
        <SheetHeader className="px-4 py-3 border-b border-border shrink-0">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground font-bold text-sm">
              A
            </div>
            <SheetTitle className="text-base font-semibold">ARIA</SheetTitle>
          </div>
        </SheetHeader>
        <div className="flex flex-col flex-1 overflow-hidden">
          <SidebarNavContent collapsed={false} onNavigate={() => setMobileNavOpen(false)} showFooter={false} />
        </div>
      </SheetContent>
    </Sheet>
  );
}
