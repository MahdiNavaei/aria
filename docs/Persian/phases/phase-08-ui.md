---
title: "Phase 8: UI & Dashboard — رابط کاربری و داشبورد"
version: v2
date: "2026-02-04"
status: in_progress
---

# فاز ۸: رابط کاربری حرفه‌ای ARIA | Phase 8: Professional ARIA UI

<div align="center">

**🌐 Bilingual (Persian/English) | Human-Centered | Real-time Dashboard**

</div>

---

## 📚 R&D Summary | خلاصه تحقیقات

### پروژه‌های الهام‌بخش | Inspiration Sources

| پروژه | ستاره | ویژگی کلیدی | چه یاد گرفتیم |
|-------|-------|-------------|---------------|
| **[Magentic-UI](https://github.com/microsoft/magentic-ui)** | 9.6k | Human-in-the-loop, Co-Planning, Action Guards | طراحی human-centered، plan editor، approval workflow |
| **[AG-UI Protocol](https://github.com/ag-ui-protocol/ag-ui)** | 11.7k | Agent-User Interaction | پروتکل استاندارد تعامل agent با UI |
| **[Skyvern](https://skyvern.com)** | - | Vision-based automation | Workflow blocks، task visualization |
| **[n8n](https://n8n.io)** | 50k+ | Workflow automation | Progressive disclosure، webhook integration |
| **[Agent-UI by Agno](https://github.com/agno-agi/agent-ui)** | 1.6k | Modern chat interface | Next.js patterns، modern design |

### Best Practices یافته‌شده

#### 1. Human-in-the-Loop (از Magentic-UI)
- **Co-Planning**: کاربر می‌تواند plan را قبل از اجرا ببیند و ویرایش کند
- **Co-Tasking**: امکان interrupt و guide کردن agent در حین اجرا
- **Action Guards**: تأیید انسانی برای اکشن‌های حساس

#### 2. Real-time Dashboard (از تحقیقات WebSocket)
- **Transport Negotiation**: WebSocket → SSE → Polling (graceful degradation)
- **Batch Updates**: به جای re-render هر پیام، batch کردن
- **Auto-reconnection**: با exponential backoff
- **Heartbeat Monitoring**: برای تشخیص disconnect

#### 3. RTL/Bilingual Support (از تحقیقات فارسی)
- **CSS Logical Properties**: استفاده از `margin-inline-start` به جای `margin-left`
- **Icon Mirroring**: آیکون‌های جهت‌دار باید mirror شوند
- **Font Stack**: Vazirmatn برای فارسی، Space Grotesk برای انگلیسی
- **Calendar Conversion**: تبدیل تاریخ میلادی به شمسی

---

## 🎯 اهداف فاز | Phase Goals

### اهداف اصلی
1. **Bilingual UI**: پشتیبانی کامل فارسی و انگلیسی با تغییر زبان آنی
2. **Human-Centered Design**: الهام از Magentic-UI برای HITL
3. **Real-time Updates**: WebSocket با graceful degradation
4. **Professional Aesthetics**: طراحی مدرن و زیبا
5. **Accessibility**: رعایت استانداردهای a11y

### Feature List

| Feature | Priority | Status | Notes |
|---------|----------|--------|-------|
| Bilingual (FA/EN) | P0 | 🔄 | Full i18n support |
| RTL Layout | P0 | 🔄 | CSS Logical Properties |
| Live Browser View | P0 | ✅ | Screenshot streaming |
| HITL Panel | P0 | ✅ | Approval workflow |
| Chat Interface | P0 | ✅ | Voice support |
| Activity Log | P1 | ✅ | Filterable, searchable |
| Plan Editor | P1 | 🆕 | از Magentic-UI |
| Step Progress | P1 | ✅ | Visual timeline |
| Dark Mode | P1 | 🆕 | Auto-detect |
| Keyboard Shortcuts | P2 | 🆕 | Power users |
| Mobile Responsive | P2 | 🆕 | Touch-friendly |

---

## 🏗️ Architecture | معماری

### Component Hierarchy

```
src/aria/ui/
├── app.py                    # Main entry + routing
├── i18n/                     # 🆕 Internationalization
│   ├── __init__.py
│   ├── translations.py       # FA/EN translations
│   └── utils.py              # Language detection
├── components/
│   ├── __init__.py
│   ├── layout/               # 🆕 Layout components
│   │   ├── header.py         # Top bar + language switch
│   │   ├── sidebar.py        # Navigation + settings
│   │   └── footer.py         # Status + help
│   ├── browser_view.py       # Live browser + controls
│   ├── chat.py               # Chat + voice input
│   ├── hitl_panel.py         # Human-in-the-loop
│   ├── activity_log.py       # Event log
│   ├── step_panel.py         # Current step
│   ├── plan_editor.py        # 🆕 Plan view/edit
│   ├── status_bar.py         # Session status
│   └── metrics.py            # 🆕 Live metrics
├── pages/
│   ├── __init__.py
│   ├── 1_Dashboard.py        # Main dashboard
│   ├── 2_Jobs.py             # Job management
│   ├── 3_Analytics.py        # Statistics
│   └── 4_Settings.py         # Configuration
└── styles/
    ├── theme.css             # Design system
    ├── rtl.css               # RTL overrides
    ├── dark.css              # 🆕 Dark theme
    └── animations.css        # 🆕 Micro-interactions
```

### Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         Streamlit UI                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Session    │───▶│    State     │───▶│  Components  │       │
│  │    State     │    │   Manager    │    │   Render     │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                   │                   │                │
│         │                   │                   │                │
│         ▼                   ▼                   ▼                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    WebSocket Client                       │   │
│  │  • Events subscription    • Commands                      │   │
│  │  • Screenshot streaming   • HITL responses                │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                   │
└──────────────────────────────│───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                       FastAPI Backend                             │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐                  │
│  │  REST API  │  │ WebSocket  │  │  Events    │                  │
│  │  /api/*    │  │  /ws/*     │  │  Kafka     │                  │
│  └────────────┘  └────────────┘  └────────────┘                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## 🎨 Design System | سیستم طراحی

### Color Palette

```css
/* Light Theme */
:root {
  /* Backgrounds */
  --bg-primary: #FAFAFA;
  --bg-secondary: #F5F5F5;
  --bg-card: #FFFFFF;
  --bg-elevated: #FFFFFF;
  
  /* Text */
  --text-primary: #1A1A1A;
  --text-secondary: #6B7280;
  --text-muted: #9CA3AF;
  
  /* Brand */
  --accent-primary: #D97706;      /* Amber 600 */
  --accent-secondary: #0D9488;    /* Teal 600 */
  --accent-tertiary: #7C3AED;     /* Violet 600 */
  
  /* Semantic */
  --success: #059669;
  --warning: #D97706;
  --error: #DC2626;
  --info: #2563EB;
  
  /* Borders */
  --border-light: rgba(0, 0, 0, 0.06);
  --border-medium: rgba(0, 0, 0, 0.12);
}

/* Dark Theme */
[data-theme="dark"] {
  --bg-primary: #0F0F0F;
  --bg-secondary: #1A1A1A;
  --bg-card: #262626;
  --bg-elevated: #2D2D2D;
  
  --text-primary: #FAFAFA;
  --text-secondary: #A1A1AA;
  --text-muted: #71717A;
  
  --border-light: rgba(255, 255, 255, 0.06);
  --border-medium: rgba(255, 255, 255, 0.12);
}
```

### Typography

```css
/* Font Stack */
:root {
  /* Persian */
  --font-fa: "Vazirmatn", "Tahoma", sans-serif;
  
  /* English */
  --font-en: "Space Grotesk", "Inter", system-ui, sans-serif;
  
  /* Monospace */
  --font-mono: "JetBrains Mono", "Fira Code", monospace;
  
  /* Scale */
  --text-xs: 0.75rem;    /* 12px */
  --text-sm: 0.875rem;   /* 14px */
  --text-base: 1rem;     /* 16px */
  --text-lg: 1.125rem;   /* 18px */
  --text-xl: 1.25rem;    /* 20px */
  --text-2xl: 1.5rem;    /* 24px */
  --text-3xl: 1.875rem;  /* 30px */
}

/* RTL Font Application */
[dir="rtl"] {
  font-family: var(--font-fa);
}

[dir="ltr"] {
  font-family: var(--font-en);
}
```

### Spacing & Sizing

```css
:root {
  /* Spacing Scale */
  --space-1: 0.25rem;   /* 4px */
  --space-2: 0.5rem;    /* 8px */
  --space-3: 0.75rem;   /* 12px */
  --space-4: 1rem;      /* 16px */
  --space-5: 1.25rem;   /* 20px */
  --space-6: 1.5rem;    /* 24px */
  --space-8: 2rem;      /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3rem;     /* 48px */
  
  /* Border Radius */
  --radius-sm: 0.375rem;  /* 6px */
  --radius-md: 0.5rem;    /* 8px */
  --radius-lg: 0.75rem;   /* 12px */
  --radius-xl: 1rem;      /* 16px */
  --radius-full: 9999px;
  
  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
  --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
}
```

### Component Patterns

#### Cards
```css
.card {
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.2s ease, transform 0.2s ease;
}

.card:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}
```

#### Buttons
```css
.btn-primary {
  background: linear-gradient(135deg, var(--accent-primary), #F59E0B);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  padding: var(--space-2) var(--space-4);
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.btn-primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(217, 119, 6, 0.3);
}

.btn-primary:active {
  transform: translateY(0);
}
```

---

## 🌐 Internationalization (i18n) | بین‌المللی‌سازی

### Translation System

```python
# src/aria/ui/i18n/translations.py

TRANSLATIONS = {
    "en": {
        # App
        "app.title": "ARIA Control Room",
        "app.subtitle": "Adaptive Reasoning & Intelligent Automation",
        
        # Navigation
        "nav.dashboard": "Dashboard",
        "nav.jobs": "Jobs",
        "nav.analytics": "Analytics",
        "nav.settings": "Settings",
        
        # Status
        "status.idle": "Idle",
        "status.running": "Running",
        "status.paused": "Paused",
        "status.waiting": "Waiting for Human",
        "status.completed": "Completed",
        "status.failed": "Failed",
        
        # HITL
        "hitl.title": "Human Input Required",
        "hitl.captcha": "CAPTCHA detected. Please solve it in the browser.",
        "hitl.login": "Login required. Please sign in.",
        "hitl.confirmation": "This action requires your confirmation.",
        "hitl.approve": "Approve",
        "hitl.reject": "Reject",
        "hitl.completed": "I've Done It",
        "hitl.retry": "Retry",
        
        # Chat
        "chat.title": "Chat",
        "chat.placeholder": "Type a goal or command...",
        "chat.voice": "Voice Input",
        
        # Browser
        "browser.title": "Live Browser View",
        "browser.no_view": "No browser view available",
        "browser.refresh": "Refresh",
        "browser.back": "Back",
        "browser.forward": "Forward",
        
        # Activity Log
        "log.title": "Activity Log",
        "log.filter": "Filter",
        "log.search": "Search...",
        "log.all": "All",
        
        # Controls
        "controls.start": "Start",
        "controls.pause": "Pause",
        "controls.resume": "Resume",
        "controls.stop": "Stop",
        
        # Metrics
        "metrics.tasks_today": "Tasks Today",
        "metrics.success_rate": "Success Rate",
        "metrics.hitl_rate": "HITL Rate",
        "metrics.time_saved": "Time Saved",
        
        # Settings
        "settings.language": "Language",
        "settings.theme": "Theme",
        "settings.theme.light": "Light",
        "settings.theme.dark": "Dark",
        "settings.theme.auto": "Auto",
    },
    
    "fa": {
        # App
        "app.title": "اتاق کنترل ARIA",
        "app.subtitle": "استدلال تطبیقی و اتوماسیون هوشمند",
        
        # Navigation
        "nav.dashboard": "داشبورد",
        "nav.jobs": "شغل‌ها",
        "nav.analytics": "آمار",
        "nav.settings": "تنظیمات",
        
        # Status
        "status.idle": "آماده",
        "status.running": "در حال اجرا",
        "status.paused": "متوقف",
        "status.waiting": "منتظر تأیید",
        "status.completed": "تکمیل شده",
        "status.failed": "ناموفق",
        
        # HITL
        "hitl.title": "نیاز به ورودی انسان",
        "hitl.captcha": "کپچا شناسایی شد. لطفاً آن را در مرورگر حل کنید.",
        "hitl.login": "ورود لازم است. لطفاً وارد شوید.",
        "hitl.confirmation": "این اقدام نیاز به تأیید شما دارد.",
        "hitl.approve": "تأیید",
        "hitl.reject": "رد",
        "hitl.completed": "انجام دادم",
        "hitl.retry": "تلاش مجدد",
        
        # Chat
        "chat.title": "گفتگو",
        "chat.placeholder": "هدف یا دستور خود را بنویسید...",
        "chat.voice": "ورودی صوتی",
        
        # Browser
        "browser.title": "نمای زنده مرورگر",
        "browser.no_view": "نمای مرورگر در دسترس نیست",
        "browser.refresh": "بارگذاری مجدد",
        "browser.back": "عقب",
        "browser.forward": "جلو",
        
        # Activity Log
        "log.title": "گزارش فعالیت",
        "log.filter": "فیلتر",
        "log.search": "جستجو...",
        "log.all": "همه",
        
        # Controls
        "controls.start": "شروع",
        "controls.pause": "توقف",
        "controls.resume": "ادامه",
        "controls.stop": "پایان",
        
        # Metrics
        "metrics.tasks_today": "وظایف امروز",
        "metrics.success_rate": "نرخ موفقیت",
        "metrics.hitl_rate": "نرخ دخالت انسان",
        "metrics.time_saved": "زمان صرفه‌جویی شده",
        
        # Settings
        "settings.language": "زبان",
        "settings.theme": "پوسته",
        "settings.theme.light": "روشن",
        "settings.theme.dark": "تاریک",
        "settings.theme.auto": "خودکار",
    }
}
```

### Language Utilities

```python
# src/aria/ui/i18n/utils.py

from __future__ import annotations
import streamlit as st
from aria.ui.i18n.translations import TRANSLATIONS


def get_language() -> str:
    """Get current language from session state."""
    if "language" not in st.session_state:
        st.session_state.language = "en"
    return st.session_state.language


def set_language(lang: str) -> None:
    """Set current language."""
    if lang in TRANSLATIONS:
        st.session_state.language = lang


def t(key: str, **kwargs) -> str:
    """Translate a key to current language.
    
    Usage:
        t("hitl.title")  # "Human Input Required" or "نیاز به ورودی انسان"
        t("metrics.count", count=5)  # With interpolation
    """
    lang = get_language()
    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    
    text = translations.get(key, key)
    
    if kwargs:
        try:
            text = text.format(**kwargs)
        except KeyError:
            pass
    
    return text


def is_rtl() -> bool:
    """Check if current language is RTL."""
    return get_language() in ("fa", "ar", "he")


def get_direction() -> str:
    """Get text direction for current language."""
    return "rtl" if is_rtl() else "ltr"


def get_font_family() -> str:
    """Get appropriate font family for current language."""
    if is_rtl():
        return "'Vazirmatn', 'Tahoma', sans-serif"
    return "'Space Grotesk', 'Inter', system-ui, sans-serif"
```

---

## 📐 UI Layout | چیدمان رابط کاربری

### Main Layout (Inspired by Magentic-UI)

```
┌─────────────────────────────────────────────────────────────────────────┐
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │  [Logo] ARIA Control Room              [FA/EN] [Theme] [User] [⚙️] ││
│  └─────────────────────────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────────────────────┤
│ ┌──────┐ ┌────────────────────────────────────────────────────────────┐ │
│ │      │ │                                                            │ │
│ │  📊  │ │  ┌─────────────────────────┐ ┌──────────────────────────┐  │ │
│ │      │ │  │                         │ │                          │  │ │
│ │ ──── │ │  │    Live Browser View    │ │     Current Step         │  │ │
│ │      │ │  │    (Screenshot)         │ │     ┌────────────────┐   │  │ │
│ │  💼  │ │  │                         │ │     │ Step 3 of 7    │   │  │ │
│ │      │ │  │    [URL Bar]            │ │     │ Filling form   │   │  │ │
│ │ ──── │ │  │    [🔄] [◀️] [▶️]        │ │     │ ████████░░ 80% │   │  │ │
│ │      │ │  │                         │ │     └────────────────┘   │  │ │
│ │  📈  │ │  └─────────────────────────┘ │                          │  │ │
│ │      │ │                              │  ┌──────────────────────┐ │  │ │
│ │ ──── │ │  ┌─────────────────────────┐ │  │   Activity Log       │ │  │ │
│ │      │ │  │  ⚠️ HITL Panel          │ │  │ ───────────────────  │ │  │ │
│ │  ⚙️  │ │  │  Captcha detected!      │ │  │ 12:30 Brain: Plan   │ │  │ │
│ │      │ │  │  [Approve] [Reject]     │ │  │ 12:31 Hand: Click   │ │  │ │
│ │      │ │  └─────────────────────────┘ │  │ 12:32 Eye: Detect   │ │  │ │
│ └──────┘ │                              │  └──────────────────────┘ │  │ │
│          │  ┌─────────────────────────────────────────────────────┐ │  │ │
│          │  │ 💬 Chat: Type a goal... [🎤]           [▶️ Start]  │ │  │ │
│          │  └─────────────────────────────────────────────────────┘ │  │ │
│          └────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│  Session: a1b2c3d4 │ Domain: job_apply │ Elapsed: 00:05:32 │ ● Running  │
└─────────────────────────────────────────────────────────────────────────┘
```

### RTL Layout (فارسی)

```
┌─────────────────────────────────────────────────────────────────────────┐
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │  [⚙️] [کاربر] [پوسته] [FA/EN]              اتاق کنترل ARIA [لوگو]  ││
│  └─────────────────────────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────────────────────┤
│ ┌────────────────────────────────────────────────────────────┐ ┌──────┐ │
│ │                                                            │ │      │ │
│ │  ┌──────────────────────────┐ ┌─────────────────────────┐  │ │  📊  │ │
│ │  │                          │ │                         │  │ │      │ │
│ │  │     مرحله فعلی           │ │    نمای زنده مرورگر     │  │ │ ──── │ │
│ │  │   ┌────────────────┐     │ │    (اسکرین‌شات)         │  │ │      │ │
│ │  │   │ مرحله ۳ از ۷   │     │ │                         │  │ │  💼  │ │
│ │  │   │ پر کردن فرم    │     │ │    [نوار آدرس]          │  │ │      │ │
│ │  │   │ ████████░░ %۸۰ │     │ │    [▶️] [◀️] [🔄]        │  │ │ ──── │ │
│ │  │   └────────────────┘     │ │                         │  │ │      │ │
│ │  │                          │ └─────────────────────────┘  │ │  📈  │ │
│ │  │ ┌──────────────────────┐ │                              │ │      │ │
│ │  │ │   گزارش فعالیت       │ │  ┌─────────────────────────┐ │ │ ──── │ │
│ │  │ │ ───────────────────  │ │  │  ⚠️ نیاز به ورودی      │ │ │      │ │
│ │  │ │ ۱۲:۳۰ مغز: برنامه   │ │  │  کپچا شناسایی شد!      │ │ │  ⚙️  │ │
│ │  │ │ ۱۲:۳۱ دست: کلیک    │ │  │  [رد] [تأیید]          │ │ │      │ │
│ │  │ │ ۱۲:۳۲ چشم: تشخیص   │ │  └─────────────────────────┘ │ └──────┘ │
│ │  │ └──────────────────────┘ │                              │          │
│ │  │ ┌─────────────────────────────────────────────────────┐ │          │
│ │  │ │ [شروع ▶️]           [🎤] ...هدف خود را بنویسید 💬 │ │          │
│ │  │ └─────────────────────────────────────────────────────┘ │          │
│ │  └────────────────────────────────────────────────────────────┘          │
├─────────────────────────────────────────────────────────────────────────┤
│  در حال اجرا ● │ گذشته: ۰۰:۰۵:۳۲ │ دامنه: job_apply │ نشست: a1b2c3d4  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📋 پیش‌نیازها | Prerequisites

### سرویس‌های Docker

```bash
# شروع سرویس‌ها
docker compose up -d

# بررسی سلامت
docker compose ps

# سرویس‌های مورد نیاز:
# ✅ redpanda (Kafka) - port 9092
# ✅ redis - port 6379
# ✅ qdrant - port 6333
```

### پکیج‌های Python

```bash
# UI Framework
pip install streamlit>=1.30.0

# API & WebSocket
pip install fastapi>=0.110.0
pip install uvicorn>=0.27.0
pip install websockets>=12.0

# Voice/STT (Persian)
pip install transformers>=4.36.0
pip install sounddevice>=0.4.6
pip install librosa>=0.10.0

# Date conversion (Persian calendar)
pip install jdatetime>=4.1.0
pip install persiantools>=3.0.0
```

### Environment Variables

```bash
# .env
# UI
UI_HOST=0.0.0.0
UI_PORT=8501
UI_THEME=light
UI_DEFAULT_LANGUAGE=en

# API
API_HOST=0.0.0.0
API_PORT=8000

# WebSocket
WS_PING_INTERVAL=30
WS_MAX_CONNECTIONS=100
WS_RECONNECT_INTERVAL=3000
WS_MAX_RECONNECT_ATTEMPTS=10
```

---

## 🔧 پیاده‌سازی | Implementation

### گام ۱: i18n System

**فایل:** `src/aria/ui/i18n/__init__.py`

```python
"""Internationalization system for ARIA UI."""

from aria.ui.i18n.translations import TRANSLATIONS
from aria.ui.i18n.utils import (
    get_language,
    set_language,
    t,
    is_rtl,
    get_direction,
    get_font_family,
)

__all__ = [
    "TRANSLATIONS",
    "get_language",
    "set_language",
    "t",
    "is_rtl",
    "get_direction",
    "get_font_family",
]
```

### گام ۲: Main App با Bilingual Support

**فایل:** `src/aria/ui/app.py`

```python
"""
ARIA Control Room - Professional Bilingual UI
============================================

A human-centered, bilingual (Persian/English) dashboard for the ARIA agent.

Features:
- 🌐 Full RTL support for Persian
- 🎨 Modern design system
- 🔄 Real-time updates via WebSocket
- 🤝 Human-in-the-loop controls
- 📊 Live metrics and activity log
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import streamlit as st

from aria.config import get_settings
from aria.ui.i18n import t, is_rtl, get_direction, get_language, set_language
from aria.ui.components import (
    render_header,
    render_sidebar,
    render_browser_view,
    render_browser_controls,
    render_hitl_panel,
    render_step_panel,
    render_activity_log,
    render_chat,
    render_status_bar,
    render_metrics_row,
)


def _load_styles() -> None:
    """Load CSS styles based on current language and theme."""
    styles_dir = Path(__file__).parent / "styles"
    
    # Base theme
    theme_css = (styles_dir / "theme.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{theme_css}</style>", unsafe_allow_html=True)
    
    # Animations
    animations_css = (styles_dir / "animations.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{animations_css}</style>", unsafe_allow_html=True)
    
    # RTL styles for Persian
    if is_rtl():
        rtl_css = (styles_dir / "rtl.css").read_text(encoding="utf-8")
        st.markdown(f"<style>{rtl_css}</style>", unsafe_allow_html=True)
    
    # Dark mode
    theme = st.session_state.get("theme", "light")
    if theme == "dark":
        dark_css = (styles_dir / "dark.css").read_text(encoding="utf-8")
        st.markdown(f"<style>{dark_css}</style>", unsafe_allow_html=True)


def _apply_direction() -> None:
    """Apply text direction to the page."""
    direction = get_direction()
    st.markdown(
        f"""
        <script>
            document.documentElement.setAttribute('dir', '{direction}');
            document.documentElement.setAttribute('lang', '{get_language()}');
        </script>
        """,
        unsafe_allow_html=True,
    )


def _init_state() -> None:
    """Initialize session state with defaults."""
    defaults = {
        "session_id": str(uuid4()),
        "messages": [],
        "events": [],
        "hitl_request": None,
        "screenshot_base64": None,
        "page_info": {},
        "status": "idle",
        "started_at": datetime.now(tz=UTC),
        "current_step": {},
        "plan": None,
        "language": "en",
        "theme": "light",
        "metrics": {
            "tasks_today": 0,
            "success_rate": 0,
            "hitl_rate": 0,
            "time_saved_minutes": 0,
        },
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _add_event(event_type: str, message: str) -> None:
    """Add event to activity log."""
    st.session_state.events.append({
        "time": datetime.now(tz=UTC).strftime("%H:%M:%S"),
        "type": event_type,
        "message": message,
    })


def main() -> None:
    """Main application entry point."""
    # Page config
    st.set_page_config(
        page_title="ARIA Control Room",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    
    # Initialize
    _init_state()
    _load_styles()
    _apply_direction()
    
    settings = get_settings().ui
    
    # Header with language switch
    render_header()
    
    # Metrics row
    render_metrics_row(st.session_state.metrics)
    
    # Main layout
    col_main, col_side = st.columns([2, 1], gap="large")
    
    with col_main:
        # Browser view
        if settings.features.live_browser_view:
            render_browser_view(
                st.session_state.screenshot_base64,
                st.session_state.page_info,
            )
            action = render_browser_controls()
            if action:
                _add_event("hand.browser", f"Browser: {action}")
        
        # HITL Panel (when needed)
        if settings.features.hitl_panel and st.session_state.hitl_request:
            response = render_hitl_panel(st.session_state.hitl_request)
            if response:
                st.session_state.hitl_request = None
                _add_event("human.hitl", f"HITL: {response.get('action')}")
        
        # Chat
        if settings.features.chat_interface:
            render_chat(
                st.session_state.messages,
                on_send=lambda msg: _add_event("human.chat", f"User: {msg}"),
            )
    
    with col_side:
        # Current step
        render_step_panel(st.session_state.current_step, st.session_state.plan)
        
        # Activity log
        if settings.features.activity_log:
            render_activity_log(st.session_state.events)
    
    # Sidebar
    render_sidebar()
    
    # Status bar
    render_status_bar(
        status=st.session_state.status,
        domain="job_apply",
        session_id=st.session_state.session_id,
        started_at=st.session_state.started_at,
    )


if __name__ == "__main__":
    main()
```

### گام ۳: Design System CSS

**فایل:** `src/aria/ui/styles/theme.css`

```css
/* ==========================================================================
   ARIA Design System - theme.css
   Modern, Professional, Bilingual-Ready
   ========================================================================== */

/* --------------------------------------------------------------------------
   1. Font Imports
   -------------------------------------------------------------------------- */
@import url("https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap");
@import url("https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap");
@import url("https://cdn.jsdelivr.net/npm/vazirmatn@33.0.3/Vazirmatn-font-face.css");

/* --------------------------------------------------------------------------
   2. CSS Custom Properties (Design Tokens)
   -------------------------------------------------------------------------- */
:root {
  /* Colors - Light Theme */
  --color-bg-primary: #FAFAFA;
  --color-bg-secondary: #F5F5F5;
  --color-bg-card: #FFFFFF;
  --color-bg-elevated: #FFFFFF;
  --color-bg-hover: rgba(0, 0, 0, 0.04);
  
  --color-text-primary: #1A1A1A;
  --color-text-secondary: #6B7280;
  --color-text-muted: #9CA3AF;
  --color-text-inverse: #FFFFFF;
  
  --color-accent-primary: #D97706;
  --color-accent-secondary: #0D9488;
  --color-accent-tertiary: #7C3AED;
  
  --color-success: #059669;
  --color-warning: #D97706;
  --color-error: #DC2626;
  --color-info: #2563EB;
  
  --color-border-light: rgba(0, 0, 0, 0.06);
  --color-border-medium: rgba(0, 0, 0, 0.12);
  --color-border-heavy: rgba(0, 0, 0, 0.24);
  
  /* Typography */
  --font-family-en: "Space Grotesk", "Inter", system-ui, -apple-system, sans-serif;
  --font-family-fa: "Vazirmatn", "Tahoma", sans-serif;
  --font-family-mono: "JetBrains Mono", "Fira Code", monospace;
  
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
  --font-size-3xl: 1.875rem;
  --font-size-4xl: 2.25rem;
  
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;
  
  --line-height-tight: 1.25;
  --line-height-normal: 1.5;
  --line-height-relaxed: 1.75;
  
  /* Spacing */
  --space-0: 0;
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;
  --space-16: 4rem;
  
  /* Border Radius */
  --radius-none: 0;
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
  --radius-xl: 1rem;
  --radius-2xl: 1.5rem;
  --radius-full: 9999px;
  
  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1);
  --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
  --shadow-glow: 0 0 20px rgba(217, 119, 6, 0.3);
  
  /* Transitions */
  --transition-fast: 150ms ease;
  --transition-normal: 200ms ease;
  --transition-slow: 300ms ease;
  
  /* Z-Index */
  --z-dropdown: 100;
  --z-sticky: 200;
  --z-modal: 300;
  --z-toast: 400;
}

/* --------------------------------------------------------------------------
   3. Base Styles
   -------------------------------------------------------------------------- */
html, body, [data-testid="stAppViewContainer"] {
  background: linear-gradient(135deg, var(--color-bg-primary) 0%, var(--color-bg-secondary) 100%);
  color: var(--color-text-primary);
  font-family: var(--font-family-en);
  font-size: var(--font-size-base);
  line-height: var(--line-height-normal);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

[data-testid="stAppViewContainer"] {
  padding: var(--space-4) var(--space-6) var(--space-8);
}

/* --------------------------------------------------------------------------
   4. Typography
   -------------------------------------------------------------------------- */
h1, h2, h3, h4, h5, h6 {
  font-weight: var(--font-weight-semibold);
  letter-spacing: -0.02em;
  line-height: var(--line-height-tight);
  color: var(--color-text-primary);
}

h1 { font-size: var(--font-size-3xl); }
h2 { font-size: var(--font-size-2xl); }
h3 { font-size: var(--font-size-xl); }
h4 { font-size: var(--font-size-lg); }

p {
  color: var(--color-text-secondary);
  line-height: var(--line-height-relaxed);
}

code, pre, .stCode {
  font-family: var(--font-family-mono);
  font-size: var(--font-size-sm);
}

/* --------------------------------------------------------------------------
   5. Cards & Containers
   -------------------------------------------------------------------------- */
.stMetric,
[data-testid="stMetricValue"] {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
  box-shadow: var(--shadow-sm);
  transition: box-shadow var(--transition-normal), transform var(--transition-normal);
}

.stMetric:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}

/* --------------------------------------------------------------------------
   6. Buttons
   -------------------------------------------------------------------------- */
.stButton > button {
  background: linear-gradient(135deg, var(--color-accent-primary), #F59E0B);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-md);
  padding: var(--space-2) var(--space-5);
  font-weight: var(--font-weight-semibold);
  font-size: var(--font-size-sm);
  cursor: pointer;
  transition: transform var(--transition-fast), box-shadow var(--transition-fast);
  box-shadow: 0 4px 14px rgba(217, 119, 6, 0.25);
}

.stButton > button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(217, 119, 6, 0.35);
}

.stButton > button:active {
  transform: translateY(0);
  box-shadow: 0 2px 8px rgba(217, 119, 6, 0.2);
}

/* Secondary Button */
.stButton > button[kind="secondary"] {
  background: var(--color-bg-card);
  color: var(--color-text-primary);
  border: 1px solid var(--color-border-medium);
  box-shadow: var(--shadow-sm);
}

.stButton > button[kind="secondary"]:hover {
  background: var(--color-bg-hover);
  border-color: var(--color-border-heavy);
}

/* --------------------------------------------------------------------------
   7. Inputs
   -------------------------------------------------------------------------- */
.stTextInput > div > div > input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-medium);
  border-radius: var(--radius-md);
  font-family: inherit;
  font-size: var(--font-size-base);
  padding: var(--space-3) var(--space-4);
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.stTextInput > div > div > input:focus,
.stTextArea textarea:focus {
  border-color: var(--color-accent-primary);
  box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.1);
  outline: none;
}

/* Chat Input */
[data-testid="stChatInput"] {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-medium);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-md);
}

/* --------------------------------------------------------------------------
   8. Status Indicators
   -------------------------------------------------------------------------- */
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-full);
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-medium);
}

.status-badge--idle {
  background: var(--color-bg-secondary);
  color: var(--color-text-secondary);
}

.status-badge--running {
  background: rgba(5, 150, 105, 0.1);
  color: var(--color-success);
}

.status-badge--paused {
  background: rgba(217, 119, 6, 0.1);
  color: var(--color-warning);
}

.status-badge--error {
  background: rgba(220, 38, 38, 0.1);
  color: var(--color-error);
}

/* Pulse animation for running status */
.status-pulse {
  position: relative;
}

.status-pulse::before {
  content: '';
  position: absolute;
  inset-inline-start: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 8px;
  height: 8px;
  background: var(--color-success);
  border-radius: var(--radius-full);
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: translateY(-50%) scale(1); }
  50% { opacity: 0.5; transform: translateY(-50%) scale(1.5); }
}

/* --------------------------------------------------------------------------
   9. Scrollbar
   -------------------------------------------------------------------------- */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: var(--color-bg-secondary);
  border-radius: var(--radius-full);
}

::-webkit-scrollbar-thumb {
  background: var(--color-border-heavy);
  border-radius: var(--radius-full);
}

::-webkit-scrollbar-thumb:hover {
  background: var(--color-text-muted);
}

/* --------------------------------------------------------------------------
   10. Animations
   -------------------------------------------------------------------------- */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(16px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes scaleIn {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}

.animate-fadeIn { animation: fadeIn 0.3s ease-out; }
.animate-slideUp { animation: slideUp 0.4s ease-out; }
.animate-scaleIn { animation: scaleIn 0.2s ease-out; }

/* Apply animations to main content */
section.main > div {
  animation: slideUp 0.4s ease-out;
}

/* --------------------------------------------------------------------------
   11. Utility Classes
   -------------------------------------------------------------------------- */
.text-muted { color: var(--color-text-muted); }
.text-success { color: var(--color-success); }
.text-warning { color: var(--color-warning); }
.text-error { color: var(--color-error); }

.bg-card { background: var(--color-bg-card); }
.bg-elevated { background: var(--color-bg-elevated); }

.rounded-lg { border-radius: var(--radius-lg); }
.rounded-xl { border-radius: var(--radius-xl); }

.shadow-sm { box-shadow: var(--shadow-sm); }
.shadow-md { box-shadow: var(--shadow-md); }
.shadow-lg { box-shadow: var(--shadow-lg); }
```

### گام ۴: RTL CSS کامل

**فایل:** `src/aria/ui/styles/rtl.css`

```css
/* ==========================================================================
   ARIA RTL Styles - rtl.css
   Complete Right-to-Left Support for Persian/Arabic
   ========================================================================== */

/* --------------------------------------------------------------------------
   1. Direction & Font
   -------------------------------------------------------------------------- */
[dir="rtl"],
[dir="rtl"] * {
  direction: rtl;
  text-align: right;
}

[dir="rtl"] {
  font-family: var(--font-family-fa);
}

/* Keep code blocks LTR */
[dir="rtl"] code,
[dir="rtl"] pre,
[dir="rtl"] .stCode,
[dir="rtl"] [data-testid="stCode"] {
  direction: ltr;
  text-align: left;
  font-family: var(--font-family-mono);
}

/* --------------------------------------------------------------------------
   2. Layout Mirroring
   -------------------------------------------------------------------------- */
/* Flexbox */
[dir="rtl"] .stHorizontalBlock,
[dir="rtl"] [data-testid="stHorizontalBlock"] {
  flex-direction: row-reverse;
}

/* Columns */
[dir="rtl"] [data-testid="column"] {
  /* Columns automatically mirror in RTL with flex-direction: row-reverse */
}

/* Sidebar */
[dir="rtl"] [data-testid="stSidebar"] {
  right: 0;
  left: auto;
  border-left: 1px solid var(--color-border-light);
  border-right: none;
}

/* --------------------------------------------------------------------------
   3. Form Elements
   -------------------------------------------------------------------------- */
[dir="rtl"] .stTextInput > div > div > input,
[dir="rtl"] .stTextArea textarea {
  text-align: right;
  padding-right: var(--space-4);
  padding-left: var(--space-4);
}

[dir="rtl"] .stSelectbox div[data-baseweb="select"] > div {
  text-align: right;
}

/* Chat input */
[dir="rtl"] [data-testid="stChatInput"] input {
  text-align: right;
}

/* --------------------------------------------------------------------------
   4. Icons & Directional Elements
   -------------------------------------------------------------------------- */
/* Mirror directional icons */
[dir="rtl"] .icon-arrow-left,
[dir="rtl"] .icon-arrow-right,
[dir="rtl"] .icon-chevron-left,
[dir="rtl"] .icon-chevron-right {
  transform: scaleX(-1);
}

/* Browser navigation buttons */
[dir="rtl"] .browser-nav {
  flex-direction: row-reverse;
}

[dir="rtl"] .browser-nav .btn-back::before {
  content: "→";
}

[dir="rtl"] .browser-nav .btn-forward::before {
  content: "←";
}

/* --------------------------------------------------------------------------
   5. Metrics & Cards
   -------------------------------------------------------------------------- */
[dir="rtl"] .stMetric {
  text-align: right;
}

[dir="rtl"] [data-testid="stMetricLabel"] {
  text-align: right;
}

[dir="rtl"] [data-testid="stMetricValue"] {
  text-align: right;
}

[dir="rtl"] [data-testid="stMetricDelta"] {
  direction: ltr; /* Keep numbers LTR */
  display: inline-flex;
  flex-direction: row-reverse;
}

/* --------------------------------------------------------------------------
   6. Status Bar
   -------------------------------------------------------------------------- */
[dir="rtl"] .status-bar {
  flex-direction: row-reverse;
}

[dir="rtl"] .status-badge {
  flex-direction: row-reverse;
}

[dir="rtl"] .status-pulse::before {
  left: auto;
  right: 0;
}

/* --------------------------------------------------------------------------
   7. Activity Log
   -------------------------------------------------------------------------- */
[dir="rtl"] .activity-log-item {
  flex-direction: row-reverse;
  text-align: right;
}

[dir="rtl"] .activity-log-item .timestamp {
  margin-left: var(--space-2);
  margin-right: 0;
}

[dir="rtl"] .activity-log-item .icon {
  margin-left: var(--space-2);
  margin-right: 0;
}

/* --------------------------------------------------------------------------
   8. Chat Messages
   -------------------------------------------------------------------------- */
[dir="rtl"] [data-testid="stChatMessage"] {
  text-align: right;
}

[dir="rtl"] [data-testid="stChatMessageContent"] {
  text-align: right;
}

/* User messages on left in RTL */
[dir="rtl"] [data-testid="stChatMessage"][data-stale="false"] {
  flex-direction: row-reverse;
}

/* --------------------------------------------------------------------------
   9. Progress & Steps
   -------------------------------------------------------------------------- */
[dir="rtl"] .step-progress {
  flex-direction: row-reverse;
}

[dir="rtl"] .step-indicator {
  flex-direction: row-reverse;
}

[dir="rtl"] .progress-bar {
  direction: rtl;
}

/* --------------------------------------------------------------------------
   10. Scrollbar Position
   -------------------------------------------------------------------------- */
[dir="rtl"] ::-webkit-scrollbar {
  /* Scrollbar on left in RTL */
}

/* --------------------------------------------------------------------------
   11. HITL Panel
   -------------------------------------------------------------------------- */
[dir="rtl"] .hitl-panel {
  text-align: right;
}

[dir="rtl"] .hitl-panel .button-group {
  flex-direction: row-reverse;
}

/* --------------------------------------------------------------------------
   12. Modal & Dialogs
   -------------------------------------------------------------------------- */
[dir="rtl"] .modal-header {
  flex-direction: row-reverse;
}

[dir="rtl"] .modal-footer {
  flex-direction: row-reverse;
}

/* --------------------------------------------------------------------------
   13. Tables
   -------------------------------------------------------------------------- */
[dir="rtl"] table {
  direction: rtl;
}

[dir="rtl"] th,
[dir="rtl"] td {
  text-align: right;
}

/* --------------------------------------------------------------------------
   14. Numbers & Dates
   -------------------------------------------------------------------------- */
/* Keep numbers LTR for readability */
[dir="rtl"] .number,
[dir="rtl"] .date,
[dir="rtl"] .time,
[dir="rtl"] .metric-value {
  direction: ltr;
  display: inline-block;
}

/* Persian numerals option */
[dir="rtl"][data-numerals="persian"] .number {
  font-feature-settings: "frac" 1;
  /* Convert to Persian numerals via CSS or JS */
}

/* --------------------------------------------------------------------------
   15. Tooltips & Popovers
   -------------------------------------------------------------------------- */
[dir="rtl"] .tooltip {
  text-align: right;
}

[dir="rtl"] .tooltip[data-placement="left"] {
  /* Mirror placement */
  transform-origin: right center;
}

[dir="rtl"] .tooltip[data-placement="right"] {
  transform-origin: left center;
}
```

### گام ۵: Dark Theme

**فایل:** `src/aria/ui/styles/dark.css`

```css
/* ==========================================================================
   ARIA Dark Theme - dark.css
   ========================================================================== */

[data-theme="dark"],
[data-theme="dark"] [data-testid="stAppViewContainer"] {
  /* Backgrounds */
  --color-bg-primary: #0A0A0A;
  --color-bg-secondary: #141414;
  --color-bg-card: #1F1F1F;
  --color-bg-elevated: #262626;
  --color-bg-hover: rgba(255, 255, 255, 0.06);
  
  /* Text */
  --color-text-primary: #FAFAFA;
  --color-text-secondary: #A1A1AA;
  --color-text-muted: #71717A;
  --color-text-inverse: #0A0A0A;
  
  /* Borders */
  --color-border-light: rgba(255, 255, 255, 0.06);
  --color-border-medium: rgba(255, 255, 255, 0.12);
  --color-border-heavy: rgba(255, 255, 255, 0.24);
  
  /* Shadows - more subtle in dark mode */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.4);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.5);
  --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.6);
  --shadow-glow: 0 0 20px rgba(217, 119, 6, 0.2);
  
  background: linear-gradient(135deg, var(--color-bg-primary) 0%, var(--color-bg-secondary) 100%);
  color: var(--color-text-primary);
}

/* Adjust accent colors for better contrast in dark mode */
[data-theme="dark"] {
  --color-accent-primary: #F59E0B;
  --color-success: #10B981;
  --color-warning: #FBBF24;
  --color-error: #F87171;
  --color-info: #60A5FA;
}

/* Card backgrounds */
[data-theme="dark"] .stMetric,
[data-theme="dark"] [data-testid="stMetricValue"] {
  background: var(--color-bg-card);
  border-color: var(--color-border-light);
}

/* Input fields */
[data-theme="dark"] .stTextInput > div > div > input,
[data-theme="dark"] .stTextArea textarea,
[data-theme="dark"] .stSelectbox div[data-baseweb="select"] > div {
  background: var(--color-bg-card);
  border-color: var(--color-border-medium);
  color: var(--color-text-primary);
}

/* Buttons */
[data-theme="dark"] .stButton > button {
  box-shadow: 0 4px 14px rgba(245, 158, 11, 0.2);
}

/* Scrollbar */
[data-theme="dark"] ::-webkit-scrollbar-track {
  background: var(--color-bg-secondary);
}

[data-theme="dark"] ::-webkit-scrollbar-thumb {
  background: var(--color-border-heavy);
}
```

---

## ✅ چک‌لیست تکمیل فاز ۸

### Core Features
- [ ] i18n system با translations کامل
- [ ] RTL layout با CSS Logical Properties
- [ ] Dark mode با auto-detect
- [ ] WebSocket با reconnection
- [ ] Live browser view با screenshot streaming
- [ ] HITL panel با approval workflow
- [ ] Chat interface با voice support
- [ ] Activity log با filtering
- [ ] Step panel با progress
- [ ] Metrics row با live data

### Design Quality
- [ ] Design system با CSS variables
- [ ] Font loading (Vazirmatn + Space Grotesk)
- [ ] Animations و micro-interactions
- [ ] Loading states و skeletons
- [ ] Error states و retry
- [ ] Responsive layout

### Testing
- [ ] تست i18n switching
- [ ] تست RTL layout
- [ ] تست dark mode
- [ ] تست WebSocket reconnection
- [ ] تست keyboard shortcuts

---

## 📎 خروجی‌های فاز

```
src/aria/ui/
├── app.py                    # ✅ Bilingual entry point
├── i18n/
│   ├── __init__.py          # ✅ i18n exports
│   ├── translations.py      # ✅ FA/EN translations
│   └── utils.py             # ✅ Language utilities
├── components/
│   ├── __init__.py          # ✅ Component exports
│   ├── layout/
│   │   ├── header.py        # ✅ Header + lang switch
│   │   ├── sidebar.py       # ✅ Navigation
│   │   └── footer.py        # ✅ Status bar
│   ├── browser_view.py      # ✅ Enhanced
│   ├── chat.py              # ✅ Enhanced
│   ├── hitl_panel.py        # ✅ Enhanced
│   ├── activity_log.py      # ✅ Enhanced
│   ├── step_panel.py        # ✅ Enhanced
│   ├── metrics.py           # 🆕 Live metrics
│   └── plan_editor.py       # 🆕 Plan view/edit
├── pages/
│   ├── 1_Dashboard.py       # ✅ Enhanced
│   ├── 2_Jobs.py            # ✅ Enhanced
│   ├── 3_Analytics.py       # ✅ Enhanced
│   └── 4_Settings.py        # ✅ Enhanced
└── styles/
    ├── theme.css            # ✅ Design system
    ├── rtl.css              # ✅ Full RTL support
    ├── dark.css             # 🆕 Dark theme
    └── animations.css       # 🆕 Micro-interactions
```

---

## ➡️ فاز بعدی | Next Phase

[Phase 9: Testing & Integration](phase-09-testing.md)

---

## 📚 References

1. [Magentic-UI](https://github.com/microsoft/magentic-ui) - Microsoft's human-centered web agent
2. [AG-UI Protocol](https://github.com/ag-ui-protocol/ag-ui) - Agent-User interaction protocol
3. [Streamlit Theming](https://docs.streamlit.io/develop/concepts/configuration/theming)
4. [RTL Best Practices](https://uxdesign.cc/designing-a-robust-right-to-left-ui-in-arabic-hebrew-and-farsi-d1e662a09cfa)
5. [Vazirmatn Font](https://github.com/rastikerdar/vazirmatn)
6. [Real-time Dashboard Patterns](https://dev.to/byte-sized-news/real-time-chart-updates-using-websockets-to-build-live-dashboards-3hml)

---

## به‌روزرسانی هم‌راستا با Phase 9 (Golden Path + UX Performance + Permissions)
### Reality Findings
- مسیر Golden Path فاز 9 به‌صورت اجرایی تعریف شد و `journey_id` برای همبستگی deterministic بین UI/API اضافه شد.
- endpoint اشتراک‌گذاری خروجی (`/api/tasks/{task_id}/share`) اضافه شد تا مرحله‌ی «share» در مسیر زیر ۵ دقیقه قابل assert باشد.
- مدل وضعیت integration برای UX مجوزها (`connected/limited/expired/revoked/error`) و CTAهای reconnect/reauth تکمیل شد.
- بودجه‌های performance و snapshot baseline در مسیر `observability/perf/` وارد چرخه‌ی gate شدند.

### What changed in Phase 9
- `Docs/product/golden_path_spec.md`
- `Docs/product/golden_path_acceptance.md`
- `Docs/product/permissions_ux.md`
- `Docs/product/integration_states.md`
- `src/aria/api/routes/tasks.py`
- `src/aria/api/routes/integrations.py`
- `contracts/ui_api/openapi.phase9.yaml`
- `contracts/ui_api/golden_path_consumer_contract.json`

### Risks / Mitigations
- Risk: baseline فعلی performance بیشتر contract-driven است تا RUM/Lighthouse واقعی روی build نهایی.
- Mitigation: اجرای Lighthouse CI واقعی روی bundle production و جایگزینی baseline seeded قبل launch.
- Risk: persistence وضعیت integration فعلاً در مسیر API سبک نگه‌داری می‌شود.
- Mitigation: انتقال state به Redis/state-store در rollout بعدی برای multi-worker durability.

### Recommendations
- برای dashboard، rendering progressive را برای trace panelهای سنگین اجباری کنید (initial shell + deferred details).
- برای UX مجوزها، متن «why this permission» را با scope-map قرارداد (`contracts/ui_api/permissions_scope_map.json`) یک‌منبعی نگه دارید.

### Code/Test References
- `tests/integration/test_phase9_task_journey_and_share.py`
- `tests/integration/test_phase9_permissions_states.py`
- `tests/e2e/phase9/test_phase9_golden_path_success.py`
- `tests/e2e/phase9/test_phase9_partial_grant.py`
- `evidence/phase9/phase9_exec_02.log`
- `evidence/phase9/phase9_exec_03.log`

## به‌روزرسانی هم‌راستا با Phase 10 (Permission Simulator + Perf Lab + Health Badge)
### Reality Findings
- endpoint شبیه‌ساز مجوز برای dev/staging اضافه شد: `POST /api/integrations/{integration_id}/simulate-state`.
- endpoint Perf Lab برای payload سنگین run detail اضافه شد: `GET /api/dev/perf-lab/run-detail`.
- endpoint Health Badge برای وضعیت Golden Path اضافه شد: `GET /api/dev/golden-path-health`.

### What changed in Phase 10
- `src/aria/api/routes/integrations.py`
- `src/aria/api/routes/dev_tools.py`
- `src/aria/api/main.py`
- `Docs/product/phase10_permission_simulator.md`
- `Docs/product/phase10_perf_lab_and_health_badge.md`

### Risks / Mitigations
- Risk: استفاده اشتباه این endpointها در production.
- Mitigation: gate محیط production + feature flag (`PHASE10_*`) و رد صریح در prod.

### Recommendations
- در UI admin/dev یک پنل ساده برای این سه endpoint اضافه شود تا QA بدون curl هم سناریوها را تست کند.

### Code/Test References
- `tests/integration/test_phase10_dev_tools.py`
- `evidence/phase10/D9_internal_tools_validation.json`
