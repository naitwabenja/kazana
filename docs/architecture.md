# Kazana Architecture

## Overview

Kazana is an AI-powered skills marketplace and Career Operating System that replaces resumes with verified capability. The platform continuously evaluates users through projects, AI assessments, learning progress, reputation, and work history.

## Architecture Philosophy

- **Domain-Driven Design**: Each microservice owns a bounded context
- **Event-Driven**: Services communicate asynchronously through events
- **CQRS**: Read and write models are separated where beneficial
- **Clean Architecture**: Business logic is independent of frameworks and infrastructure
- **AI-Native**: AI is not a feature but the core coordination layer

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Clients                              │
│  Web App (Next.js)  │  Mobile  │  API Clients  │  Partners   │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS/WSS
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway (FastAPI)                     │
│          Rate Limiting │ Auth │ Routing │ Caching            │
└──┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬───┬────┘
   │   │   │   │   │   │   │   │   │   │   │   │   │   │
   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼   ▼
┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐ ┌───┐
│A  │ │U  │ │As │ │L  │ │A  │ │R  │ │N  │ │M  │ │P  │ │P  │ │An │ │R  │ │S  │
│u  │ │s  │ │s  │ │e  │ │I  │ │ec │ │o  │ │es │ │a  │ │or │ │al │ │ec │ │ea │
│t  │ │e  │ │es │ │ar │ │   │ │o  │ │ti  │ │sa  │ │ym  │ │t  │ │yt │ │ru │ │rc │
│h  │ │r  │ │s  │ │ni │ │Se │ │mm │ │fi  │ │gi  │ │en  │ │fo  │ │ic │ │it  │ │h  │
│   │ │   │ │m  │ │ng │ │rv │ │en │ │ca  │ │ng  │ │t   │ │li  │ │s  │ │me │ │   │
│   │ │   │ │en │ │   │ │ic │ │da │ │ti  │ │    │ │    │ │o   │ │   │ │nt │ │   │
│   │ │   │ │ts │ │   │ │e  │ │ti │ │on  │ │    │ │    │ │    │ │   │ │   │ │   │
│   │ │   │ │   │ │   │ │   │ │on │ │    │ │    │ │    │ │    │ │   │ │   │ │   │
│   │ │   │ │   │ │   │ │   │ │   │ │    │ │    │ │    │ │    │ │   │ │   │ │   │
│S  │ │S  │ │S  │ │S  │ │S  │ │S  │ │S   │ │S   │ │S   │ │S   │ │S  │ │S  │ │S  │
│v  │ │v  │ │v  │ │v  │ │v  │ │v  │ │v   │ │v   │ │v   │ │v   │ │v  │ │v  │ │v  │
│c  │ │c  │ │c  │ │c  │ │c  │ │c  │ │c   │ │c   │ │c   │ │c   │ │c  │ │c  │ │c  │
└───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘ └───┘
  1    2    3    4    5    6    7    8    9    10   11   12   13

  1: Auth Service       8: Messaging Service
  2: User Service       9: Payment Service
  3: Assessment Service 10: Portfolio Service
  4: Learning Service   11: Analytics Service
  5: AI Service         12: Recruitment Service
  6: Recommendation     13: Search Service
  7: Notification
