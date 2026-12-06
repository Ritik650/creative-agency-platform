# Creative Marketing Agency Platform

A full-stack project management platform for creative marketing agencies. Manage projects, milestones, tasks, budgets, timesheets, briefs, deliverables, and client communications — all in one place.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Browser (Client)                       │
│                    http://localhost:3000                     │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP / Cookie Auth
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 Frontend — Next.js 16                        │
│   React 19 · TypeScript · Tailwind CSS 4 · shadcn/ui        │
│   App Router · Server Actions · Route Protection Middleware  │
└──────────────────────────┬──────────────────────────────────┘
                           │ API Calls (REST)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 Backend — FastAPI                             │
│           Python 3.12 · SQLAlchemy · Pydantic                │
│             http://localhost:8000 · /docs                     │
└──────────────────────────┬──────────────────────────────────┘
                           │ psycopg2
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              PostgreSQL 17 (Docker)                           │
│           localhost:5433 · app_db                             │
└─────────────────────────────────────────────────────────────┘
```

| Layer | Tech | Port |
|-------|------|------|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4 | 3000 |
| Backend | FastAPI, Python 3.12, SQLAlchemy, Pydantic | 8000 |
| Database | PostgreSQL 17 (Docker) | 5433 |

---

## Quick Start

Run each command one at a time, waiting for it to complete before running the next. This avoids shell chaining issues (`&&`, `;`) that behave differently across Windows PowerShell, bash, and zsh.

### Backend

**Linux / macOS**
```bash
cd backend
```
```bash
cp .env.example .env
```
```bash
docker compose up -d
```
```bash
uv venv
```
```bash
source .venv/bin/activate
```
```bash
uv sync
```
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Windows (PowerShell)**
```powershell
cd backend
```
```powershell
copy .env.example .env
```
```powershell
docker compose up -d
```
```powershell
uv venv
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
uv sync
```
```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> Wait 5–10 seconds after `docker compose up -d` for PostgreSQL to initialize before starting the API server.

### Frontend

**Linux / macOS**
```bash
cd frontend
```
```bash
npm install
```
```bash
npm run dev
```

**Windows (PowerShell)**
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

## Detailed Setup Guides

For prerequisites, environment variables, testing, troubleshooting, and more, see the dedicated READMEs:

- **[backend/README.md](backend/README.md)** — Docker setup, Python/uv workflow, running the API, testing with pytest, API organization conventions.
- **[frontend/README.md](frontend/README.md)** — Node.js setup, development server, production build, environment variables, API proxy configuration, authentication.

---

## Key Features

- **Project Management** — Create and manage projects with milestones, tasks, and team assignments.
- **Budget & Expense Tracking** — Dual-approval budget workflows (agency + client) with line-item breakdowns.
- **Timesheets** — Log hours against tasks with draft/submitted/approved/rejected status.
- **Briefs & Deliverables** — Versioned brief documents and creative deliverables with client approval flows.
- **Notifications** — In-app alerts for deadlines, approvals, assignments, and overload warnings.
- **Role-Based Access** — Five roles: `agency_owner`, `ops_admin`, `project_manager`, `team_member`, `client`.
- **Activity Logging** — Full audit trail of project actions.

---

## Repository Structure

```
soft-engg-project-jan-2026/
├── backend/               # FastAPI application
│   ├── app/               # Application source code
│   │   ├── api/           # API route handlers
│   │   ├── auth/          # Authentication logic
│   │   ├── db/            # Database config, models, seed
│   │   └── main.py        # FastAPI app factory
│   ├── tests/             # Pytest test suites
│   ├── docker-compose.yml # PostgreSQL service definition
│   ├── init.sql           # Database schema & seed
│   ├── pyproject.toml     # Python dependencies
│   └── uv.lock            # Locked dependency versions
├── frontend/              # Next.js application
│   ├── app/               # App Router pages
│   ├── components/        # React components
│   ├── actions/           # Server actions
│   ├── hooks/             # Custom hooks
│   ├── lib/               # Utilities & API wrapper
│   ├── middleware.ts      # Route protection
│   └── package.json       # Node.js dependencies
├── LICENSE                # MIT License
└── README.md              # This file
```

---

## License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.
