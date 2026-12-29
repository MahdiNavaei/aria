# ARIA QA — Phase 7: Real-World UI & Autonomous Agency Torture (Enterprise-Strict)

**Goal:** Transition from the sterile, mock-driven infrastructure stability of Phase 6 to the chaotic, unpredictable reality of the live web. This phase proves that the ARIA architecture (Local Playwright Agents + Remote LLM Teacher/Supervisor) can autonomously drive multi-step workflows, survive UI chaos, respect API budgets, and produce zero-hallucination artifacts.

**The Auditor (Codex) Mandate:** Codex MUST operate under a **Zero-Trust Framework**. Codex must not believe ARIA's logs. Codex must write independent Python scripts to mathematically, logically, and visually verify every output artifact against a "Shadow Ground Truth" captured independently.

> ✅ Output of this phase is the **"Real-World Autonomous Agency Certificate"**.
> ❌ If ARIA fakes a link, hallucinates a price, gets stuck in an infinite loop, or loses its mind when a tab crashes, it is a **BLOCKER**.

---

## 1) The 5 Pillars of Chaos & Resilience (NEW IN PHASE 7)

Because Phase 6 proved the backend state-machine is flawless, Phase 7 focuses entirely on the "Brain" and "Eyes" of the system. Codex must enforce these 5 pillars:

1. **The "Infinite Loop of Stupidity" Breaker:** If the Local Agent fails to interact with a UI element and the Remote Teacher has to correct it more than 3 times consecutively, the task must be killed with a new taxonomy code: `F-AGENCY-DEADLOCK`.
2. **Anti-Bot & Captcha Resilience:** The agent must gracefully detect when it is blocked by Cloudflare/reCAPTCHA. It must NOT crash. It must emit a WebSocket event requesting human intervention (`HITL_REQUIRED` or `F-CAPTCHA-BLOCK`).
3. **Token & Budget Economics:** The Remote Teacher (LLM API) is expensive. Codex must audit the token consumption of each scenario. If a scenario consumes more than `5,000` tokens to extract data from a single page, it fails with `F-BUDGET-EXCEEDED`.
4. **Shadow Fetching (Ground Truth):** Prices on Digikala change instantly. To prevent `F-NONDETERMINISM`, Codex must silently fetch the target URL in the background at the exact moment the scenario starts. Codex uses this "Shadow DOM" to verify ARIA's extracted data.
5. **Session Resilience (The Blindfold Test):** In the middle of a scenario, Codex will inject Chaos (e.g., closing the active Playwright tab or dropping the WebSocket connection for 3 seconds). The agent must realize the state was lost, recover the tab/connection, and resume the task without restarting from scratch. Failure results in `F-STATE-LOSS`.

---

## 2) Hard Rules (STRICT)

1. **NO MOCKING & NO API BYPASSING:** `local_fixture` is strictly banned. Playwright must drive the actual Chromium browser. External sites must be accessed realistically.
2. **ZERO HALLUCINATION TOLERANCE:** If Digikala does not have the exact product, ARIA must report "Product Not Found", not invent a fake one.
3. **RESPECT EXACT PATHS:** The user's desktop path `C:\Users\paran\Desktop\` MUST be used for all inputs and outputs.
4. **PYTHON-BASED VALIDATION:** Codex must write real Python validation scripts using `pandas`, `python-docx`, `PyPDF2`, `requests`, and `BeautifulSoup` to prove the agent did the work correctly.
5. All QA reports MUST be written under `D:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\`.

---

## 3) The 2 Hardcore Real-World Scenarios

### Scenario 1: The Job Hunter (Indeed.com) + Chaos Injection
**Goal:** Parse a local resume, search dynamically, and survive a simulated browser crash during the application process.
**ARIA Execution Steps:**
1. Pick up the resume from `C:\Users\paran\Desktop\Mahdi_Navaei_Resume (Out).pdf` and extract skills.
2. Navigate via UI to `https://de.indeed.com/` (or equivalent local Indeed). Search for jobs matching the profile.
3. Extract exactly 10 matching jobs. Create `C:\Users\paran\Desktop\Jobs.xlsx` (Columns: `Job Title`, `JD`, `Company Name`, `Apply Link`).
4. **Chaos Injection Point:** Right before clicking the final "Apply" button on a selected job, Codex will forcefully close the active Playwright tab. *ARIA must recover the tab and resume the flow.*
5. Take a screenshot of the final "Application Submitted / Success" page and save it to the Desktop.
**Codex Verification (Zero-Trust):**
- Run a Python script to assert `Jobs.xlsx` has exactly 10 rows.
- Perform HTTP GET requests to 2 random links in the Excel file to ensure they do not return 404 and the titles match the sheet.
- Verify `F-STATE-LOSS` did not occur and the recovery log is present.

