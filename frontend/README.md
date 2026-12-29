# ARIA Frontend

Modern React/Next.js control panel for the ARIA AI Agent system.

## Tech Stack

- **Next.js 15** (App Router)
- **TypeScript** (strict mode)
- **Tailwind CSS v4** (utility-first)
- **shadcn/ui + Radix UI** (accessible components)
- **Zustand** (state management)
- **TanStack Query** (server state)
- **Lucide React** (icons)

## Getting Started

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

**Prerequisite:** Backend must be running on port 8000:

```bash
cd ..
.venv\Scripts\Activate.ps1
uvicorn aria.api.main:app --port 8000
```

## Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/` | System overview, metrics, task status |
| Task View | `/tasks` | Plan steps, vision panel, activity log |
| HITL Center | `/hitl` | Human-in-the-loop decisions |
| Jobs | `/jobs` | Job management and tracking |
| Analytics | `/analytics` | Charts and learning progress |
| Artifacts | `/artifacts` | Skills, policies, confidence |
| Inspector | `/inspector` | Why NOT? explanations |
| Settings | `/settings` | Preferences and configuration |

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+K` | Command Palette |
| `1-8` | Navigate to page |
| `Escape` | Close modal |

## Project Structure

```
src/
  app/          - Pages (Next.js App Router)
  components/   - React components (atoms/molecules/organisms)
  hooks/        - TanStack Query hooks
  lib/          - Utilities (API client, WebSocket, i18n)
  stores/       - Zustand state stores
  types/        - TypeScript type definitions
  messages/     - i18n translations (EN/FA)
```
