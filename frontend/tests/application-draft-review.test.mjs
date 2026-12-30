import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ApplicationDraftReview } from "../src/components/jobs/application-draft-review.tsx";

const candidate = {
  display_name: "Synthetic Candidate", email: "candidate@example.test", phone: null,
  location: "Helsinki, FI", headline: "Engineer", summary: "Synthetic experience",
  skills: ["Python"], experience: [{ title: "Engineer", company: "Example", start_date: "2024-01", skills_used: ["Python"] }],
  education: [{ degree: "MSc", field_of_study: "Computing", institution: "Example University", end_date: "2026-06" }],
  links: { github: "https://example.test/profile" }, resume_attached: false,
};
function render(overrides = {}, locale = "en") {
  const draft = { task_id: "synthetic-task", job_id: "synthetic-job", request_id: "synthetic-request", fingerprint: "a".repeat(64),
    status: "pending", submitted: false, target_url: "https://example.test/job", title: "Engineer", company: "Example",
    candidate, expires_at: Date.now() / 1000 + 600, message: "Review only", ...overrides };
  return renderToStaticMarkup(createElement(ApplicationDraftReview, { draft, locale, isPending: false, decisionError: false, onDecision() {}, onRefresh() {}, onClose() {} }));
}

describe("Application draft review", () => {
  it("renders readable candidate data, destination and fingerprint; approval is review only", () => {
    const html = render();
    for (const text of ["Synthetic Candidate", "candidate@example.test", "Helsinki, FI", "Python", "Example University", "Computing", "2026-06", "https://example.test/job", "Content and target fingerprint", "Review only", "Approve this exact preview"]) expect(html).toContain(text);
    expect(html).not.toContain("<pre");
    expect(html).not.toContain("Submit application");
  });
  it("displays expired and approved states without an approval action", () => {
    const expired = render({ expires_at: Date.now() / 1000 - 1 });
    expect(expired).toContain("Expired");
    expect(expired).toContain("Request a new review");
    expect(expired).not.toContain("Approve this exact preview");
    const approved = render({ status: "approved_preview" });
    expect(approved).toContain("Preview approved; no application was submitted.");
    expect(approved).not.toContain("Approve this exact preview");
  });
  it("does not render a dangerous destination as a link and disables approval", () => {
    const html = render({ target_url: "javascript:alert(1)" });
    expect(html).toContain("Invalid destination");
    expect(html).not.toContain('href="javascript:');
    expect(html).toMatch(/<button[^>]*disabled[^>]*>Approve this exact preview<\/button>/);
  });
  it("contains Persian review and decision labels", () => {
    const html = render({}, "fa");
    expect(html).toContain("بازبینی پیش‌نویس درخواست");
    expect(html).toContain("تأیید همین پیش‌نمایش");
    expect(html).toContain("هیچ درخواستی ارسال نمی‌شود");
  });
});

import { PrivateTextFillPreview } from "../src/components/organisms/private-text-fill-preview.tsx";

describe("Private text fill preview", () => {
  it("renders the exact target and text without rendering the token or executable HTML", () => {
    const preview = {url:"https://fixture.example/",field:"Name",value:"<script>test</script>",review_token:"super-private-token"};
    const html = renderToStaticMarkup(createElement(PrivateTextFillPreview,{preview,locale:"en"}));
    expect(html).toContain("https://fixture.example/");
    expect(html).toContain("Name");
    expect(html).toContain("&lt;script&gt;test&lt;/script&gt;");
    expect(html).not.toContain("<script>");
    expect(html).not.toContain("super-private-token");
    expect(html).toContain("reviewed execution is not enabled");
  });
});