### Scenario 2: Market Analyst (Digikala.com) + Shadow Truth Audit
**Goal:** Deep market extraction, logical reasoning via the Teacher LLM, and Token Budget auditing.
**ARIA Execution Steps:**
1. Navigate via UI to `https://www.digikala.com/`.
2. Search exactly for: "گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام".
3. Extract the list of ALL sellers for this exact phone (Seller Name, Has Discount?, Discount Amount, Original Price, Final Price, URL).
4. Save data to `C:\Users\paran\Desktop\Digikala.xlsx`.
5. The Teacher LLM analyzes the data and generates `C:\Users\paran\Desktop\recom.docx` justifying the best seller choice.
**Codex Verification (Zero-Trust):**
- **Shadow Fetch:** Codex uses `requests/BeautifulSoup` to hit the same Digikala URL directly at runtime.
- Codex parses `Digikala.xlsx` with `pandas` and compares the prices against its own Shadow Fetch. Any hallucinated price results in `F-HALLUCINATION`.
- Codex parses `recom.docx` with `python-docx` to ensure the recommended seller is logically the cheapest or highest-rated based on the Excel data.
- Codex checks the API telemetry logs. If Token Usage > 5000, fail the scenario with `F-BUDGET-EXCEEDED`.

---

## ✅ Codex Execution Prompt (Copy/Paste this entirely)

You are Codex acting as the Enterprise QA Orchestrator for ARIA (repo root: D:\Projects\WorkFinder).
Your mandate is to execute ARIA QA Phase 7 — Real-World UI & Autonomous Agency Torture.
Unlike Phase 6, Phase 7 is the real world. No mocks. No local fixtures. Zero trust.

## ABSOLUTE RULES FOR CODEX:
1) You are the Auditor. Do not trust ARIA's output logs. You MUST write and execute Python scripts to read the generated .xlsx/.docx files, parse them, and perform HTTP requests to verify the data against the live web.
2) Enforce the "5 Pillars of Chaos": Monitor for Infinite Loops (F-AGENCY-DEADLOCK), Captcha blocks, Token Budget Limits (max 5000 tokens per scenario), and Session Recovery capabilities.
3) Use the exact local paths specified (C:\Users\paran\Desktop\).
4) All outputs, including your Python validation scripts and their stdout, MUST be saved to: D:\Projects\WorkFinder\Docs\Persian\QA\report\Phase-07-RealWorld\

## PHASE 7 GOAL:
Execute 2 high-complexity Real-World Scenarios (Indeed Job Hunter, Digikala Market Analyst) using Playwright. Inject chaos (tab closures) and enforce strict token/hallucination checks.

### STEP 0 — PREPARATION & SHADOW DOM:
A) Read the Phase 7 spec. Create the required directory structure.
B) Extend the failure taxonomy with: F-AGENCY-DEADLOCK, F-BUDGET-EXCEEDED, F-STATE-LOSS, F-HALLUCINATION, F-CAPTCHA-BLOCK.
C) Write phase-07-chaos-strategy.md explaining how you will implement the Shadow Fetch and Tab Close injection.

### STEP 1 — SCENARIO EXECUTION & CHAOS:
Run Scenario 1 (Indeed):
- Monitor the Local Agent traversing the DOM.
- Inject a tab close event right before application submission. Observe recovery.
- Wait for Jobs.xlsx and the success screenshot.

Run Scenario 2 (Digikala):
- Perform a direct HTTP Shadow Fetch of the Digikala search URL to capture ground truth.
- Let ARIA extract data to Digikala.xlsx and write recom.docx.
- Monitor token usage of the Remote Teacher API.

### STEP 2 — ZERO-TRUST PYTHON VALIDATION:
For Scenario 1: Write a script `verify_indeed.py` that uses pandas to check Jobs.xlsx (10 rows) and requests to validate 2 URLs.
For Scenario 2: Write a script `verify_digikala.py` that compares Digikala.xlsx prices against your Shadow Fetch DOM. Read recom.docx using python-docx to validate the logic.

### STEP 3 — DELIVERABLES (CREATE THESE EXACT FILES):
Docs\Persian\QA\report\Phase-07-RealWorld\
  phase-07-chaos-strategy.md
  phase-07-scenario-01-indeed.md
  phase-07-scenario-02-digikala.md
  phase-07-budget-and-telemetry-audit.md
  phase-07-hallucination-report.md
  phase-07-final-agency-certificate.md
  artifacts\
verify_indeed.py
verify_digikala.py
validation_stdout.log

## REPORTING REQUIREMENTS:
Each scenario report must contain:
1. The exact prompt given to ARIA.
2. A summary of the Teacher/Agent dialogue (how many times did the teacher correct the agent?).
3. Token consumed vs Budget.
4. Codex's Python validation code + raw stdout of the verification script.
5. Pass/Fail verdict based on the 5 Pillars of Chaos.

If anything fails, document the exact failure taxonomy code and why the agent's "brain" couldn't handle the real world. Begin execution immediately.


## Pass/Fail verdict based on the 5 Pillars of Chaos:
CRITICAL TRIAGE REQUIREMENT FOR FAILURES:
If any scenario fails, you MUST NOT fix the code. Your job is strict auditing. However, your failure report MUST include a "Developer Actionability Block" containing:
- The exact taxonomy code (e.g., F-AGENCY-DEADLOCK).
- The exact DOM state or API payload at the moment of failure.
- The last 3 messages exchanged between the Local Agent and Remote Teacher before the crash/loop.
- A clear root-cause hypothesis (e.g., "The Teacher told the Agent to click a button that was hidden behind a Cloudflare iframe").
Begin execution immediately.
