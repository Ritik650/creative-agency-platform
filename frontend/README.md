# Frontend — Creative Marketing Agency Platform

A web application built with **Next.js 16**, **React 19**, **TypeScript**, and **Tailwind CSS 4** for the Creative Marketing Agency Platform.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Development Server](#development-server)
- [Production Build](#production-build)
- [Environment Variables](#environment-variables)
- [API Proxy Configuration](#api-proxy-configuration)
- [Testing & Linting](#testing--linting)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Authentication](#authentication)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| **Node.js** | 22.x+ | JavaScript runtime |
| **npm** | 10.x+ | Package manager (ships with Node.js) |
| **yarn** (optional) | 1.22+ | Alternative package manager |

---

## Installation

Install dependencies with your preferred package manager:

```bash
npm install
```

Or with yarn:

```bash
yarn install
```

---

## Development Server

Start the development server with hot-reloading:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser. The page auto-reloads when you save changes to source files.

---

## Full Setup — Step by Step

Run these commands one at a time, waiting for each to complete before running the next.

### Linux / macOS

```bash
cd frontend
```
```bash
npm install
```
```bash
npm run dev
```

### Windows (PowerShell)

```powershell
cd frontend
```
```powershell
npm install
```
```powershell
npm run dev
```

> `npm install` may take a minute on first run. Wait for it to finish before starting the dev server.

---

## Production Build

### Build the Application

```bash
npm run build
```

This compiles TypeScript, optimizes bundles, and outputs static assets to the `.next/` directory.

### Serve the Production Build

```bash
npm run start
```

Starts a Node.js server serving the optimized production build at **http://localhost:3000**.

### Build & Serve — Step by Step

**Linux / macOS**
```bash
npm run build
```
```bash
npm run start
```

**Windows (PowerShell)**
```powershell
npm run build
```
```powershell
npm run start
```

> Wait for the build to complete (no errors) before running `npm run start`.

### Available Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start development server with hot-reloading |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `API_URL` | `http://localhost:8000` | Backend URL, read on the server at runtime (server actions). |
| `NEXT_PUBLIC_API_URL` | unset | Older name, still honoured if `API_URL` is not set. |

Create `.env.local` for local overrides. All API calls run in server actions, which forward the httpOnly `access_token` cookie, so the browser never talks to the API domain directly. That is what lets the frontend (Vercel) and API (Render) live on different domains.

## API Proxy Configuration

All API requests from the frontend are routed through the [`apiFetch`](lib/api.ts) utility defined in `lib/api.ts`. This wrapper:

- Constructs the full URL using `NEXT_PUBLIC_API_URL` + the endpoint path.
- Automatically attaches the authentication token from cookies (`access_token`).
- Includes credentials (`cookies`) in every request.
- Provides convenience methods: `apiGet`, `apiPost`, `apiPut`, `apiDelete`.

### Changing the Backend URL

1. Set `API_URL` in `.env.local`.
2. Restart the development server for the change to take effect.

### CORS

The backend is configured to accept requests from `http://localhost:3000` with credentials. If you change the frontend port or host, update the `allow_origins` list in [`backend/app/main.py`](../backend/app/main.py).

---

## Testing & Linting

### Unit tests (Vitest)

```bash
npm test
```

### End-to-end tests (Playwright)

Needs the API on :8000 (with `LLM_PROVIDER=fake` and a freshly migrated database) and the built frontend on :3000:

```bash
npm run build && npm run start   # in one terminal
npx playwright install chromium  # once
npm run test:e2e
```


### Lint

```bash
npm run lint
```

Runs ESLint with the Next.js config (`eslint-config-next`) on the entire project.

### TypeScript Type-Checking

```bash
npx tsc --noEmit
```

Validates TypeScript types without emitting files.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Framework | Next.js 16 (App Router) |
| Language | TypeScript |
| UI Library | React 19 |
| Styling | Tailwind CSS 4 |
| Components | shadcn/ui, Radix UI, Base UI |
| Icons | Lucide React |
| Notifications | Sonner |
| Drag & Drop | dnd-kit |
| Date Utilities | date-fns, react-day-picker |
| Theming | next-themes (dark mode support) |

---

## Project Structure

```
frontend/
├── actions/          # Server actions (API calls)
│   ├── auth.ts
│   ├── projects.ts
│   ├── tasks.ts
│   └── ...
├── app/              # Next.js App Router
│   ├── (app)/        # Protected route group
│   │   ├── projects/
│   │   ├── tasks/
│   │   ├── milestones/
│   │   ├── budgets/
│   │   ├── clients/
│   │   ├── team/
│   │   ├── timesheets/
│   │   ├── notifications/
│   │   └── settings/
│   ├── auth/          # Public auth pages (sign in)
│   ├── layout.tsx     # Root layout with AuthProvider
│   └── globals.css
├── components/        # Reusable React components
│   ├── ui/           # shadcn/ui primitives
│   └── projects/     # Domain-specific components
├── hooks/             # Custom React hooks
├── lib/               # Utility functions
│   ├── api.ts         # API fetch wrapper
│   ├── auth.tsx       # Auth context provider
│   ├── auth-cookies.ts
│   ├── permissions.ts
│   └── utils.ts
├── middleware.ts      # Route protection middleware
└── public/            # Static assets
```

---

## Authentication

- **Client-side**: The `AuthProvider` in [`lib/auth.tsx`](lib/auth.tsx) wraps the entire app and provides the `useAuth()` hook.
- **Server-side**: Server actions in [`actions/auth.ts`](actions/auth.ts) handle login, logout, and session validation.
- **Route protection**: [`middleware.ts`](middleware.ts) checks for an `access_token` cookie on protected routes (`/projects`, `/tasks`, etc.) and redirects unauthenticated users to `/auth/signin`.
- **API auth**: The [`apiFetch`](lib/api.ts) utility passes the token as a cookie header on every request to the backend.

### User Roles

| Role | Access |
|------|--------|
| `agency_owner` | Full platform access |
| `ops_admin` | Operations management |
| `project_manager` | Project and team management |
| `team_member` | Task execution and timesheets |
| `client` | Client portal — briefs, deliverables, budgets |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `npm install` fails | Delete `node_modules/` and `package-lock.json`, then re-run `npm install` |
| API calls return CORS errors | Ensure the backend is running on port 8000 and `allow_origins` includes `http://localhost:3000` |
| Blank page after route change | Clear `.next/` cache and restart. **Linux/macOS**: `rm -rf .next`. **Windows**: `Remove-Item -Recurse -Force .next` |
| `NEXT_PUBLIC_API_URL` not taking effect | Restart the dev server after changing `.env.local` |
| TypeScript errors in IDE | Run `npx tsc --noEmit` to see all type errors |
| Authentication redirect loop | Clear browser cookies for `localhost:3000`, then sign in again |
| Port 3000 already in use | Next.js will auto-increment to 3001, or run `PORT=4000 npm run dev` (Linux/macOS) / `$env:PORT=4000; npm run dev` (Windows) |
