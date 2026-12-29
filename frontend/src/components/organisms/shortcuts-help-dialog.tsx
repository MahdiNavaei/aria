"use client";

import React from "react";
import { useI18n } from "@/lib/i18n/client";
import { useUIStore } from "@/stores/ui-store";

const SHORTCUTS = [
  { keys: "Space", action: "Pause / Resume task", actionFa: "توقف / ادامه تسک" },
  { keys: "Escape", action: "Stop active task", actionFa: "توقف تسک فعال" },
  { keys: "Ctrl+Enter", action: "Send chat message", actionFa: "ارسال پیام چت" },
  { keys: "Ctrl+Shift+V", action: "Toggle voice input", actionFa: "تغییر وضعیت ورودی صوتی" },
  { keys: "F11", action: "Toggle fullscreen", actionFa: "تغییر حالت تمام‌صفحه" },
  { keys: "Ctrl+H", action: "Show / hide shortcut help", actionFa: "نمایش / مخفی‌کردن راهنمای میانبر" },
  { keys: "1..8", action: "Navigate between main pages", actionFa: "جابجایی بین صفحات اصلی" },
];

export function ShortcutsHelpDialog() {
  const { locale } = useI18n();
  const { shortcutsHelpOpen, setShortcutsHelpOpen, voiceInputEnabled } = useUIStore();

  if (!shortcutsHelpOpen) return null;

  return (
    <div
      className="fixed inset-0 z-[850] bg-black/60 flex items-center justify-center p-4"
      onClick={() => setShortcutsHelpOpen(false)}
    >
      <div
        className="w-full max-w-lg rounded-xl border border-border bg-card p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">{locale === "fa" ? "میانبرهای صفحه‌کلید" : "Keyboard Shortcuts"}</h3>
          <button
            onClick={() => setShortcutsHelpOpen(false)}
            className="px-2 py-1 text-xs rounded border border-border hover:bg-accent"
          >
            {locale === "fa" ? "بستن" : "Close"}
          </button>
        </div>

        <div className="space-y-2">
          {SHORTCUTS.map((item) => (
            <div key={item.keys} className="flex items-center justify-between rounded-md border border-border p-2">
              <span className="text-sm text-muted-foreground">{locale === "fa" ? item.actionFa : item.action}</span>
              <kbd className="text-xs font-mono rounded bg-secondary px-2 py-1">{item.keys}</kbd>
            </div>
          ))}
        </div>

        <div className="mt-4 text-xs text-muted-foreground">
          {locale === "fa" ? "ورودی صوتی" : "Voice input"}: <span className="font-mono">{voiceInputEnabled ? "ON" : "OFF"}</span>
        </div>
      </div>
    </div>
  );
}

