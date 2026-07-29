# AGENTS.md — Kazana Project Instructions

## Build & Run Commands

```bash
# Install dependencies
cd backend && poetry install
cd frontend && npm install

# Start infrastructure (PostgreSQL + Redis)
docker compose up -d postgres redis

# Backend services (run each in a separate terminal)
# NOTE: Gateway proxies to auth-service:8001 by default (Docker hostname).
#       When running outside Docker, set AUTH_SERVICE_URL=http://localhost:8001
cd backend/services/auth_service && uvicorn app.main:app --reload --port 8001
cd backend/services/gateway && $env:AUTH_SERVICE_URL="http://localhost:8001"; uvicorn app.main:app --reload --port 8000
cd backend/services/ai_service && uvicorn app.main:app --reload --port 8005

# Frontend (dev mode) — opens on http://localhost:3000
cd frontend && npm run dev
```

## Test Commands

```bash
# Run all backend tests
cd backend && poetry run pytest -v

# Run specific test file
cd backend && poetry run pytest tests/test_shared_kernel.py -v

# Run auth service tests
cd backend/services/auth_service && poetry run pytest tests/ -v

# Run AI service tests
cd backend/services/ai_service && poetry run pytest tests/ -v

# Frontend tests
cd frontend && npm run test:run

# Linting
cd backend && poetry run ruff check .
cd backend && poetry run mypy .
cd frontend && npm run lint
```

## Code Conventions

### Python
- Use `from __future__ import annotations` for forward references
- Type hints everywhere — use `| None` over `Optional`
- Dataclasses for domain models, Pydantic for API schemas
- Domain-Driven Design: Entities, ValueObjects, Aggregates, Events
- Service layer with dependency injection
- Async everywhere (async def, async with)
- SQLAlchemy 2.0 async style for PostgreSQL
- Motor for MongoDB
- Tests use pytest with pytest-asyncio

### TypeScript/React
- "use client" directive for interactive components
- Shadcn/ui component patterns (forwardRef, cn utility)
- React Query for server state
- Framer Motion for animations
- Lucide icons
- TailwindCSS with CSS variables for theming
- Next.js App Router (file-based routing)

### Project Structure
- `shared/kazana_shared/` — shared kernel for all services
- `services/{name}/app/` — FastAPI app
- `services/{name}/tests/` — pytest tests
- `src/app/` — Next.js routes
- `src/components/ui/` — shadcn components
- `src/components/shared/` — app-specific components
- `src/hooks/` — React hooks
- `src/lib/` — utilities and helpers
- `src/services/` — API client

## Railway Deployment

This is a monorepo with 4 services. The root `railway.json` configures the gateway (default service). After the first deploy, add 3 more services in the Railway dashboard:

| Service  | Dockerfile Path      | Port |
|----------|----------------------|------|
| gateway  | `Dockerfile.gateway` | 8000 |
| auth     | `Dockerfile.auth`    | 8001 |
| ai       | `Dockerfile.ai`      | 8005 |
| frontend | `frontend/Dockerfile`| 3000 |

All Dockerfiles expect to build from the repo root.

## InfinityFree Deployment

The frontend can be deployed as a static site on InfinityFree. The backend (Python/FastAPI + Postgres/Redis/MongoDB/Neo4j) **cannot** run on InfinityFree — it only supports PHP and MySQL. Keep the backend on Railway.

### Build for InfinityFree

```bash
cd frontend
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL to your Railway backend URL
npm run build
```

Output goes to `frontend/out/`. Also copy `frontend/public/.htaccess` to the output root — it handles SPA client-side routing and security headers.

### Upload to InfinityFree

1. Open InfinityFree File Manager or connect via FTP
2. Upload the entire contents of `frontend/out/` to your `htdocs/` directory
3. Make sure `.htaccess` is at the root of `htdocs/`

## Architecture Rules
1. Business logic never depends on infrastructure
2. AI providers are interchangeable via the `AIProvider` interface
3. Each microservice has its own database schema
4. Services communicate via events, not direct HTTP calls
5. All API responses return structured JSON
6. All state mutations go through domain entities/aggregates
7. Environment configs via pydantic-settings, never hardcoded
8. Every action is audited via audit logs