# Kazana Security Hardening Guide

**Version:** 1.0
**Last updated:** 2026-08-05
**Audience:** Developers and platform engineers operating Kazana.

This guide explains the security posture already implemented and the operational
steps to keep it that way. Cross-reference:
- [Threat model](./threat-model.md)
- [ASVS / OWASP mapping](./asvs-owasp-mapping.md)

---

## 1. Non-Negotiable Production Configuration

Before any production deploy, set these or the app **fails fast** at startup
(`validate_production()` in each service's `config.py`):

| Variable | Value | Why |
|----------|-------|-----|
| `ENVIRONMENT` | `production` | Enables fail-fast validation |
| `JWT_ALGORITHM` | `RS256` | Asymmetric keys, no shared secret to leak |
| `JWT_PRIVATE_KEY_PATH` / `JWT_PUBLIC_KEY_PATH` | path to key pair | RS256 signing/verification |
| `JWT_SECRET_KEY` | ≥ 32 random chars (HS256 only) | Rejected below 32 in prod |
| `ALLOWED_HOSTS` | explicit domain list, never `*` | TrustedHost rejection |
| `ALLOWED_ORIGINS` | explicit origins, never `localhost` in prod | CORS lockdown |
| `USE_REDIS_RATE_LIMIT` | `true` | Distributed rate limiting |
| `REDIS_URL` | with password, over TLS | Credentialed store |
| `DATABASE_URL` | least-privilege DB user | Microservice DB isolation |

Example `.env.production` skeleton (NEVER commit real values):

```bash
ENVIRONMENT=production
LOG_LEVEL=INFO
JWT_ALGORITHM=RS256
JWT_PRIVATE_KEY_PATH=/run/secrets/jwt_private.pem
JWT_PUBLIC_KEY_PATH=/run/secrets/jwt_public.pem
USE_REDIS_RATE_LIMIT=true
REDIS_URL=rediss://user:password@redis.internal:6379/0
ALLOWED_HOSTS=["api.kazana.app","kazana.app"]
ALLOWED_ORIGINS=["https://kazana.app"]
```

---

## 2. Secrets Management

1. **Never commit secrets.** `.env*` are gitignored; only `.env.example` templates are committed.
2. Generate secrets with a strong source:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
3. In Kubernetes use `kubectl create secret`, never the checked-in manifest:
   ```bash
   kubectl -n kazana create secret generic kazana-secrets \
     --from-literal=JWT_PRIVATE_KEY="$(cat ./keys/jwt_private.pem)" \
     --from-literal=JWT_PUBLIC_KEY="$(cat ./keys/jwt_public.pem)" \
     --from-literal=DATABASE_URL='postgresql+asyncpg://app:...@postgres:5432/kazana_auth' \
     --from-literal=REDIS_URL='rediss://...'
   ```
   The in-repo `infra/k8s/base/configmap.yaml` Secret uses `__REPLACE_WITH_*__`
   placeholders deliberately — apply it via the command above, not from the file.
4. Add egress restriction so Secrets cannot be read by unrelated pods (see NetworkPolicies).

---

## 3. Token & Session Handling

- **Access token (JWT):** memory-only in the browser (`frontend/src/services/api.ts`).
  Never store in `localStorage`/`sessionStorage`. Short expiry (30 min).
- **Refresh token:** `HttpOnly; Secure; SameSite=Strict` cookie set by the auth
  service. Rotated on each refresh; reuse detection revokes the whole family.
- **Signing:** RS256 in production. Keep the private key in a KMS/Vault-backed
  secret store; rotate regularly.
- **MFA:** RFC 6238 TOTP optional per account (`totp.py` in shared kernel).

Frontend rules:
```text
- Access token: in-memory only
- No secrets in localStorage/sessionStorage
- CSP in frontend/public/.htaccess restricts script/img/connect sources
- HSTS + force-HTTPS redirect enabled
```

---

## 4. Rate Limiting & Abuse

Backed by the shared `kazana_shared.security.ratelimit.RateLimiter`
(in-memory in dev, Redis in prod).

| Endpoint | Limit (default) | Window |
|----------|-----------------|--------|
| `/api/v1/auth/login` | 10/attempts | 60 s |
| `/api/v1/auth/register` | 10 | 60 s |
| `/api/v1/ai/*` (all AI routes) | 50 per user+IP | 60 s |
| Gateway proxy (per route) | configured via env | — |

Operational notes:
- `USE_REDIS_RATE_LIMIT=true` in prod so limits survive multi-replica restarts.
- When behind a proxy, ensure `X-Forwarded-For` is trusted/stripped correctly so
  rate limiting keys on the real client IP (gateway strips untrusted forwarded headers).
- Monitor `429` rates via Prometheus `/metrics`.

---

## 5. Hardened Containers

All service images:
- Run as **non-root** `kazana` user (UID 10001 in k8s).
- `readOnlyRootFilesystem: true` (compose `read_only: true`).
- Drop **ALL** Linux capabilities.
- `allowPrivilegeEscalation: false` + `no-new-privileges`.
- `seccompProfile: RuntimeDefault`.
- Healthchecks on `/health`.
- Multi-stage builds: builder image never ships.

Compose (development) additionally keeps Postgres/Redis **off the host network**
— no port publishing — so they are unreachable from outside the Docker network.

---

## 6. Network Security (Kubernetes)

`infra/k8s/base/networkpolicy.yaml` implements Zero Trust:
1. `deny-all-ingress` — default deny for all pods.
2. `allow-gateway-to-auth` — gateway ↔ auth:8001.
3. `allow-gateway-to-ai` — gateway ↔ ai:8005.

**Operational guidance:**
- Add a NetworkPolicy per new service (default deny already applies).
- Restrict egress: only allow outbound to Postgres/Redis and the LLM provider
  CIDRs (threat model O8).
- EKS API endpoint is **private** (`cluster_endpoint_public_access = false`).
  Access via VPN/bastion only.

---

## 7. CI/CD Security Gates

`.github/workflows/ci.yml` runs on every push/PR to main:
- **gitleaks** — secret scanning (fails the build on leaked secrets)
- **bandit** — Python security lint
- **pip-audit** — dependency vulnerability audit
- **ruff + mypy** — static analysis and typing
- **pytest** — backend test suite
- **npm lint/test/build** — frontend gates

Local equivalent via pre-commit (`.pre-commit-config.yaml`):
```bash
pre-commit install
pre-commit run --all-files
```

If a scan finds a real issue: **fix it in the same PR**; do not merge around gates.

---

## 8. Deployment Runbook

### Railway
1. After first deploy, add the 4 services (see `railway.json` / AGENTS.md table).
2. Set production env vars from §1 via the Railway dashboard (never in the repo).
3. Mount the RS256 key pair as a secret volume.
4. Set `USE_REDIS_RATE_LIMIT=true` and provision Redis.

### Docker Compose (dev)
```bash
cp .env.example .env   # then fill strong values
docker compose up -d
```
- Gateways are reachable at `localhost:8000` / `:8001` / `:8005`.
- DB/Redis are **not** published to the host.

### Terraform
- S3 backend with **encryption + versioning + public access block** and
  **DynamoDB locking** (see `infra/terraform/main.tf`).
- EKS API private.

---

## 9. Incident Response Notes

| Event | Detection | Immediate action |
|-------|-----------|------------------|
| Suspicious login volume | Rate-limit 429 spikes, lockout logs | Rotate DB/JWT keys if breach suspected; review auth logs |
| Refresh token reuse detected | `reuse_detected` log | Assume session compromise; revoke family; force re-login |
| LLM abuse | AI route 429 spikes, cost alerts | Tighten limits; add spend cap per user |
| Secret leaked in repo | gitleaks CI failure | Rotate the secret immediately; `git filter-repo` history rewrite |
| Container compromise | Falco/syscall monitoring | Isolate pod (NetworkPolicy already limits blast radius); inspect egress logs |

---

## 10. Remaining Work (prioritized)

| Priority | Item | Reference |
|----------|------|-----------|
| High | Persist audit logs (DB/queue) | Threat model O1 |
| High | PII-stripping before outbound LLM calls | O2 |
| High | Audit RBAC on admin/mentor/employer routes | O3 |
| Medium | Restrict k8s Secret read RBAC | O4 |
| Medium | SAST for JS (eslint-plugin-security), SBOM, Trivy in CI | ASVS checklist |
| Medium | File-upload scanning (portfolio/assessment) | ASVS 12.4.1 |
