# Kazana — AI-Powered Career Operating System

> Replace resumes with verified capability. Match skills to work, not keywords.

Kazana is an AI-powered skills marketplace that helps individuals develop verified skills, build portfolios through real work, and connect with employers, freelancers, educators, and SMEs.

Instead of asking "What degree do you have?", the platform answers **"What can you actually do?"**

## The Problem

The current hiring pipeline is broken:
- Candidates apply for jobs with CVs that don't demonstrate capability
- Employers filter by keywords, missing great talent
- Young people can't get jobs without experience, can't get experience without jobs
- SMEs need help but can't justify full-time hires

## The Solution

```
Person → AI assesses skills → AI recommends learning → Real projects
→ Portfolio grows → Employers hire based on evidence
```

## Core Modules

| Module | Description |
|--------|-------------|
| **AI Career Coach** | Conversational advisor with RAG, memory, and reasoning |
| **Skills Assessment** | AI evaluates practical challenges, not multiple choice |
| **Learning Engine** | Generates adaptive learning paths to target roles |
| **Project Marketplace** | Semantic matching of skills to work, not keywords |
| **Portfolio Engine** | Auto-generates professional timeline from all work |
| **AI Skills Passport** | Verifiable digital passport of demonstrated capability |
| **Reputation Engine** | Weighted trust scores from every platform action |
| **Recommendation Engine** | Graph-based + vector search for personalized matches |
| **Knowledge Graph** | Models relationships between skills, roles, and industries |

## Architecture

```
Frontend: Next.js 14 + TypeScript + TailwindCSS + shadcn/ui
Backend:  FastAPI + Python 3.12 + Celery + Redis
Databases: PostgreSQL + MongoDB + Neo4j + Vector DB
AI:       OpenAI / Anthropic / Google / Open-Source (abstraction layer)
Infra:    Docker + Kubernetes + Terraform + GitHub Actions
Monitoring: Prometheus + Grafana + OpenTelemetry + ELK
```

## Quick Start

```bash
# 1. Start infrastructure
docker compose up -d postgres redis mongodb neo4j

# 2. Start backend services
cd backend/services/gateway && uvicorn app.main:app --reload --port 8000
cd backend/services/auth_service && uvicorn app.main:app --reload --port 8001
cd backend/services/ai_service && uvicorn app.main:app --reload --port 8005

# 3. Start frontend
cd frontend && npm install && npm run dev
```

## Project Structure

```
kazana/
├── backend/
│   ├── shared/kazana_shared/   # Shared kernel, domain models, interfaces
│   └── services/               # Microservices (auth, ai, assessment, etc.)
├── frontend/
│   └── src/                    # Next.js app with shadcn/ui components
├── infra/
│   ├── docker/                 # Dockerfiles, compose, configs
│   ├── k8s/                    # Kubernetes manifests
│   └── terraform/              # Infrastructure as Code
├── docs/                       # Architecture, API specs, deployment guides
└── .github/workflows/          # CI/CD pipelines
```

## Microservices

| Service | Port | Description |
|---------|------|-------------|
| Gateway | 8000 | API Gateway, routing, rate limiting |
| Auth | 8001 | Authentication, OAuth, JWT, RBAC |
| User | 8002 | User profiles and management |
| Assessment | 8003 | Skills assessment engine |
| Learning | 8004 | Adaptive learning paths |
| AI | 8005 | Career coach, assessments, recommendations |
| Recommendation | 8006 | Personalized recommendations |
| Notification | 8007 | Email, push, in-app notifications |
| Messaging | 8008 | Real-time messaging |
| Payment | 8009 | Payments, subscriptions, commissions |
| Portfolio | 8010 | Portfolio engine and timeline |
| Analytics | 8011 | Platform and user analytics |
| Recruitment | 8012 | Employer recruitment suite |
| Search | 8013 | Semantic search across all entities |

## Security

- OAuth 2.0 (Google, LinkedIn, GitHub)
- JWT with refresh tokens
- Role-based access control (RBAC)
- Password hashing (bcrypt)
- Rate limiting
- Account lockout after failed attempts
- Audit logging
- HTTPS enforced
- CORS and trusted host middleware

## Testing

```bash
# Backend tests
cd backend && pytest --cov=./

# Frontend tests
cd frontend && npm run test
```

## License

MIT