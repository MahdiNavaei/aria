# گزارش بررسی MCP — بدون تغییر کد

**تاریخ:** 2026-02-18

---

## ۱. MCP endpoint در backend — مقدار resolve شده

**مقدار `ARIA_MCP_ENDPOINT` در env:** تنظیم نشده (خالی)

**مقدار endpoint در `GET /api/mcp/status` (diagnostics.endpoint):**
```
stdio://node
```

**مقدار پیش‌فرض در config (`src/aria/config/mcp.py`):**
```
stdio://cursor-mcp-server
```

**توضیح:** هنگام connect با `command: ["node", "tools/cursor-mcp-server.js"]`، مقدار ذخیره‌شده در diagnostics به‌صورت `stdio://node` نمایش داده می‌شود. مقدار کامل resolve شده در کد به‌صورت `stdio://{command}` است که شامل مسیر کامل اسکریپت می‌شود.

---

## ۲. لیست ابزارهای MCP بعد از connect

**تعداد کل:** 33 tool

**ابزارهای مرتبط با browser (navigate / screenshot / open / page):**

| Tool | توضیح |
|------|-------|
| `cursor.playwright_navigate` | ناوبری به URL |
| `cursor.playwright_get` | باز کردن صفحه (alias برای navigate) |
| `cursor.playwright_screenshot` | گرفتن اسکرین‌شات |
| `cursor.playwright_click` | کلیک |
| `cursor.playwright_fill` | پر کردن فیلد |
| `cursor.playwright_hover` | هاور |
| `cursor.playwright_go_back` | بازگشت |
| `cursor.playwright_go_forward` | جلو رفتن |
| `cursor.playwright_get_visible_html` | HTML قابل مشاهده |
| `cursor.playwright_get_visible_text` | متن قابل مشاهده |
| `cursor.playwright_close` | بستن مرورگر |
| `cursor.playwright_resize` | تغییر اندازه |
| `cursor.playwright_select` | انتخاب گزینه |
| `cursor.playwright_press_key` | فشردن کلید |
| `cursor.playwright_drag` | درگ |
| `cursor.playwright_upload_file` | آپلود فایل |
| `cursor.playwright_save_as_pdf` | ذخیره PDF |
| `cursor.playwright_console_logs` | لاگ کنسول |
| `cursor.playwright_custom_user_agent` | تنظیم user agent |
| `cursor.playwright_iframe_click` | کلیک در iframe |
| `cursor.playwright_iframe_fill` | پر کردن در iframe |
| `cursor.playwright_click_and_switch_tab` | کلیک و تعویض تب |
| `cursor.playwright_expect_response` | انتظار پاسخ |
| `cursor.playwright_assert_response` | تأیید پاسخ |
| `cursor.playwright_evaluate` | اجرای JS |
| `cursor.playwright_delete` | درخواست DELETE |
| `cursor.playwright_patch` | درخواست PATCH |
| `cursor.playwright_post` | درخواست POST |
| `cursor.playwright_put` | درخواست PUT |
| `cursor.start_codegen_session` | شروع session کدژن |
| `cursor.end_codegen_session` | پایان session کدژن |
| `cursor.get_codegen_session` | دریافت session کدژن |
| `cursor.clear_codegen_session` | پاک کردن session کدژن |

---

## ۳. محل رخ‌دادن timeout

**بدون لاگ خطای واقعی، محل‌های شناخته‌شده timeout در کد:**

| محل | Tool/Action | مدت | منبع |
|-----|-------------|-----|------|
| **اتصال MCP** | connect | 8 ثانیه | `src/aria/config/mcp.py` → `connect_timeout_seconds: 8.0` |
| **Navigation** | `cursor.playwright_navigate` | 30000ms (پیش‌فرض) | `vendor/mcp-playwright/src/tools/browser/navigation.ts` → `timeout: args.timeout \|\| 30000` |
| **اجرای tool** | `session.call_tool()` | بدون timeout صریح | `src/aria/core/mcp/client.py` — فراخوانی مستقیم بدون `asyncio.wait_for` |

**کدهای خطای MCP مرتبط با timeout:**
- `MCP_TIMEOUT` — در `_classify_connect_error` برای `TimeoutError` یا پیام حاوی "timeout"

**برای تعیین دقیق tool و action:** نیاز به لاگ خطای واقعی (متن کامل error + مدت زمان تا timeout) است.

---

## ۴. مسیرهای vendor و wrapper

**آیا هر دو مسیر وجود دارند؟**

| مسیر | وجود |
|------|------|
| `vendor/mcp-playwright/` | بله |
| `vendor/playwright-mcp/` | بله |

**کدام مسیر توسط wrapper اجرا می‌شود؟**

فقط **`vendor/mcp-playwright`** اجرا می‌شود.

**مسیر دقیق اجراشده توسط `tools/cursor-mcp-server.js`:**
```
D:\Projects\WorkFinder\vendor\mcp-playwright\dist\index.js
```

**منطق در wrapper (خط 45–50):**
```javascript
function resolveVendorEntry(rootDir) {
  const envEntry = process.env.ARIA_MCP_VENDOR_ENTRY;
  if (envEntry && fs.existsSync(envEntry)) {
    return path.resolve(envEntry);
  }
  return path.resolve(rootDir, "vendor", "mcp-playwright", "dist", "index.js");
}
```

**نتیجه:** `vendor/playwright-mcp` در این wrapper استفاده نمی‌شود و فقط `vendor/mcp-playwright` اجرا می‌شود.