```

## Data Layer

```
┌─────────────────────────────────────────────────┐
│                   PostgreSQL                      │
│  Auth DB  │  User DB  │  Project DB  │  Payment  │
│  (auth_service) (user_service) (marketplace) (payments) │
└─────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────┐
│                   MongoDB                         │
│  Assessments  │  Portfolio  │  Content  │  Chat   │
└─────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────┐
│                    Neo4j                          │
│        Skills Graph  │  Knowledge Graph          │
└─────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────┐
│               Vector Database                     │
│  Embeddings  │  Semantic Search  │  RAG          │
└─────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────┐
│                    Redis                          │
│  Cache  │  Session  │  Queue  │  Rate Limit      │
└─────────────────────────────────────────────────┘
```

## AI Architecture

```
┌──────────────────────────────────────────────────────┐
│                   AI Abstraction Layer                │
│  OpenAI  │  Anthropic  │  Google  │  Open-Source      │
│  (GPT-4)   (Claude 3)   (Gemini)   (Llama/Mistral)    │
└──────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│   RAG Pipeline │   │   Agents      │   │   Memory      │
│  Embeddings →  │   │  Tool Calling │   │  Conversation │
│  Vector Search│   │  Chain Steps  │   │  User History │
│  Context       │   │  Self-Reflect │   │  Preferences  │
└───────────────┘   └───────────────┘   └───────────────┘
```

## Key Architectural Decisions

### 1. Microservices vs Monolith
**Decision**: Microservices
**Rationale**: The domain has multiple bounded contexts (auth, assessments, AI, payments) with different scaling needs. The AI service needs GPU resources. Other services are CPU-bound.
**Tradeoff**: Increased operational complexity. Mitigated by Kubernetes and shared libraries.

### 2. FastAPI over Django
**Decision**: FastAPI
**Rationale**: Async by default, excellent for IO-bound AI operations, native OpenAPI support, Pydantic integration.
**Tradeoff**: Less built-in functionality than Django. Mitigated by clean architecture patterns.

### 3. PostgreSQL + MongoDB + Neo4j
**Decision**: Polyglot persistence
**Rationale**:
- PostgreSQL: Relational data (users, projects, payments) with ACID compliance
- MongoDB: Document storage (assessments, portfolio entries, unstructured content)
- Neo4j: Graph relationships (skills graph, recommendations)
**Tradeoff**: Multiple databases increase operational overhead. Mitigated by Docker Compose for dev and managed services for production.

### 4. AI Provider Abstraction
**Decision**: Strategy pattern for AI providers
**Rationale**: Allows switching between GPT, Claude, Gemini without changing business logic. Enables cost optimization and fallback.
**Tradeoff**: Need to implement each provider interface. Mitigated by clean interface design.

### 5. Event-Driven Communication
**Decision**: Async event bus with Message Broker interface
**Rationale**: Microservices must communicate without synchronous coupling. Events enable eventual consistency and audit trails.
**Tradeoff**: Debugging async flows is harder. Mitigated by structured logging and tracing.

## Security Architecture

```
┌─────────────────┐
│     Client      │
└────────┬────────┘
         │ HTTPS (TLS 1.3)
         ▼
┌─────────────────┐
│   Cloudflare    │  DDoS Protection, WAF, SSL Termination
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  API Gateway    │  Rate Limiting (100 req/min), JWT Validation
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Auth Service   │  OAuth 2.0, JWT, RBAC, Session Management
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Microservice    │  Service-to-Service Auth (mTLS)
└─────────────────┘
```

## Scaling Strategy

- **Horizontal scaling**: Stateless services scale horizontally via K8s HPA
- **Database scaling**: Read replicas for PostgreSQL, sharding for MongoDB
- **AI scaling**: GPU node pools for inference, model caching
- **Caching**: Multi-layer cache (Redis → CDN → Browser)
- **Queue-based load leveling**: Celery/RabbitMQ for async tasks

## Monitoring

- **Metrics**: Prometheus + Grafana dashboards
- **Logging**: JSON structured logs → ELK Stack
- **Tracing**: OpenTelemetry distributed tracing
- **Alerting**: Grafana alerts for SLO violations
- **APM**: Sentry for error tracking

## Deployment

```
Development: Docker Compose (local)
Staging: Kubernetes (single cluster, namespace isolation)
Production: Kubernetes (multi-AZ, HPA, PDB)
```

## Cost Optimization

- Spot instances for non-critical workloads
- AI model tiering (cheaper model for simple tasks)
- Connection pooling for databases
- CDN for static assets
- Auto-scaling based on demand