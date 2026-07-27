# AGENTS.md — Kazana Project Instructions

## Build & Run Commands

```bash
# Start infrastructure
docker compose up -d postgres redis mongodb neo4j

# Backend (dev mode)
cd backend/services/gateway && uvicorn app.main:app --reload --port 8000
cd backend/services/auth_service && uvicorn app.main:app --reload --port 8001
cd backend/services/ai_service && uvicorn app.main:app --reload --port 8005

# Frontend (dev mode)
cd frontend && npm run dev

# Install dependencies
cd backend && poetry install
cd frontend && npm install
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

## Architecture Rules
1. Business logic never depends on infrastructure
2. AI providers are interchangeable via the `AIProvider` interface
3. Each microservice has its own database schema
4. Services communicate via events, not direct HTTP calls
5. All API responses return structured JSON
6. All state mutations go through domain entities/aggregates
7. Environment configs via pydantic-settings, never hardcoded
8. Every action is audited via audit logs