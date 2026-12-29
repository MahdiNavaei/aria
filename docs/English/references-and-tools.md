---
title: "مراجع و ابزارها — پروژه‌های مشابه و ابزارهای پیشنهادی"
version: v5
date: "2026-02-02"
---

# مراجع و ابزارها

این سند شش بخش اصلی دارد: **(۱)** پروژه‌های مشابه/مرجع با لینک دقیق و توضیح کامل (ابزار vs ایده، از چی و برای کجا)؛ **(۲)** ابزارهای پیشنهادی به‌عنوان اجزا/زیرساخت؛ **(۳)** پروژه‌های بیشتر (بنچمارک‌ها، لیست‌های Awesome، پروژه‌های Job-Apply)؛ **(۴)** جدول خلاصه؛ **(۵)** راهنمای Clone vs Idea؛ **(۶)** وابستگی‌ها.

**نسخهٔ v4:** پروژه‌های کلیدی برای معماری ARIA اضافه شده‌اند: **LangGraph** (orchestration)، **Mem0** (memory)، **MCP** (plugin protocol)، **OpenAdapt** (desktop learn-by-demo)، **Continue.dev** (IDE)، **OpenHands SDK**، **OctoTools**. بخش جدید «Clone vs Idea» با جدول تصمیم‌گیری اضافه شده.

**خلاصهٔ پروژه ARIA (WorkFinder):** **دستیار شخصی AI قابل گسترش** برای اتوماسیون Multi-domain (Job-Apply → Cursor/IDE → Desktop) با معماری Brain (planning) + Hand (executor) + Eye (VLM fallback) + Memory (unified) + HITL + Learning. Event-sourcing (Kafka)، Capability Contract، UIRef چند-لوکیتور، Plugin-based domains، و یادگیری از trace و اصلاح انسانی نقاط تمایز آن است.

---

## ۱) پروژه‌های مشابه / مرجع (برای ایده و الهام)

این پروژه‌ها در حوزه‌ی **computer-use / GUI agents / vision-based UI automation + human-in-the-loop** نزدیک به WorkFinder هستند. آن‌ها را به‌عنوان **implementation hints** و نه **product skeleton** در نظر بگیر.

---

### ۱.۱ AskUI (Vision Agent / Agent OS)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub (سازمان):** [https://github.com/askui](https://github.com/askui) · **ریپوی اصلی (TypeScript):** [https://github.com/askui/askui](https://github.com/askui/askui) · **Vision Agent (Python):** [https://github.com/askui/vision-agent](https://github.com/askui/vision-agent) · **مستندات:** [https://docs.askui.com](https://docs.askui.com) |
| **چیست** | فریم‌ورک اتوماسیون UI با AI که با **بینایی ماشین** عناصر را از اسکرین‌شات تشخیص می‌دهد و کلیک/تایپ/اسکرول انجام می‌دهد. بر خلاف Selenium/Playwright که به XPath/CSS وابسته‌اند، AskUI به‌صورت platform-independent و مقاوم به تغییر UI کار می‌کند. پشتیبانی از دسکتاپ، موبایل و HMI. |
| **چرا مهم است** | یکی از نزدیک‌ترین پروژه‌ها به مفهوم «دست + چشم» در سطح OS؛ برای اتوماسیون واقعی بدون وابستگی به DOM مناسب است. |
| **ابزار است یا ایده؟** | **هر دو.** می‌توانی به‌عنوان **ابزار (Hand adapter)** از Vision Agent یا API اجرا استفاده کنی؛ یا فقط **ایده** (تشخیص بصری، جداسازی از selector) بگیری. |
| **از چی و برای کجا** | **به‌عنوان ابزار:** لایهٔ اجرا (کلیک واقعی، window handle، موس/کیبورد) به‌عنوان **backend executor** در Hand؛ فقط adapter باشه، نه مغز کل سیستم. **به‌عنوان ایده:** معماری vision-first برای محیط‌های بدون DOM؛ fallback وقتی DOM شکست خورد. در WorkFinder کل agent را از AskUI قرض نگیر؛ Brain / Eye / Hand را جدا نگه دار. |

---

