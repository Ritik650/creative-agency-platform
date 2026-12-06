# Backend — Creative Marketing Agency Platform

FastAPI backend with a PostgreSQL database for the Creative Marketing Agency Platform.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Environment Variables](#environment-variables)
- [Docker Setup (PostgreSQL)](#docker-setup-postgresql)
- [Python Environment & Dependencies](#python-environment--dependencies)
- [Running the API Server](#running-the-api-server)
- [API Documentation](#api-documentation)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [API Organization Conventions](#api-organization-conventions)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| **Docker** | 20+ | Runs PostgreSQL in a container |
| **Docker Compose** | v2+ | Orchestrates the database service |
| **Python** | 3.12+ | Runtime for the FastAPI application |
| **uv** | latest | Fast Python package manager (replaces pip/poetry) |

---

## Environment Variables

Copy the example env file and adjust values as needed:

**Linux / macOS**
```bash
cp .env.example .env
```

**Windows (PowerShell)**
```powershell
copy .env.example .env
```

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_HOST` | `localhost` | PostgreSQL host |
| `DATABASE_PORT` | `5433` | Mapped port on the host (container uses 5432 internally) |
| `DATABASE_NAME` | `app_db` | Database name |
| `DATABASE_USER` | `app_admin` | Database user |
| `DATABASE_PASSWORD` | `S3cur3P!ssw0rd!2024` | Database password |
| `DATABASE_POOL_SIZE` | `5` | Connection pool size |
| `DATABASE_MAX_OVERFLOW` | `10` | Max overflow connections beyond pool size |
| `DATABASE_POOL_TIMEOUT` | `30` | Seconds to wait for a connection from the pool |
| `DATABASE_POOL_RECYCLE` | `3600` | Seconds before a connection is recycled |

Settings are loaded via `pydantic-settings` — see [`app/db/config.py`](app/db/config.py).

---

## Docker Setup (PostgreSQL)

### Start the Database

```bash
docker compose up -d
```

This pulls the `postgres:17` image, creates a named volume for data persistence, runs [`init.sql`](init.sql) on first start, and exposes PostgreSQL on **host port 5433**.

> Wait a few seconds after starting for PostgreSQL to be ready before running the API server.

### Verify the Container is Running

```bash
docker ps
```

You should see a container named `postgres17` with status `Up`.

### Stop the Database

```bash
docker compose down
```

### Reset the Database (Deletes All Data)

**Linux / macOS**
```bash
docker compose down -v
docker compose up -d
```

**Windows (PowerShell)**
```powershell
docker compose down -v
docker compose up -d
```

The `-v` flag removes the named volume, so `init.sql` runs again on the next `up`. Run these as separate commands — wait for `down` to finish before running `up`.

### Connect via psql

```bash
docker exec -it postgres17 psql -U app_admin -d app_db
```

### Connection Details for External Tools

| Setting | Value |
|---------|-------|
| Host | `localhost` |
| Port | `5433` |
| Database | `app_db` |
| User | `app_admin` |
| Password | `S3cur3P!ssw0rd!2024` |

Use these credentials with DBeaver, pgAdmin, or VS Code extensions.

### View Logs

```bash
docker logs postgres17
```

Follow logs in real-time:

```bash
docker logs -f postgres17
```

### Backup & Restore

**Linux / macOS**
```bash
docker exec postgres17 pg_dump -U app_admin app_db > backup.sql
```
```bash
cat backup.sql | docker exec -i postgres17 psql -U app_admin app_db
```

**Windows (PowerShell)**
```powershell
docker exec postgres17 pg_dump -U app_admin app_db > backup.sql
```
```powershell
Get-Content backup.sql | docker exec -i postgres17 psql -U app_admin app_db
```

---

## Python Environment & Dependencies

### 1. Create a Virtual Environment

```bash
uv venv
```

This creates a `.venv/` directory using the Python version specified in `.python-version` (3.12).

### 2. Activate the Virtual Environment

**Linux / macOS**
```bash
source .venv/bin/activate
```

**Windows (PowerShell)**
```powershell
.venv\Scripts\Activate.ps1
```

> If PowerShell blocks script execution, run: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 3. Install Dependencies & Sync the Lock File

```bash
uv sync
```

This reads `pyproject.toml` and `uv.lock`, installs all production dependencies, and ensures the lock file is consistent.

To add a new dependency:

```bash
uv add <package-name>
```

To add a development-only dependency:

```bash
uv add --dev <package-name>
```

---

## Running the API Server

### With uvicorn directly

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

| Flag | Purpose |
|------|---------|
| `--host 0.0.0.0` | Bind to all network interfaces |
| `--port 8000` | Serve on port 8000 |
| `--reload` | Auto-reload on code changes (development only) |

### With the entry-point script

```bash
uv run main.py
```

This runs `uvicorn` with the defaults defined in [`main.py`](main.py) (`0.0.0.0:8000`, reload enabled).

The server starts at **http://localhost:8000**.

---

## Full Setup — Step by Step

Run these commands one at a time, waiting for each to complete before running the next.

### Linux / macOS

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

### Windows (PowerShell)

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

---

## API Documentation

Once the server is running, interactive docs are available at:

| URL | Description |
|-----|-------------|
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/openapi.json | Raw OpenAPI schema |
| http://localhost:8000/health | Health check endpoint |

---

## Database Schema

The application uses the following tables (see [`init.sql`](init.sql) for full DDL):

| Table | Description |
|-------|-------------|
| `users` | System users with roles: `agency_owner`, `ops_admin`, `project_manager`, `team_member`, `client` |
| `clients` | Client companies linked to users |
| `projects` | Client projects with team assignments |
| `project_team_members` | Junction table for project ↔ team member |
| `milestones` | Project phases/checkpoints |
| `tasks` | Work items assigned to team members |
| `timesheet_entries` | Time tracking logs against tasks |
| `budget_requests` | Budget approval workflows (dual approval: agency + client) |
| `budget_line_items` | Itemized budget breakdown |
| `expenses` | Project expense records |
| `briefs` | Structured project scope documents |
| `brief_versions` | Versioned snapshots of brief content |
| `brief_attachments` | Files attached to a brief version |
| `deliverables` | Creative outputs with version tracking |
| `deliverable_versions` | Uploaded versions with dual-approval status |
| `comments` | Threaded comments on tasks, projects, and deliverables |
| `notifications` | User notifications for deadlines, approvals, and alerts |
| `activity_log` | Audit trail of significant project activities |
| `schema_version` | Schema migration tracking |

---

## Testing

### Install Test Dependencies

Test dependencies (`httpx`, `pytest`) are defined in the `[dependency-groups] dev` section of `pyproject.toml` and are installed automatically by `uv sync`.

### Run All Tests

```bash
uv run pytest
```

### Run with Verbose Output

```bash
uv run pytest -v
```

### Run a Specific Test File or Directory

```bash
uv run pytest tests/auth/
```
```bash
uv run pytest tests/budgets/test_budget_routes.py
```

### Run with Coverage

```bash
uv run pytest --cov=app
```

### Test Architecture

Tests use FastAPI's `TestClient` with database transaction rollback after each test to prevent pollution. See [`tests/conftest.py`](tests/conftest.py) for fixture definitions.

---

## API Organization Conventions

1. **One endpoint per file** — Each file handles a single operation.
2. **Folder-based routing** — Folders represent URL segments.
3. **Dynamic segments use `[id]` folders** — For path parameters like `{id}`.
4. **Nested resources in subfolders** — e.g., `projects/[id]/tasks/`.
5. **`__init__.py` aggregates routers** — Each folder has an init that includes child routers.

### Example

```python
# app/api/projects/[id]/get.py
from fastapi import APIRouter
from app.db.dependencies import get_db

router = APIRouter()

@router.get("/")
async def get_project(project_id: str, db=Depends(get_db)):
    ...
```

```python
# app/api/projects/[id]/__init__.py
from fastapi import APIRouter
from .get import router as get_router
from .update import router as update_router
from .delete import router as delete_router

router = APIRouter()
router.include_router(get_router)
router.include_router(update_router)
router.include_router(delete_router)
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `Connection refused` on port 5433 | Ensure Docker container is running: `docker compose up -d`. Wait a few seconds for PostgreSQL to initialize. |
| `password authentication failed` | Verify `.env` matches the credentials in `docker-compose.yml` |
| `relation "users" does not exist` | `init.sql` may not have run. Reset the database: `docker compose down -v` then `docker compose up -d` |
| `ModuleNotFoundError` | Ensure the virtual environment is activated and dependencies are installed: `uv sync` |
| Port 8000 already in use | Kill the existing process or use a different port: `uvicorn app.main:app --port 8001` |
| Database migration issues | Drop and recreate the database: `docker compose down -v` then `docker compose up -d` |
| `uv` command not found | Install uv: `pip install uv` or see [uv docs](https://docs.astral.sh/uv/) |
| Slow test execution | Ensure tests connect to the local Docker database, not a remote one |
| PowerShell script execution error | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` then retry activation |
| `source` not recognized (Windows) | Use `.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate` |
