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
1. `deny-all-ingress` — default deny (ingress + egress) for all pods.
2. `allow-gateway-to-auth` — gateway ↔ auth:8001.
3. `allow-gateway-to-ai` — gateway ↔ ai:8005.
4. Pod-level egress lockdown (O8):
   - `allow-egress-postgres` — auth/gateway → Postgres:5432 (+ kube-dns).
   - `allow-egress-redis` — auth/gateway → Redis:6379 (+ kube-dns).
   - `allow-egress-ai-llm` — ai-service → Internet on 443 only (LLM providers + kube-dns).

**Operational guidance:**
- Add a NetworkPolicy per new service (default deny already applies).
- If Postgres/Redis are managed services (RDS / ElastiCache) rather than in-cluster
  pods, restrict egress by namespaceSelector / podSelector, or by ipBlock to the
  managed endpoints instead of the `${app}-storage` pods above.
- EKS API endpoint is **private** (`cluster_endpoint_public_access = false`).
  Access via VPN/bastion only.
- Restrict k8s Secret reads via Role/RoleBinding (`infra/k8s/base/rbac.yaml`):
  each service uses a dedicated ServiceAccount bound to a `secret-reader` Role
  limited to `kazana-secrets` (O4). Never grant the `default` SA cluster admin.

### JWT RBAC (O3)
Roles are now resolved from the `user_roles` table and embedded in the signed
access token (`role` claim) at login/refresh, so `require_permission(...)` on
routes actually reflects the caller's real role instead of a hardcoded
`student`. Admin-only endpoints:
- `GET /api/v1/users/` — list all users (`admin:manage_users`).
- `PATCH /api/v1/users/{id}/roles` — assign roles (promote/revoke admin).

**Promote a user to admin (first-time):**
```bash
# via API with an admin token:
curl -X PATCH https://api.kazana.app/api/v1/users/$USER_ID/roles \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '["admin"]'
# Bootstrap: insert directly into the DB once (idempotent seed).
```

---

## 6b. Edge Protection (O7) — WAF & IP Reputation

The gateway is the single entry point. Recommended edge defenses in front of it:
- **Managed WAF / AWS WAF + Shield**: attach a rate-based rule to the ingress
  (e.g. ALB) to block IPs with >2,000 requests in 5 minutes, and geo-block
  non-target regions. Applies to an ALB-backed EKS ingress.
- **Cloudflare / CDN WAF**: managed ruleset + CHALLENGE/JS-challenge for
  `/api/v1/auth/login` and `/api/v1/auth/register` before requests reach origin.
- **fail2ban (self-managed VM only):** ban after N failed auth attempts. On k8s,
  prefer the WAF rules above; fail2ban is not supported on managed node groups.

Apply login/register WAF rules in front of the gateway so brute-force traffic is
rejected at the edge before it consumes API rate-limit budget.

---

## 7. CI/CD Security Gates

`.github/workflows/ci.yml` runs on every push/PR to main:
- **gitleaks** — secret scanning (fails the build on leaked secrets)
- **bandit** — Python security lint
- **pip-audit** — dependency vulnerability audit against the resolved lockfile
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

## 10. Completed & Remaining Work

**Completed against the threat model:**
- O1 Audit logging — persisted per security event (`auth.py::_write_audit`,
  `AuditLogModel` in DB).
- O2 PII stripping — `sanitize_pii()` applied before outbound LLM calls.
- O3 RBAC enforcement — roles in JWT + `require_permission` on admin routes.
- O4 k8s Secret read RBAC — dedicated ServiceAccounts + `secret-reader` Role.
- O5 S3 deny-anonymous bucket policy on the Terraform state bucket.
- O6 CI `pip-audit` against the exported lockfile.
- O7 Edge WAF/IP-reputation guidance (§6b).
- O8 Pod-level egress NetworkPolicies.

> Note: O5's live-AWS verification must still be run against the live account
> (`aws s3api get-public-access-block --bucket kazana-terraform-state`).

**Remaining (prioritized):**

| Priority | Item | Reference |
|----------|------|-----------|
| Medium | SAST for JS (eslint-plugin-security), SBOM, Trivy in CI | ASVS checklist |
| Medium | File-upload scanning (portfolio/assessment) | ASVS 12.4.1 |
| Low | Audit-log query/retention API for O1 | Threat model O1 |