### ۱.۲ ScreenAgent

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/niuzaisheng/ScreenAgent](https://github.com/niuzaisheng/ScreenAgent) · **سایت/مقاله:** [https://screenagent.cloud](https://screenagent.cloud) · **مقاله (arXiv):** [https://arxiv.org/abs/2402.07945](https://arxiv.org/abs/2402.07945) (IJCAI 2024) |
| **چیست** | محیط (environment) برای agent مبتنی بر VLM که اسکرین واقعی را observe می‌کند و با موس/کیبورد کنترل می‌کند. حلقهٔ سه‌مرحله‌ای: **Planning** (تقسیم وظیفه بر اساس وضعیت اسکرین) → **Acting** (اجرای کلیک/تایپ با مختصات پیکسل) → **Reflecting** (ارزیابی نتیجه و تصمیم ادامه/retry). از پروتکل VNC برای کنترل مستقل از OS استفاده می‌کند. |
| **چرا مهم است** | الگوی **observe → think → act → observe** و retry/reflection دقیقاً به حلقهٔ کنترلی WorkFinder نزدیک است؛ ولی در ScreenAgent perception و planning و action در یک agent قاطی‌اند. |
| **ابزار است یا ایده؟** | **ایده (reference implementation).** به‌عنوان محصول آماده مستقیماً جای Hand/Eye نمی‌شود؛ برای **flow کنترلی** و طراحی loop مفید است. |
| **از چی و برای کجا** | **فقط ایده:** ساختار **agent loop** (observe → think → act)، retry/reflection بعد از action، و خطایابی. **قرض نگیر:** طراحی ماژول‌ها را؛ در WorkFinder Brain / Eye / Hand را جدا نگه دار و Event Bus و Learning را اضافه کن. |

---

### ۱.۳ UI-TARS (ByteDance)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/bytedance/UI-TARS](https://github.com/bytedance/UI-TARS) · **مقاله (arXiv):** [https://arxiv.org/html/2501.12326](https://arxiv.org/html/2501.12326) · **نسخهٔ دسکتاپ (Stack):** [https://github.com/bytedance/UI-TARS-desktop](https://github.com/bytedance/UI-TARS-desktop) |
| **چیست** | agent چندوجهی (multimodal) برای تعامل خودکار با GUI؛ ورودی اسکرین‌شات و خروجی عملیات موس/کیبورد. مدل end-to-end بر پایهٔ Qwen2.5-VL با دادهٔ GUI-specific؛ چهار نوآوری: Enhanced Perception، Unified Action Modeling، System-2 Reasoning (task decomposition + reflection)، و Iterative Training با reflective traces. در بنچمارک‌هایی مثل OSWorld و AndroidWorld از GPT-4o و Claude جلوتر است. |
| **چرا مهم است** | پر-ریفرنس در حوزهٔ GUI agent؛ معماری «درک یکپارچه + عمل یکپارچه + استدلال» الهام‌بخش برای طراحی کلی است. |
| **ابزار است یا ایده؟** | **عمدتاً ایده.** مدل و pipeline تحقیقاتی است؛ می‌توانی از **flow کنترلی** و ایدهٔ reflection/refinement ایده بگیری؛ نه لزوماً به‌عنوان کتابخانهٔ آماده در Hand. |
| **از چی و برای کجا** | **ایده:** flow کنترلی، task decomposition، reflection، و طراحی کلی agent. **قرض نگیر:** طراحی ماژول‌ها را؛ در WorkFinder جداسازی Brain/Eye/Hand و Event-sourcing و Learning را حفظ کن. |

---

### ۱.۴ Windows-Use

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/CursorTouch/Windows-Use](https://github.com/CursorTouch/Windows-Use) · **مستندات/معرفی:** [https://toolerific.ai/ai-tools/opensource/CursorTouch-Windows-Use](https://toolerific.ai/ai-tools/opensource/CursorTouch-Windows-Use) |
| **چیست** | agent اتوماسیون که LLM را به ویندوز در لایهٔ GUI وصل می‌کند: باز کردن اپ، کلیک، تایپ، اجرای کامند، خواندن وضعیت UI. بدون نیاز به مدل vision اختصاصی؛ با هر LLM (مثلاً Gemini) کار می‌کند. Python 3.12+ و ویندوز 7/8/10/11. |
| **چرا مهم است** | برای فاز **Desktop RPA** در WorkFinder دقیقاً همان نقش «دست» را دارد؛ پل بین LLM و OS در سطح GUI. |
| **ابزار است یا ایده؟** | **ابزار.** می‌توانی به‌عنوان **executor backend (Hand adapter)** برای ویندوز استفاده کنی. |
| **از چی و برای کجا** | **به‌عنوان ابزار:** لایهٔ «دست» و کنترل OS برای ویندوز؛ مناسب به‌عنوان **adapter** در Hand برای capabilityهای desktop.*. **استفاده نکن:** به‌عنوان agent کامل (planning و learning در WorkFinder جدا هستند). **مرتبط:** Windows-MCP ([https://github.com/CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP)) برای ادغام با MCP. |

---

### ۱.۵ browser-use

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/browser-use/browser-use](https://github.com/browser-use/browser-use) · **مستندات:** [https://docs.browser-use.com](https://docs.browser-use.com) · **Web UI:** [https://github.com/browser-use/web-ui](https://github.com/browser-use/web-ui) |
| **چیست** | کتابخانهٔ Python اوپن‌سورس برای اتوماسیون مرورگر با دستور زبان طبیعی. یک Agent با LLM + کنترل مرورگر + اجرای اکشن؛ دستورات متنی را به اقدامات مرورگر تبدیل می‌کند. پشتیبانی از LLM سفارشی، حافظه، و استخراج محتوا. نسخهٔ ابری: cloud.browser-use.com. جامعهٔ بزرگ (ده‌ها هزار ستاره) و فعال. |
| **چرا مهم است** | نزدیک‌ترین پروژهٔ مرورگر-محور به WorkFinder؛ بحث **pause و دخالت انسان** (مثلاً برای captcha/2FA) در جامعه و issueها مطرح است. |
| **ابزار است یا ایده؟** | **هر دو.** می‌توانی از کد به‌عنوان پایهٔ adapter مرورگر استفاده کنی؛ یا فقط **ایدهٔ** interruption & resume را بگیری. |
| **از چی و برای کجا** | **ایده (مهم):** **execution interruption & resume**؛ الگوی Agent → pause → human → resume برای captcha/login. **قرض نگیر:** تبدیل human action به skill/selector/rule؛ این را در WorkFinder در Learning می‌سازی. اگر به‌عنوان ابزار استفاده کنی، فقط برای لایهٔ مرورگر؛ Brain و Learning را جدا نگه دار. |

---

### ۱.۶ ProAgent (Agentic Process Automation)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/OpenBMB/ProAgent](https://github.com/OpenBMB/ProAgent) · **مقاله (arXiv):** [https://arxiv.org/abs/2311.10751](https://arxiv.org/abs/2311.10751) · **Papers With Code:** [https://paperswithcode.com/paper/proagent-from-robotic-process-automation-to](https://paperswithcode.com/paper/proagent-from-robotic-process-automation-to) |
| **چیست** | چارچوب agent مبتنی بر LLM برای **Agentic Process Automation (APA)**؛ فراتر از RPA کلاسیک. از دستور زبان طبیعی workflow می‌سازد و با هماهنگی چند agent تخصصی تصمیم‌گیری پیچیده انجام می‌دهد. ترکیب کارایی RPA با هوش LLM برای ساخت و اجرای پویای workflow. |
| **چرا مهم است** | الگوی «ساخت workflow از زبان طبیعی + هماهنگی agentها» به مدل task و orchestration در WorkFinder (Brain + capabilityها) نزدیک است. |
| **ابزار است یا ایده؟** | **ایده.** روی UI + VLM + HITL تمرکز ندارد؛ برای **مدل‌سازی task (node-based / step-based)** و ترکیب tools و orchestration ایده بگیر. |
| **از چی و برای کجا** | **ایده:** مدل‌سازی task به‌صورت step-based، ترکیب tools، و orchestration چند agent. **قرض نگیر:** به‌عنوان هستهٔ UI+VLM+HITL؛ در WorkFinder Event-sourcing و Learning و جداسازی Brain/Hand/Eye را حفظ کن. |

---

### ۱.۷ Mahilo (Multi-Agent Human-in-the-Loop)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/wjayesh/mahilo](https://github.com/wjayesh/mahilo) · **سایت:** [https://mahilo.wjayesh.com](https://mahilo.wjayesh.com) |
| **چیست** | فریم‌ورک برای سیستم‌های چند-عاملی با **human-in-the-loop**؛ agentها با انسان تعامل می‌کنند و context را بین خودشان به‌اشتراک می‌گذارند. اتصال agentهای هر فریم‌ورک (LangGraph، Pydantic AI، APIهای سفارشی) از طریق یک interface استاندارد؛ ارتباط صوتی/متنی real-time و کنترل انسانی وقتی لازم است. |
| **چرا مهم است** | الگوی HITL چندعاملی و کنترل متمرکز برای زمانی که چند agent و چند کاربر داری مفید است. |
| **ابزار است یا ایده؟** | **عمدتاً ایده.** عمومی است و مخصوص UI automation نیست؛ برای **الگوی HITL و orchestration** و سیاست‌های سازمانی روی agentها ایده بگیر. |
| **از چی و برای کجا** | **ایده:** الگوی human-in-the-loop چندعاملی، shared context، و policy enforcement. **قرض نگیر:** به‌عنوان هستهٔ اتوماسیون UI؛ WorkFinder روی مرورگر/دسکتاپ و یادگیری از human action متمرکز است. |

---

### ۱.۸ Human-in-the-Loop و «Agent Loop» (الگو، نه یک ریپو واحد)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **Zapier HITL MCP:** [https://zapier.com/mcp/human-in-the-loop](https://zapier.com/mcp/human-in-the-loop) · **AutoGen (Microsoft):** [https://microsoft.github.io/autogen](https://microsoft.github.io/autogen) · **مفهوم «Closing the Agentic Loop»:** الگوی MCP برای تأیید تکمیل کار بدون دخالت کاربر در هر مرحله. |
| **چیست** | **Agent loop** یعنی حلقهٔ بسته‌ای که agent تا تکمیل وظیفه به‌صورت خودکار تصمیم می‌گیرد و فقط در نقاط تعریف‌شده (مثلاً تأیید انسانی) توقف می‌کند. Zapier با MCP اقدامات «Collect Data» و «Request Approval» را ارائه می‌دهد. AutoGen حالت‌های NEVER / TERMINATE / ALWAYS برای ورودی انسانی دارد. |
| **چرا مهم است** | برای طراحی **pause/resume** و **confirmation gates** در WorkFinder الهام‌بخش است. |
| **ابزار است یا ایده؟** | **ایده (الگو).** می‌توانی از Zapier یا AutoGen به‌عنوان سرویس/کد استفاده کنی؛ یا فقط الگوی «در کجا انسان وارد شود» را در HITL و Safety طراحی کنی. |
| **از چی و برای کجا** | **ایده:** در کجا workflow را متوقف کنی و تأیید/داده از انسان بگیری؛ الگوی closed loop با MCP. **لینک AutoGen Human Input:** [microsoft.github.io/autogen — Human-in-the-Loop](https://microsoft.github.io/autogen/0.4.1/user-guide/agentchat-user-guide/tutorial/human-in-the-loop.html) (NEVER / TERMINATE / ALWAYS). برای **HITL UI** و **Safety Gates** در WorkFinder قابل استفاده است. |

---

### ۱.۹ LangGraph (Orchestration Framework)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) · **مستندات:** [https://langchain-ai.github.io/langgraph](https://langchain-ai.github.io/langgraph) · **Stars:** 24.1k+ |
| **چیست** | فریم‌ورک برای ساخت **stateful multi-actor agents** با کنترل جریان (flow control) و persistence. از LangChain جداست ولی با آن کار می‌کند. ویژگی‌های کلیدی: **State Graph** برای مدل‌سازی حالت، **Checkpointing** برای persistence و resume، **Human-in-the-Loop** built-in، و **Streaming** برای real-time feedback. |
| **چرا مهم است** | **بهترین گزینه** برای Brain orchestration در ARIA. State management و multi-agent coordination را به‌صورت اصولی حل می‌کند. |
| **ابزار است یا ایده؟** | **ابزار + ایده.** می‌توانی مستقیماً از LangGraph به‌عنوان **orchestration engine** در Brain استفاده کنی؛ یا الگوی State Graph را با کتابخانه‌های دیگر پیاده کنی. |
| **از چی و برای کجا** | **ابزار:** `core/brain/` برای state management و orchestration. **ایده:** State Graph pattern برای ExecutionState و task flow. **مرتبط:** [langgraph-supervisor](https://github.com/langchain-ai/langgraph-supervisor) برای multi-agent supervision. |

---

### ۱.۱۰ Mem0 (Unified Memory System)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/mem0ai/mem0](https://github.com/mem0ai/mem0) · **مستندات:** [https://docs.mem0.ai](https://docs.mem0.ai) · **Stars:** 46.3k+ |
| **چیست** | سیستم حافظه برای AI agents با **سه لایه**: Short-term (working)، Long-term (episodic)، و Semantic (knowledge). پشتیبانی از **cross-session memory**، **user/agent profiles**، و **similarity search**. سازگار با LangChain، LlamaIndex، و Ollama. |
| **چرا مهم است** | **دقیقاً** همان معماری که در [unified-memory.md](unified-memory.md) طراحی شده. ۴۶k+ stars و production-ready. |
| **ابزار است یا ایده؟** | **ابزار (Clone/Use).** می‌توانی مستقیماً استفاده کنی یا fork کنی و customize کنی. |
| **از چی و برای کجا** | **ابزار:** `core/memory/` برای unified memory implementation. **استفاده:** Cross-domain learning، user preferences، episodic memory. **مقایسه:** custom implementation vs Mem0 در [unified-memory.md](unified-memory.md). |

---

### ۱.۱۱ Model Context Protocol (MCP)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub (Spec):** [https://github.com/modelcontextprotocol/specification](https://github.com/modelcontextprotocol/specification) · **Python SDK:** [https://github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) · **مستندات:** [https://modelcontextprotocol.io](https://modelcontextprotocol.io) · **Stars:** 7.1k+ |
| **چیست** | **استاندارد پروتکل** برای ارتباط AI models با context و tools. توسط Anthropic معرفی شده. امکان **standardized tool integration**، **resource access**، و **prompt management**. پشتیبانی از **stdio** و **HTTP/SSE** transport. |
| **چرا مهم است** | **استاندارد صنعتی** برای plugin communication. Cursor و Claude از آن استفاده می‌کنند. برای extensibility architecture ایده‌آل است. |
| **ابزار است یا ایده؟** | **استاندارد + ابزار.** از Python SDK استفاده کن و pluginها را با پروتکل MCP بنویس. |
| **از چی و برای کجا** | **ابزار:** `plugins/*/` برای plugin communication standard. **ایده:** معماری extensibility در [extensibility-architecture.md](extensibility-architecture.md). **مرتبط:** [Playwright MCP](https://github.com/executeautomation/mcp-playwright) برای browser integration. |

---

### ۱.۱۲ OpenAdapt (Learn-by-Demonstration Desktop Automation)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/OpenAdaptAI/OpenAdapt](https://github.com/OpenAdaptAI/OpenAdapt) · **مستندات:** [https://openadapt.ai](https://openadapt.ai) · **Stars:** 1.5k+ |
| **چیست** | ابزار **learn-by-demonstration** برای desktop automation. کاربر یک بار task را انجام می‌دهد، OpenAdapt **recording** می‌کند (mouse, keyboard, screenshots)، و بعداً با **VLM replay** همان task را تکرار می‌کند. پشتیبانی از Windows/macOS/Linux. |
| **چرا مهم است** | **دقیقاً** همان مفهوم "یادگیری از human action" که در WorkFinder طراحی شده. برای فاز Desktop plugin ایده‌آل است. |
| **ابزار است یا ایده؟** | **ابزار (Clone/Use).** برای `plugins/desktop/` به‌عنوان base implementation. |
| **از چی و برای کجا** | **ابزار:** `plugins/desktop/` برای learn-by-demo و recording/replay. **ایده:** Corrective demonstration flow، VLM-based replay. **استفاده نکن:** به‌عنوان Brain؛ Brain و Learning در ARIA جدا هستند. |

---

### ۱.۱۳ Continue.dev (IDE Integration)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/continuedev/continue](https://github.com/continuedev/continue) · **مستندات:** [https://continue.dev/docs](https://continue.dev/docs) · **Stars:** 31.2k+ |
| **چیست** | **Open-source AI code assistant** برای VSCode و JetBrains. پشتیبانی از هر LLM (Ollama، OpenAI، Claude، و...). امکان **chat**، **autocomplete**، **edit**، و **multi-file context**. معماری extensible با **custom slash commands** و **context providers**. |
| **چرا مهم است** | **بهترین reference** برای فاز Cursor/IDE integration. الگوی IDE agent و local LLM integration را نشان می‌دهد. |
| **ابزار است یا ایده؟** | **ایده.** برای `plugins/cursor/` به‌عنوان reference implementation و design pattern. |
| **از چی و برای کجا** | **ایده:** IDE integration patterns، context providers، multi-file editing. **قرض نگیر:** به‌عنوان ابزار مستقیم؛ ARIA از Cursor API استفاده می‌کند. |

---

### ۱.۱۴ OpenHands Software Agent SDK

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/All-Hands-AI/OpenHands](https://github.com/All-Hands-AI/OpenHands) · **SDK:** [software-agent-sdk](https://github.com/All-Hands-AI/software-agent-sdk) · **مستندات:** [https://docs.all-hands.dev](https://docs.all-hands.dev) · **Stars:** 43k+ (main repo) |
| **چیست** | **AI software development agent** با sandbox execution. SDK برای ساخت modular agents با **capabilities**، **state management**، و **event-driven architecture**. پشتیبانی از browser, terminal, file operations. |
| **چرا مهم است** | الگوی **SDK design** و **capability-based architecture** برای ARIA مفید است. معماری event-driven مشابه WorkFinder. |
| **ابزار است یا ایده؟** | **ایده.** برای طراحی SDK و capability architecture. |
| **از چی و برای کجا** | **ایده:** SDK design patterns، capability organization، event architecture. **مرتبط:** معماری در [capability-catalog.md](capability-catalog.md) و [tool-adapter-contract.md](tool-adapter-contract.md). |

---

### ۱.۱۵ OctoTools (Extensible Tool Framework)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/octo-models/octotools](https://github.com/octo-models/octotools) · **مقاله:** [arXiv](https://arxiv.org/abs/2502.11271) · **Stars:** 1.4k+ |
| **چیست** | فریم‌ورک برای **training-free tool usage** با LLMs. هر tool یک **Tool Card** (JSON descriptor) دارد که input/output و usage را توضیح می‌دهد. **Planner** انتخاب می‌کند کدام tools لازمند، **Executor** آن‌ها را اجرا می‌کند. |
| **چرا مهم است** | الگوی **Tool Card** برای capability documentation و dynamic tool selection مفید است. |
| **ابزار است یا ایده؟** | **ایده.** برای طراحی capability descriptors و tool selection. |
| **از چی و برای کجا** | **ایده:** Tool Card pattern برای [capability-catalog.md](capability-catalog.md). **استفاده:** Dynamic capability discovery و planning. |

---

## ۲) ابزارهای پیشنهادی (اجزا و زیرساخت)

این ابزارها در معماری و [tool-adapter-contract.md](tool-adapter-contract.md) به‌صورت صریح یا ضمنی به‌کار رفته‌اند. همه **ابزار** هستند (استفادهٔ مستقیم یا ادغام).

| ابزار | لینک (رسمی) | نقش در WorkFinder | توضیح کوتاه |
|--------|-------------|-------------------|-------------|
| **Playwright** | [https://playwright.dev](https://playwright.dev) · [https://github.com/microsoft/playwright](https://github.com/microsoft/playwright) | Browser RPA؛ adapter اصلی وب برای MVP | فریم‌ورک اتوماسیون و تست وب از مایکروسافت؛ Chromium/Firefox/WebKit با یک API. برای باز/بستن صفحه، کلیک، فرم، اسکرین‌شات در Hand استفاده می‌شود. |
| **Selenium** | [https://www.selenium.dev](https://www.selenium.dev) | جایگزین Playwright برای browser automation | استاندارد دیرینهٔ اتوماسیون مرورگر؛ در قرارداد به‌عنوان گزینهٔ دیگر ذکر شده. |
| **Kafka** | [https://kafka.apache.org](https://kafka.apache.org) · [https://github.com/apache/kafka](https://github.com/apache/kafka) | Event Bus؛ trace و replay (ADR-001) | پلتفرم event streaming توزیع‌شده؛ برای topicها و correlation و replay در [event-model.md](event-model.md) استفاده می‌شود. |
| **Redpanda** | [https://redpanda.com](https://redpanda.com) | جایگزین سبک‌تر و سازگار با Kafka | سازگار با API کافکا؛ استقرار ساده‌تر و کارایی بالاتر؛ برای MVP و توسعه مناسب است. |
| **Redis** | [https://redis.io](https://redis.io) | state جاری session؛ cache (VLM/selector)؛ rate limit؛ TTL | پلتفرم دادهٔ real-time و در-memory؛ برای session، cache و dedup در طراحی استفاده می‌شود. |
| **Git** | [https://git-scm.com](https://git-scm.com) | versioned skills/policies/ui_refs؛ PR review | برای Artifact Store در [artifact-store.md](artifact-store.md)؛ Knowledge Artifacts در repo. |
| **MinIO / S3** | [https://min.io](https://min.io) · AWS S3 | object storage برای snapshotها و observations | برای حجم بالا؛ refs در event، payload در store. |
| **Ollama** | [https://ollama.com](https://ollama.com) · [https://github.com/ollama/ollama](https://github.com/ollama/ollama) | اجرای مدل‌های LLM/VLM محلی | برای Brain، Eye، ML؛ جزئیات در [runtime-models.md](runtime-models.md). |
| **WinAppDriver** | [https://github.com/microsoft/WinAppDriver](https://github.com/microsoft/WinAppDriver) · [https://microsoft.github.io/WinAppDriver](https://microsoft.github.io/WinAppDriver) | Desktop RPA (ویندوز) برای فاز بعد | سرویس اتوماسیون UI مایکروسافت؛ پروتکل WebDriver برای اپ‌های ویندوز؛ نمونهٔ Python در Repo. در [tool-adapter-contract.md](tool-adapter-contract.md) بخش Desktop RPA. |
| **pywinauto** | [https://github.com/pywinauto/pywinauto](https://github.com/pywinauto/pywinauto) · [https://pypi.org/project/pywinauto](https://pypi.org/project/pywinauto) · [مستندات](https://pywinauto.readthedocs.io/) | Desktop RPA (ویندوز)؛ backend جایگزین UIA/Win32 | کتابخانهٔ Python برای اتوماسیون GUI ویندوز؛ دو backend: Win32 و MS UI Automation (UIA). برای کلیک، تایپ، خواندن کنترل‌ها. |
| **AgentQL** | [https://github.com/tinyfish-io/agentql](https://github.com/tinyfish-io/agentql) · [https://docs.agentql.com](https://docs.agentql.com) | اتصال AI به وب؛ استخراج/تعامل با المنت‌ها | زبان کوئری و یکپارچه‌سازی Playwright برای تعامل با المنت‌های وب در مقیاس؛ مناسب فرم و استخراج داده در جریان اپلای. |
| **Cursor** | (محصول IDE/Agent) | adapter فاز ۳؛ chat، apply patch، run tests | در قرارداد به‌عنوان IDE/Dev Adapter ذکر شده. |
| **Moltbot (Molt.bot)** | [https://docs.molt.bot](https://docs.molt.bot) (مستندات) | toolkit ابزارها (web، parsing، file) به‌عنوان **adapter «tool provider»** | دستیار شخصی/عامل محلی با ابزارهای وب و گسترش مرورگر؛ در doc به‌نام «Molbot» آمده؛ ممکن است همان Moltbot (قبلاً Clawdbot) باشد. Hand می‌تواند toolهایش را به capabilityها map کند؛ نیاز به translation layer. |
| **LangGraph** | [https://github.com/langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) · [مستندات](https://langchain-ai.github.io/langgraph) | Brain orchestration؛ state management و multi-agent | فریم‌ورک برای stateful agents با State Graph، checkpointing، و HITL built-in. برای `core/brain/` orchestration. |
| **Mem0** | [https://github.com/mem0ai/mem0](https://github.com/mem0ai/mem0) · [مستندات](https://docs.mem0.ai) | Unified Memory System؛ cross-domain learning | سیستم حافظهٔ سه‌لایه (working/episodic/semantic) با 46k+ stars. برای `core/memory/`. |
| **pyautogui** | [https://github.com/asweigart/pyautogui](https://github.com/asweigart/pyautogui) · [مستندات](https://pyautogui.readthedocs.io) | Desktop input automation (mouse/keyboard) | کتابخانهٔ cross-platform برای کنترل موس و کیبورد؛ مکمل pywinauto برای desktop plugin. |
| **MCP Python SDK** | [https://github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) · [مستندات](https://modelcontextprotocol.io) | Plugin protocol؛ standardized tool integration | SDK برای پیاده‌سازی MCP servers/clients؛ استاندارد plugin communication در extensibility architecture. |
| **Crawl4AI** ⭐ | [https://github.com/unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) · [مستندات](https://docs.crawl4ai.com) | Web crawling برای JD extraction؛ LLM-ready | Web crawler بهینه برای LLM با 59k+ stars. Async، adaptive، markdown output. برای `ml.extract_job_info`. |
| **RPA Framework** | [https://github.com/robocorp/rpaframework](https://github.com/robocorp/rpaframework) · [مستندات](https://rpaframework.org) | کتابخانه‌های RPA آماده | مجموعه کتابخانه‌ها: Browser، Desktop، Email، Excel، PDF، Database، OpenAI. Apache-2.0. |
| **Stagehand** | [https://github.com/browserbase/stagehand](https://github.com/browserbase/stagehand) · [Python](https://github.com/browserbase/stagehand-python) | Self-healing browser automation | SDK با AI+code hybrid؛ self-healing وقتی UI تغییر می‌کند. 20k+ stars. برای UIRef resilience. |
| **AutoGen** | [https://github.com/microsoft/autogen](https://github.com/microsoft/autogen) · [مستندات](https://microsoft.github.io/autogen) | Multi-agent framework | Framework مایکروسافت با event-driven architecture و MCP support. 54k+ stars. HITL patterns. |

---

## ۳) پروژه‌های بیشتر (به‌درد WorkFinder می‌خورند)

این پروژه‌ها در جستجوهای دقیق گیت‌هاب، Hugging Face و اینترنت یافت شده‌اند و برای ایده یا ادغام با WorkFinder مفیدند.

---

### ۳.۱ CUA (Computer Use Agent)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/trycua/cua](https://github.com/trycua/cua) · **پلتفرم:** [https://trycua.com](https://trycua.com) · **مستندات:** [https://cua.ai/docs](https://cua.ai/docs) · **Quickstart (Dev):** [https://trycua.com/docs/quickstart-devs](https://trycua.com/docs/quickstart-devs) |
| **چیست** | زیرساخت اوپن‌سورس برای **computer-use agents**: سندباکس برای اجرای agent روی دسکتاپ کامل (macOS، لینوکس، ویندوز)، SDK برای ساخت و آموزش agentها، و بنچمارک برای ارزیابی. Cua Cloud سندباکس از راه دور (noVNC) با مقیاس‌پذیری و پشتیبانی از هر LLM. |
| **چرا برای WorkFinder** | برای **فاز Desktop** و **تست/ارزیابی** agentهای computer-use؛ سندباکس و بنچمارک مستقیم به‌کار می‌آید. |
| **ابزار یا ایده** | **ابزار (زیرساخت).** برای اجرا و ارزیابی Hand در محیط دسکتاپ؛ ایدهٔ سندباکس و SDK برای یادگیری و replay هم مفید است. |

---

### ۳.۲ Magentic-UI (Microsoft)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/microsoft/Magentic-UI](https://github.com/microsoft/Magentic-UI) · **مستندات:** [https://microsoft.github.io/magentic-ui](https://microsoft.github.io/magentic-ui) · **وبلاگ مایکروسافت:** [https://www.microsoft.com/en-us/research/blog/magentic-ui-an-experimental-human-centered-web-agent](https://www.microsoft.com/en-us/research/blog/magentic-ui-an-experimental-human-centered-web-agent) |
| **چیست** | پروژهٔ تحقیقاتی اوپن‌سورس مایکروسافت: **web agent انسان‌محور** که با کاربر روی وظایف وب همکاری می‌کند و به‌صورت real-time در مرورگر کار می‌کند. بر خلاف agentهای کاملاً خودکار، روی شفافیت و کنترل تأکید دارد؛ مناسب کارهای action-oriented فراتر از جستجوی ساده. |
| **چرا برای WorkFinder** | الگوی **human-centered** و **transparency** برای HITL و طراحی UX زمانی که کاربر باید تأیید یا اصلاح کند بسیار مرتبط است. |
| **ابزار یا ایده** | **عمدتاً ایده.** برای طراحی **HITL UI** و نحوهٔ نمایش وضعیت و درخواست تأیید از کاربر؛ نه لزوماً ادغام مستقیم به‌عنوان کتابخانه. |

---

### ۳.۳ NeuralAgent

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/withneural/neuralagent](https://github.com/withneural/neuralagent) · **وب‌سایت:** [https://getneuralagent.com](https://getneuralagent.com) |
| **چیست** | agent اوپن‌سورس که روی دسکتاپ زندگی می‌کند و با رایانه مثل کاربر تعامل می‌کند: تایپ، کلیک، مرورگر، پر کردن فرم. پشتیبانی از چند LLM (Anthropic، OpenAI، Azure، AWS، Gemini، **Ollama**) و چند modal (متن + vision). از pyautogui برای اتوماسیون دسکتاپ و در ویندوز از WSL برای اتوماسیون مرورگر استفاده می‌کند. |
| **چرا برای WorkFinder** | معماری مشابه «عامل روی دسکتاپ + چند LLM + vision»؛ برای **ادغام با Ollama** و الگوی ماژولار (planning، classification، suggestion) ایده می‌دهد. |
| **ابزار یا ایده** | **هر دو.** می‌توانی از کد/معماری به‌عنوان مرجع adapter دسکتاپ و اتصال Ollama استفاده کنی؛ یا فقط ایدهٔ ماژول‌های تخصصی (planning / classification) را بگیری. |

---

### ۳.۴ smolagents (Hugging Face)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/huggingface/smolagents](https://github.com/huggingface/smolagents) · **مستندات:** [https://huggingface.co/docs/smolagents](https://huggingface.co/docs/smolagents) · **اتوماسیون مرورگر:** [https://huggingface.co/docs/smolagents/examples/web_browser](https://huggingface.co/docs/smolagents/examples/web_browser) |
| **چیست** | کتابخانهٔ Python Hugging Face برای ساخت agent با کمترین کد: **CodeAgent** (اجرای اکشن با کد) و **ToolCallingAgent**؛ مدل-اگنوستیک (Hugging Face Hub، OpenAI، Anthropic، Ollama). پشتیبانی از متن، vision، ویدیو، صدا. ابزار داخلی شامل جستجو، بازدید صفحه، اجرای کد؛ مثال **اتوماسیون مرورگر با VLM** (مثلاً Qwen2-VL) برای navigate، click، search، popup، استخراج اطلاعات. |
| **چرا برای WorkFinder** | الگوی agent با ابزار و پشتیبانی از **Ollama و VLM** برای مرورگر؛ نزدیک به ترکیب Eye + Hand در وب. |
| **ابزار یا ایده** | **هر دو.** می‌توانی از smolagents به‌عنوان لایهٔ agent یا مجموعه ابزار استفاده کنی؛ یا فقط ایدهٔ **اتوماسیون مرورگر با VLM** و ترکیب با Ollama را بگیری برای Eye/Hand. |

---

### ۳.۵ Playwright MCP (Model Context Protocol)

| مورد | توضیح |
|------|--------|
| **لینک‌ها** | **GitHub:** [https://github.com/microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) · **NPM:** [@playwright/mcp](https://www.npmjs.com/package/@playwright/mcp) · **مستندات:** [https://playwright.dev/agents](https://playwright.dev/agents) · **Browser Automation:** [https://playwright.dev/agents/playwright-mcp-browser-automation](https://playwright.dev/agents/playwright-mcp-browser-automation) |
| **چیست** | سرور MCP برای Playwright تا agentهای AI (مثل GitHub Copilot) با **دستور زبان طبیعی** مرورگر را کنترل کنند. به‌جای مدل‌های vision سنگین از **accessibility snapshot** (نمایش ساختاریافتهٔ صفحه) استفاده می‌کند؛ سریع و سبک. برای تست، باگ‌یابی، و اتوماسیون وظایف چندمرحله‌ای. |
| **چرا برای WorkFinder** | اگر Brain یا Hand را با MCP ادغام کنی، Playwright MCP یک **adapter آماده** برای capabilityهای وب است؛ ایدهٔ «accessibility snapshot به‌جای فقط screenshot» برای کاهش وابستگی به VLM مفید است. |
| **ابزار یا ایده** | **ابزار.** به‌عنوان یک MCP server در کنار Hand برای مرورگر؛ یا ایدهٔ snapshot-based برای observation در [event-model](event-model.md). |

---

### ۳.۶ لیست‌های «Awesome» و دیتاست/بنچمارک

| مورد | لینک | توضیح |
|------|------|--------|
| **Awesome GUI Agents** | [ccai-lab/awesome-gui-agents](https://github.com/ccai-lab/awesome-gui-agents) · [ZJU-REAL/Awesome-GUI-Agents](https://github.com/ZJU-REAL/Awesome-GUI-Agents) (مقاله: arxiv.org/abs/2504.13865) · [supernalintelligence/Awesome-Gui-Agents](https://github.com/supernalintelligence/Awesome-Gui-Agents) | لیست‌های گردآوری‌شده از فریم‌ورک‌ها و ابزارهای GUI agent؛ ZJU-REAL شامل AAAI/ICLR و منابع جدیدتر است. |
| **OSWorld** | [https://github.com/xlang-ai/OSWorld](https://github.com/xlang-ai/OSWorld) · [https://os-world.github.io](https://os-world.github.io) · [مقاله (NeurIPS 2024)](https://arxiv.org/abs/2405.14573) | بنچمارک **۳۶۹ تسک واقعی** روی محیط واقعی (Ubuntu/Windows/macOS) برای agentهای چندوجهی؛ برای ارزیابی و regression Hand/Eye. |
| **AndroidWorld** | [https://github.com/google-research/android_world](https://github.com/google-research/android_world) · [سایت](https://google-research.github.io/android_world/) | بنچمارک داینامیک اندروید (۱۱۶ تسک، ۲۰ اپ) با پاداش پایدار؛ برای فاز موبایل یا الگوی ارزیابی. |
| **GUI-360 (Microsoft)** | [https://huggingface.co/papers/2511.04307](https://huggingface.co/papers/2511.04307) · [arXiv:2511.04307](https://arxiv.org/abs/2511.04307) | دیتاست و بنچمارک برای computer-using agents (بیش از ۱.۲M قدم اکشن در اپلیکیشن‌های آفیس ویندوز)؛ سه تسک: GUI Grounding، Screen Parsing، Action Prediction. |
| **WorldGUI** | [https://huggingface.co/papers/2502.08047](https://huggingface.co/papers/2502.08047) | بنچمارک تست GUI با حالت اولیهٔ متغیر در ۱۰ اپ (PowerPoint، VSCode، Adobe و غیره)؛ برای regression و ارزیابی. |
| **CoAct-1 (Coding as Actions)** | [https://github.com/SalesforceAIResearch/CoAct-1](https://github.com/SalesforceAIResearch/CoAct-1) · [مقاله (Hugging Face)](https://huggingface.co/papers/2508.03923) | ترکیب کنترل GUI با اجرای کد (Python/Bash)؛ Orchestrator بین GUI Operator و Programmer. **ایده برای کجا:** قابلیت «Coder» در WorkFinder وقتی Hand به اسکریپت/خودکارسازی نیاز دارد. |

---

### ۳.۷ پروژه‌های مرتبط با Job-Apply و اتوماسیون اپلای

این پروژه‌ها مستقیماً در حوزهٔ **اتوماسیون اپلای شغل** یا **اتصال LLM به وب برای فرم/داده** هستند؛ برای ایده یا ادغام با جریان Search → Extract → Match → Apply مفیدند.

| مورد | لینک‌ها | چیست | چرا برای WorkFinder | ابزار یا ایده | از چی و برای کجا |
|------|---------|------|---------------------|----------------|-------------------|
| **ApplyWizard** | [GitHub: mohammed97ashraf/ApplyWizard](https://github.com/mohammed97ashraf/ApplyWizard) | اتوماسیون اپلای با AI: LangChain، ReAct Agent، **AgentQL** برای پر کردن فرم و تعامل با المنت‌های وب. | نزدیک‌ترین پروژهٔ اوپن‌سورس به جریان «جستجو → فرم → اپلای»؛ از AgentQL برای استخراج/فرم استفاده می‌کند. | **هر دو.** می‌توانی از AgentQL به‌عنوان ابزار در Hand استفاده کنی؛ یا فقط **ایدهٔ** جریان (form extraction، submit) را بگیری. | **ابزار:** AgentQL برای capabilityهای web.extract_* و web.fill_*. **ایده:** ترتیب گام‌ها و یکپارچه‌سازی با LLM. |
| **genai-job-agents** | [GitHub: touhi99/genai-job-agents](https://github.com/touhi99/genai-job-agents) | agent با LangChain/LangGraph: تحلیل CV، جستجوی شغل از API، تولید خودکار cover letter برای هر آگهی. | الگوی **JD ↔ Resume** و تولید cover letter؛ مکمل ml.match_job_to_profile و ml.generate_cover_letter در [capability-catalog.md](capability-catalog.md). | **ایده.** روی UI automation و HITL تمرکز ندارد؛ برای **مدل task (match + cover letter)** و pipeline داده ایده بگیر. | **ایده:** جریان Match → Decide → (اختیاری) Generate Cover Letter؛ نگاشت به capabilityهای ml.* و agent.decide_apply_or_skip. |
| **jobber-init** | [GitHub: nischalj10/jobber-init](https://github.com/nischalj10/jobber-init) | agent مرورگر که بر اساس رزومه به‌صورت خودکار جستجو و اپلای می‌کند. | مرجع ساده برای «browser agent + resume → search & apply»؛ بدون Event-sourcing و Learning. | **ایده.** برای **flow سطح بالا** و ترتیب search → apply؛ نه به‌عنوان هستهٔ Hand/Brain. | **ایده:** ترتیب گام‌ها؛ در WorkFinder Brain + Learning و UIRef را حفظ کن. |

**نکته:** سرویس تجاری مثل AiApply (aiapply.co) الگوی «match → auto-apply → interview» را نشان می‌دهد؛ برای الهام محصول مفید است، نه به‌عنوان ابزار ادغام.

---

### ۳.۸ پروژه‌های کلیدی جدید (R&D ۲۰۲۶-۰۲)

این پروژه‌ها در R&D گسترده کشف شدند و برای ARIA **حیاتی** هستند:

---

#### ۳.۸.۱ AIHawk (Jobs_Applier_AI_Agent) ⭐ مهم

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [feder-cr/Jobs_Applier_AI_Agent_AIHawk](https://github.com/feder-cr/Jobs_Applier_AI_Agent_AIHawk) · **Stars:** 29.3k+ |
|| **چیست** | ابزار اتوماسیون اپلای شغل با AI که روی **LinkedIn** کار می‌کند. کاربر resume و preferences را می‌دهد و AIHawk به‌صورت خودکار برای شغل‌های مناسب اپلای می‌کند. |
|| **چرا مهم است** | **نزدیک‌ترین پروژه به فاز ۱ ARIA!** ۲۹k stars، AGPL-3.0 license، LinkedIn automation، job matching. |
|| **ابزار یا ایده** | **هر دو (Clone + Idea).** Flow و job matching logic را می‌توان استفاده کرد؛ ولی Brain/Learning/Event-sourcing ندارد. |
|| **از چی و برای کجا** | **Clone:** `vendor/aihawk/` برای LinkedIn adapter و job matching logic. **Idea:** Flow کلی apply، form filling patterns. **استفاده نکن:** به‌عنوان Brain کامل. |

---

#### ۳.۸.۲ OpenClaw (Molbot/Moltbot سابق) ⭐ مهم

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [openclaw/openclaw](https://github.com/openclaw/openclaw) · **Docs:** [docs.molt.bot](https://docs.molt.bot) · **Stars:** 142k+ |
|| **چیست** | دستیار شخصی AI که روی هر OS کار می‌کند: email، calendar، flight check-in، WhatsApp/Telegram integration. Memory و context پایدار، ۲۴/۷ اجرا، Skill-based architecture. |
|| **چرا مهم است** | **دقیقاً همان vision که برای ARIA داریم!** Skill directory، agent runtime، multi-platform، persistent memory. |
|| **ابزار یا ایده** | **ایده (قوی).** معماری TypeScript است و ما Python می‌نویسیم؛ ولی Skill architecture و Gateway pattern بسیار مفیدند. |
|| **از چی و برای کجا** | **Idea:** Skill/capability architecture، Gateway pattern، Cron jobs، Multi-platform agents. **استفاده نکن:** Clone مستقیم (TypeScript vs Python). |

---

#### ۳.۸.۳ Skyvern ⭐ مهم

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [Skyvern-AI/skyvern](https://github.com/Skyvern-AI/skyvern) · **Docs:** [docs.skyvern.com](https://docs.skyvern.com) · **Stars:** 20k+ |
|| **چیست** | اتوماسیون مرورگر با AI که **computer vision** برای شناسایی فرم‌ها استفاده می‌کند — بدون نیاز به HTML selectors! Multi-step workflows، CAPTCHA solving، 2FA support. |
|| **چرا مهم است** | **Vision-first approach** دقیقاً مثل Eye در ARIA. Form filling بدون DOM reliance، مقاوم به تغییر UI. |
|| **ابزار یا ایده** | **ابزار (Clone).** برای `plugins/job_apply/` به‌عنوان form filling engine. |
|| **از چی و برای کجا** | **Clone:** `vendor/skyvern/` برای form filling با vision. **مزیت:** CAPTCHA handling، dynamic forms. |

---

#### ۳.۸.۴ Crawl4AI ⭐ مهم

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai) · **Docs:** [docs.crawl4ai.com](https://docs.crawl4ai.com) · **Stars:** 59k+ (#1 Trending!) |
|| **چیست** | Web crawler بهینه‌شده برای LLM و AI agents. Async، adaptive crawling، markdown output، multi-browser support. |
|| **چرا مهم است** | برای **JD extraction** و **web scraping** در job_apply plugin. ۵۹k stars، Apache-2.0، LLM-ready output. |
|| **ابزار یا ایده** | **ابزار (pip install).** |
|| **از چی و برای کجا** | **ابزار:** `adapters/crawler/` برای JD extraction. **استفاده:** `ml.extract_job_info` capability. |

---

#### ۳.۸.۵ Stagehand

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [browserbase/stagehand](https://github.com/browserbase/stagehand) · **Python:** [stagehand-python](https://github.com/browserbase/stagehand-python) · **Stars:** 20k+ |
|| **چیست** | SDK اتوماسیون مرورگر که AI و code را ترکیب می‌کند. Self-healing (وقتی UI تغییر می‌کند adapt می‌شود)، auto-caching، natural language actions. |
|| **چرا مهم است** | **Self-healing** برای UIRef resilience. ترکیب deterministic code با AI flexibility. |
|| **ابزار یا ایده** | **ایده.** الگوی self-healing و AI+code hybrid برای Hand. |
|| **از چی و برای کجا** | **Idea:** Self-healing UIRef، AI+code hybrid execution در Hand. |

---

#### ۳.۸.۶ LaVague

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [lavague-ai/LaVague](https://github.com/lavague-ai/LaVague) · **Docs:** [docs.lavague.ai](https://docs.lavague.ai) · **Stars:** 6.3k |
|| **چیست** | Framework برای ساخت AI Web Agents با معماری **World Model + Action Engine**. Selenium/Playwright drivers، Gradio UI. |
|| **چرا مهم است** | معماری **World Model** (perception) + **Action Engine** (execution) شبیه Eye + Hand در ARIA. |
|| **ابزار یا ایده** | **ایده.** برای معماری Eye↔Hand. |
|| **از چی و برای کجا** | **Idea:** World Model pattern برای observation → instruction → action flow. |

---

#### ۳.۸.۷ RPA Framework (Robocorp)

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [robocorp/rpaframework](https://github.com/robocorp/rpaframework) · **Docs:** [rpaframework.org](https://rpaframework.org) · **Stars:** 1.5k |
|| **چیست** | مجموعه کتابخانه‌های RPA برای Python: Browser، Desktop، Email، Excel، PDF، Database، AWS، Google، OpenAI. |
|| **چرا مهم است** | **کتابخانه‌های آماده** برای adapters. Email، Excel، PDF processing. |
|| **ابزار یا ایده** | **ابزار (pip install).** |
|| **از چی و برای کجا** | **ابزار:** `adapters/*/` برای Email، Excel، PDF. **استفاده:** Desktop automation capabilities. |

---

#### ۳.۸.۸ AutoGen (Microsoft)

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [microsoft/autogen](https://github.com/microsoft/autogen) · **Docs:** [microsoft.github.io/autogen](https://microsoft.github.io/autogen) · **Stars:** 54k+ |
|| **چیست** | Framework مایکروسافت برای multi-agent systems. v0.4 با async event-driven architecture، OpenTelemetry، MCP support. |
|| **چرا مهم است** | **Event-driven architecture** و **MCP integration** مثل ARIA. Human-in-the-loop patterns. |
|| **ابزار یا ایده** | **ایده + ابزار.** الگوهای HITL و event-driven. |
|| **از چی و برای کجا** | **Idea:** HITL patterns (NEVER/TERMINATE/ALWAYS)، event-driven orchestration. **ابزار:** AgentChat برای conversational agents. |

---

#### ۳.۸.۹ n8n (Workflow Automation)

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [n8n-io/n8n](https://github.com/n8n-io/n8n) · **Docs:** [docs.n8n.io](https://docs.n8n.io) · **Stars:** 140k+ |
|| **چیست** | Platform اتوماسیون workflow با ۵۰۰+ integration و AI agent capabilities. Multi-agent systems، RAG، planning agents. |
|| **چرا مهم است** | الگوی **workflow orchestration** و **HITL guardrails**. ۱۴۰k stars. |
|| **ابزار یا ایده** | **ایده.** برای workflow design و guardrails. |
|| **از چی و برای کجا** | **Idea:** Workflow patterns، HITL guardrails، integration architecture. |

---

#### ۳.۸.۱۰ Notte

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [nottelabs/notte](https://github.com/nottelabs/notte) · **Docs:** [docs.notte.cc](https://docs.notte.cc) · **Stars:** 1.8k |
|| **چیست** | Framework برای browser agents با natural language. Credential vault، anti-detection، session replays، debugging studio. |
|| **چرا مهم است** | **Credential vault** و **session replay** برای security و debugging در ARIA. |
|| **ابزار یا ایده** | **ایده.** |
|| **از چی و برای کجا** | **Idea:** Credential management، session replay، anti-detection patterns. |

---

#### ۳.۸.۱۱ Browserable

|| مورد | توضیح |
||------|--------|
|| **لینک‌ها** | **GitHub:** [browserable/browserable](https://github.com/browserable/browserable) · **Docs:** [browserable.ai](https://browserable.ai) |
|| **چیست** | Browser automation با **90.4% benchmark** (vs Computer Use 52%, Operator 87%). Self-hostable، JS SDK، REST API. |
|| **چرا مهم است** | **بهترین benchmark** در browser automation! |
|| **ابزار یا ایده** | **ایده.** الگوهای browser automation با benchmark بالا. |
|| **از چی و برای کجا** | **Idea:** High-performance browser automation patterns. |

---

## ۴) خلاصهٔ استفاده در ARIA (WorkFinder)

### ۴.۱ پروژه‌های حیاتی (باید استفاده شوند)

| منبع | ابزار/ایده | از چی و برای کجا | Stars |
|------|-----------|------------------|-------|
| **AIHawk** ⭐ | Clone + Idea | `vendor/aihawk/` — LinkedIn adapter، job matching | 29k |
| **Skyvern** ⭐ | Clone | `vendor/skyvern/` — Form filling با vision | 20k |
| **Crawl4AI** ⭐ | ابزار (pip) | `adapters/crawler/` — JD extraction | 59k |
| **LangGraph** | ابزار + ایده | `core/brain/` — orchestration | 24k |
| **Mem0** | Clone | `core/memory/` — unified memory | 46k |
| **browser-use** | Clone | `vendor/browser-use/` — browser automation | 77k |
| **OpenAdapt** | Clone | `vendor/openadapt/` — desktop learn-by-demo | 1.5k |
| **MCP SDK** | ابزار (pip) | `plugins/*/` — plugin protocol | 7k |
| **RPA Framework** | ابزار (pip) | `adapters/*/` — Email/Excel/PDF | 1.5k |

### ۴.۲ پروژه‌های مفید (ایده + الگو)

| منبع | ایده برای | Stars |
|------|----------|-------|
| **OpenClaw** (Molbot) | Skill architecture، Gateway، Multi-platform | 142k |
| **AutoGen** | HITL patterns، Event-driven | 54k |
| **n8n** | Workflow orchestration، Guardrails | 140k |
| **Stagehand** | Self-healing UIRef، AI+code hybrid | 20k |
| **LaVague** | World Model + Action Engine pattern | 6k |
| **Notte** | Credential vault، Session replay | 1.8k |
| **Browserable** | High-performance patterns (90.4% benchmark) | — |
| **Magentic-UI** | Human-centered UI، HITL design | — |

### ۴.۳ سایر ابزارها

| منبع | ابزار/ایده | استفاده |
|------|-----------|---------|
| **AgentQL** | ابزار | Web element extraction |
| **pyautogui** | ابزار (pip) | Desktop mouse/keyboard |
| **Windows-Use** | ابزار | Windows desktop adapter |
| **Playwright MCP** | ابزار | MCP browser adapter |
| **smolagents** | ابزار + ایده | VLM browser automation |
| **AskUI** | ایده | Vision-first design |

**تمایز ARIA:** Event-sourcing برای replay/learning، Corrective Demonstration (human click → skill/ui_ref/policy)، Multi-domain extensibility، و جداسازی شفاف Brain / Eye / Hand / Memory / Learning.

---

## ۵) Clone کنید vs Idea بگیرید

این جدول مشخص می‌کند کدام پروژه‌ها را باید Clone/Use کنید و کدام‌ها فقط منبع ایده هستند.

### ۵.۱ Clone/Vendor (Fork و Customize)

این پروژه‌ها در `vendor/` قرار می‌گیرند چون نیاز به customization دارند:

| پروژه | مسیر در ARIA | چرا Clone/Vendor | Stars |
|-------|--------------|------------------|-------|
| **AIHawk** ⭐ | `vendor/aihawk/` | LinkedIn job apply logic، job matching | 29k |
| **Skyvern** ⭐ | `vendor/skyvern/` | Form filling با vision، CAPTCHA handling | 20k |
| **browser-use** | `vendor/browser-use/` | Browser automation، HITL hooks | 77k |
| **OpenAdapt** | `vendor/openadapt/` | Learn-by-demo، Skill extraction | 1.5k |

### ۵.۲ pip install (استفاده بدون تغییر)

این پروژه‌ها را فقط install می‌کنیم — Clone نمی‌کنیم:

| پروژه | استفاده | چرا pip |
|-------|---------|---------|
| **LangGraph** | `core/brain/` | API کافی، checkpointing built-in |
| **Mem0** | `core/memory/` | API کافی، production-ready |
| **MCP Python SDK** | `plugins/*/` | استاندارد، تغییر نمی‌دهیم |
| **Crawl4AI** | `adapters/crawler/` | API کافی، LLM-ready output |
| **RPA Framework** | `adapters/*/` | کتابخانه‌های آماده |
| **pyautogui** | `adapters/desktop/` | Stable، تغییر نمی‌خواهد |
| **AgentQL** | `adapters/web/` | API کافی |

### ۵.۳ Idea (فقط الگوبرداری)

| پروژه | الگو/ایده برای | چرا فقط Idea | Stars |
|-------|----------------|--------------|-------|
| **OpenClaw** (Molbot) | Skill architecture، Gateway | TypeScript (ما Python) | 142k |
| **AutoGen** | HITL patterns، Event-driven | الگوی HITL می‌گیریم | 54k |
| **n8n** | Workflow orchestration | الگوی guardrails | 140k |
| **Stagehand** | Self-healing UIRef | الگوی AI+code hybrid | 20k |
| **LaVague** | World Model + Action Engine | الگوی Eye↔Hand | 6k |
| **Browserable** | High-performance patterns | Benchmark reference | — |
| **Notte** | Credential vault، Replay | Security patterns | 1.8k |
| **Magentic-UI** | HITL UI design | UI/UX patterns | — |
| **Continue.dev** | IDE integration | الگوی Cursor plugin | 31k |
| **OctoTools** | Tool Card pattern | Capability documentation | 1.4k |
| **AskUI** | Vision-first design | Eye architecture | — |
| **ScreenAgent** | Agent loop pattern | observe→think→act | — |
| **OpenHands SDK** | SDK design | capability-based | 43k |
| **UI-TARS** | Task decomposition | System-2 reasoning | — |

### ۵.۳ راهنمای تصمیم‌گیری

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Clone vs Idea Decision Tree                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  آیا production-ready است؟ ──────┬────────── نه ──→ Idea بگیر     │
│                                  │                                  │
│                                 بله                                 │
│                                  │                                  │
│  آیا با معماری ARIA سازگار است؟ ─┬────────── نه ──→ Idea بگیر     │
│                                  │                                  │
│                                 بله                                 │
│                                  │                                  │
│  آیا maintainer فعال دارد؟ ──────┬────────── نه ──→ Fork کن       │
│                                  │                                  │
│                                 بله                                 │
│                                  │                                  │
│                            Clone/Use کن                             │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ۶) وابستگی به بقیهٔ گزارش‌ها

- **معماری:** [architecture.md](architecture.md) — Vision و Brain / Hand / Eye / Memory / Learning.
- **Extensibility:** [extensibility-architecture.md](extensibility-architecture.md) — Plugin system و MCP integration.
- **Memory:** [unified-memory.md](unified-memory.md) — Mem0 integration و cross-domain learning.
- **قرارداد adapterها:** [tool-adapter-contract.md](tool-adapter-contract.md) — Playwright، Molbot، Cursor، Desktop RPA.
- **Capability‌ها:** [capability-catalog.md](capability-catalog.md) — Tool Card pattern.
- **مدل‌های رانتایم:** [runtime-models.md](runtime-models.md) — Ollama و نقش‌ها.
- **Event و Replay:** [event-model.md](event-model.md).
- **ساختار کد:** [project-structure.md](project-structure.md) — پوشه‌بندی core/plugins/adapters.
