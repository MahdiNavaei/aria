"use client";

import React from "react";

export interface PrivateTextFillPreviewData {
  url: string;
  field: string;
  value: string;
  review_token: string;
}

/** Render the private preview, never the transient authorization token. */
export function PrivateTextFillPreview({ preview, locale }: { preview: PrivateTextFillPreviewData; locale: string }) {
  const fa = locale === "fa";
  return (
    <section className="space-y-3 rounded-lg border border-emerald-500/30 bg-background/70 p-3" aria-label={fa ? "پیش‌نمایش دقیق" : "Exact text fill preview"}>
      <h3 className="text-sm font-semibold">{fa ? "پیش‌نمایش دقیق فیلد" : "Exact field preview"}</h3>
      <dl className="space-y-2 text-sm">
        <div><dt className="text-xs text-muted-foreground">{fa ? "صفحه مقصد" : "Destination page"}</dt><dd className="break-all font-mono text-xs" dir="ltr">{preview.url}</dd></div>
        <div><dt className="text-xs text-muted-foreground">{fa ? "فیلد" : "Field"}</dt><dd className="break-words font-medium">{preview.field}</dd></div>
        <div><dt className="text-xs text-muted-foreground">{fa ? "مقدار دقیق پیشنهادی" : "Exact proposed value"}</dt><dd className="whitespace-pre-wrap break-words rounded-md bg-muted/50 p-2" dir="auto">{preview.value || (fa ? "(خالی)" : "(empty)")}</dd></div>
      </dl>
      <p className="text-xs text-muted-foreground">{fa ? "این تایید فقط برای همین پیش‌نمایش است. هیچ فرم یا داده‌ای هنوز ارسال نشده و اجرای تاییدشده در این نسخه فعال نیست." : "Approval applies only to this preview. Nothing has been entered or submitted, and reviewed execution is not enabled in this build."}</p>
    </section>
  );
}
