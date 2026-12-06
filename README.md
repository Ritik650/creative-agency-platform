# Creative Marketing Agency Platform

[![CI](https://github.com/Ritik650/creative-agency-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Ritik650/creative-agency-platform/actions/workflows/ci.yml)

![Demo: quick login, the AI brief assistant drafting a brief from a client email, background-job alerts, budget approvals and the API docs](docs/demo.gif)

<sub>45-second walkthrough recorded on the live deployment. [MP4 version](docs/demo.mp4).</sub>

A full-stack project management platform for creative marketing agencies: projects, milestones, tasks, budgets with dual approval, timesheets, versioned briefs and deliverables, notifications, and role-based access for five roles.

It started as a team project in the IIT Madras BS Software Engineering course (Jan 2026 term). After the course I added database migrations, password hashing and other security fixes, an AI brief assistant, background jobs, Docker, more tests, CI/CD and a live deployment.

**Live demo:** [creative-agency-platform-ebon.vercel.app](https://creative-agency-platform-ebon.vercel.app) · **API docs:** [agency-platform-api-xed1.onrender.com/docs](https://agency-platform-api-xed1.onrender.com/docs)

To try the AI brief assistant, sign in as a project manager (Quick Login → Priya Nair), open the FitPulse App Launch project and create its brief.

Demo accounts (all use password `123456`; the demo data is shared and may be reset):

| Role | Email |
|---|---|
| Agency owner | owner@agency.com |
| Ops admin | ops@agency.com |
| Project manager | pm@agency.com, pm2@agency.com |
| Team member | team@agency.com |
| Client | client@agency.com |

The free API instance sleeps when idle, so the first request after a while can take about a minute.

## Credits

Course team **Isometric**:

| Member | Course role |
|---|---|
| Vansh Bordia | Scrum master, product manager |
| Ritik Yadav | Frontend developer, code reviewer |
| Manish Jat | Tester, backend developer |
| Anmol Kansal | Backend developer, tester |

The first commit in this repository is the team's final course code, imported as-is. Every later commit is post-course work by Ritik Yadav.

## What was added after the course

| Gap in the course version | Added |
|---|---|
| Passwords stored and compared in plain text | bcrypt hashing; migration `0002` converts existing rows |
| Schema in a single `init.sql`, no migrations | Alembic: baseline + 2 revisions, checked up/down/up in CI |
| JWT secret fell back to a hard-coded value; insecure cookies; CORS hard-coded | Production refuses to start without a 32+ char secret; secure cookies, HSTS and security headers in production; CORS from env |
| No login protection | Per IP + email rate limiting |
| No AI features | AI brief assistant: client email → structured brief draft (details below) |
| No background jobs | Postgres-backed job queue, worker, daily deadline / timesheet / overload scans |
| Database-only Docker setup | Dockerfiles for API and frontend, full `docker-compose.yml` (db, api, worker, web) |
| No frontend tests, no E2E tests | Vitest unit tests, Playwright E2E (sign-in, protected routes, settings, AI brief flow, role gating) |
| Tests passed only on a pre-seeded database | Suite seeds once per run; passes on a fresh database |
| No CI/CD, no deployment | GitHub Actions (lint, migrations, tests, E2E, Docker builds); Render + Vercel + Neon deploy |
| Settings page fetched the API from the browser (breaks across domains) | All API calls go through server actions that forward the httpOnly cookie |
| Build fetched Google Fonts | Self-hosted Geist fonts |

Tests now: **1,424 backend tests** (1,378 from the course + 46 new for security, AI and jobs), **8 frontend unit tests**, **6 Playwright E2E tests**.

## Architecture

```mermaid
flowchart LR
    B[Browser] -->|httpOnly cookie| F["Next.js 16 frontend<br/>server actions<br/>(Vercel)"]
    F -->|REST + forwarded cookie| A["FastAPI API<br/>(Render, Docker)"]
    A --> P[("PostgreSQL<br/>(Neon)")]
    A -->|structured output| L["LLM provider<br/>(Gemini)"]
    W["Job worker<br/>(thread in API, or own process)"] --> P
    C["GitHub Actions cron<br/>hourly"] -->|POST /api/jobs/run| A
```

| Layer | Tech |
|---|---|
| Frontend | Next.js 16 (App Router, server actions), React 19, TypeScript, Tailwind CSS 4, shadcn/ui |
| Backend | FastAPI, SQLAlchemy (raw SQL), Pydantic, Alembic, bcrypt, python-jose |
| Database | PostgreSQL 17 |
| AI | Gemini by default; OpenAI, Groq or Anthropic by setting `LLM_PROVIDER` |
| Testing | pytest, Vitest, Playwright |
| Delivery | Docker, GitHub Actions, Render, Vercel, Neon |

## AI brief assistant

On a project's **New Brief** page, a project manager pastes the client's email and gets a draft of every brief field (objectives, audience, deliverables, channels, timeline, budget and so on), plus questions to ask the client about what is missing.

- **Structured output:** the model must return JSON matching a Pydantic schema; the reply is validated and gets one corrective retry if it does not match.
- **Grounding check:** each filled field needs a supporting quote that really appears in the email. Fields without one are flagged "check these" in the UI instead of being trusted.
- **Human in the loop:** the draft only fills the form. Nothing is saved until the user reviews and submits it.
- **Guardrails:** internal roles only, a per-user daily limit, input length limits, and a prompt that treats the email as data.
- **Observability:** every call is logged to `llm_calls` (provider, model, prompt version, latency, tokens, success). The email text is not stored.
- **Testable offline:** a deterministic `fake` provider runs in unit tests, CI and E2E, so no test calls a real model.

Code: [`backend/app/ai/`](backend/app/ai/), [`frontend/components/ai/`](frontend/components/ai/).

## Background jobs

A Postgres-backed queue ([`backend/app/jobs/`](backend/app/jobs/)) with `FOR UPDATE SKIP LOCKED` claiming, retries with exponential backoff, stale-job recovery and per-day dedupe keys. Daily scans notify project managers about milestones due within 3 days, timesheets waiting more than 2 days for approval, and team members whose open work due this week exceeds their weekly capacity.

It runs as a separate worker process (`docker compose` service `worker`), as a thread inside the API on hosts without workers, or via `POST /api/jobs/run` from the hourly GitHub Actions cron.

## Run locally

With Docker:

```bash
docker compose up --build
```

Frontend at http://localhost:3000, API docs at http://localhost:8000/docs. The AI assistant uses the offline `fake` provider unless you set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in your shell.

Without Docker, see [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md).

## Tests

```bash
cd backend && uv run alembic upgrade head && uv run pytest     # needs Postgres (backend/docker-compose.yml)
cd frontend && npm test                                         # unit tests
cd frontend && npm run test:e2e                                 # needs API (LLM_PROVIDER=fake) and frontend running
```

CI runs all of these on every push, plus lint, type-checks, a migration up/down/up check and Docker image builds ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

## Deployment

| Part | Where | How |
|---|---|---|
| API | Render (free web service, Docker) | [`render.yaml`](render.yaml); deploys after CI checks pass; runs migrations on start |
| Frontend | Vercel | Git integration, root directory `frontend`, `API_URL` set to the API |
| Database | Neon (free Postgres) | `DATABASE_URL` on Render |
| Scheduled jobs | GitHub Actions | [`.github/workflows/jobs-cron.yml`](.github/workflows/jobs-cron.yml), secrets `API_URL` and `CRON_SECRET` |

Step-by-step: [docs/DEPLOY.md](docs/DEPLOY.md).

## Known limitations

- The login rate limiter is in memory, which is right for the single free API instance but would need Redis or the database with several instances.
- Free hosting sleeps when idle: the first request can take about a minute, and scheduled jobs run when the hourly cron wakes the API.
- Some course-era tests write without rolling back, so the backend suite expects a freshly migrated database (as in CI).
- About 25 course pages load data with `setState` inside `useEffect`; ESLint reports them as warnings rather than errors.

## Repository structure

```
├── backend/
│   ├── app/
│   │   ├── ai/            # LLM providers, brief assistant, prompt
│   │   ├── api/           # Route handlers (one endpoint per file)
│   │   ├── auth/          # JWT, password hashing, rate limiter
│   │   ├── db/            # Settings, engine, seed data
│   │   ├── jobs/          # Job queue, handlers, worker
│   │   └── main.py
│   ├── migrations/        # Alembic revisions (+ baseline SQL)
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── app/               # App Router pages
│   ├── actions/           # Server actions (all API calls)
│   ├── components/        # UI, including components/ai
│   ├── e2e/               # Playwright tests
│   ├── tests/unit/        # Vitest tests
│   └── Dockerfile
├── miletones-guidelines/  # Course milestone 1 (users, research, user stories)
├── docker-compose.yml
├── render.yaml
└── .github/workflows/     # CI and scheduled jobs
```

## License

MIT. See [LICENSE](LICENSE).
