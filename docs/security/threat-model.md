# Kazana Threat Model

**Version:** 1.0
**Last updated:** 2026-08-05
**Scope:** All Kazana services (gateway, auth, AI, and downstream microservices), frontend, infrastructure.

---

## 1. System Overview

Kazana is a microservice platform: an API gateway fronts internal services, an
auth service issues JWT access/refresh tokens, an AI service exposes expensive
LLM endpoints, and additional microservices (user, learning, payment,
messaging, etc.) are proxied by the gateway. The frontend is a static Next.js
export that talks to the gateway. Postgres, Redis, MongoDB, Neo4j, and RabbitMQ
provide data/message infrastructure.

### Trust boundaries

```
[Client/Browser] --HTTPS--> [Gateway :8000] --HTTP--> [Auth :8001] --> [Postgres/Redis]
                                     |--> [User/Learning/... services]
                                     \--> [AI :8005] --> [LLM providers]
```

| Boundary | Description |
|----------|-------------|
| Client ↔ Gateway | Public edge; browser, cookies, CORS, rate limits |
| Gateway ↔ Services | Internal service mesh; auth via service-to-service |
| Service ↔ Service | East-west traffic; must be authenticated/authorized |
| Service ↔ Data stores | DB credentials, encryption at rest |
| Service ↔ LLM providers | Exfiltration of user PII to third parties |

### Assets

- User PII (email, phone, identity, skills, portfolio, assessments)
- Authentication credentials (password hashes, MFA secrets, refresh tokens)
- Payment data and receipts
- AI prompts, RAG knowledge base, conversation history
- LLM provider API keys
- JWT signing keys (private RSA key in production)

---

## 2. Threat Modeling Method

STRIDE applied per trust boundary. The top risks are prioritized by
likelihood × impact.

---

## 3. Threats, Mitigations, and Status

Legend for status:
- ✅ **Implemented** — verified in code
- ⚠️ **Partially implemented** — needs follow-up
- ❌ **Not yet addressed** — open action item

### 3.1 Spoofing (identity)

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| S1 | JWT forgery / algorithm confusion (HS256 vs RS256) | High | Critical | `TokenService` pins the allowed algorithm list; production enforces RS256; HS256 requires ≥32-char secret; prod validation rejects weak secrets in `config.py` | ✅ |
| S2 | Refresh token replay / reuse | High | High | Rotation with jti; reuse detection invalidates the whole session family on reuse | ✅ |
| S3 | Attacker steals access token (XSS) | High | High | Access token held in memory only (never localStorage); short 30-min expiry; CSP restricts script sources | ✅ |
| S4 | Session fixation | Medium | High | New session family + jti on login; session_id regenerated | ✅ |
| S5 | Account takeover via weak credentials | Medium | High | Argon2id password hashing; password policy + HIBP breach check; account lockout after failed attempts | ✅ |
| S6 | OAuth CSRF / state mixup | Medium | High | PKCE + OAuth state validation; redirect URI allowlist | ✅ |

### 3.2 Tampering

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| T1 | Tamper with request/response on the wire | Low | High | TLS enforced; HSTS header; `force https` in `.htaccess` | ✅ |
| T2 | Client tampering with identity claims (user_id in body) | High | High | IDOR fix: AI service derives `user_id` from JWT `sub`, not request body | ✅ |
| T3 | Header injection / hop-by-hop header spoofing | Medium | Medium | Gateway strips forwarded/auth headers from untrusted input | ✅ |
| T4 | Crafted oversized payloads (DoS) | Medium | Medium | `RequestSizeLimitMiddleware` (2 MB) in gateway, auth, AI | ✅ |

### 3.3 Repudiation

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| R1 | Malicious actor denies performing an action | Medium | Medium | `X-Request-ID` correlation id per request; audit logs (architecture rule #8) | ⚠️ Request IDs implemented; audit-log persistence needs wiring |

### 3.4 Information Disclosure

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| I1 | Password hash extraction | Low | Critical | Argon2id (memory-hard) with per-user salt; `password_needs_rehash` for rotation | ✅ |
| I2 | Error messages leak internals | Medium | Medium | Structured errors; production hides stack traces; fail-fast prod config | ⚠️ Generic 400/401/429 responses verified |
| I3 | User enumeration via API responses | Medium | Medium | `/users/me` IDOR fix: private fields (email, phone, MFA status) only returned for self | ✅ |
| I4 | LLM prompt/inference data leakage to providers | High | High | AI service sends only needed context; **recommendation:** add PII-stripping before outbound LLM calls | ⚠️ Flag for follow-up |
| I5 | Secrets committed to git | High | Critical | `.env.example` only; k8s secrets use placeholders; gitleaks pre-commit + CI; `detect-private-key` hook | ✅ |

### 3.5 Denial of Service

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| D1 | Brute-force login / credential stuffing | High | High | Per-IP rate limiting on auth endpoints + account lockout | ✅ |
| D2 | Expensive AI endpoint abuse | High | High | Per-user + per-IP rate limiting on all `/api/v1/ai` routes | ✅ |
| D3 | Request flooding at edge | High | Medium | Gateway per-route rate limits; Redis-backed limiter in production | ✅ |
| D4 | Resource exhaustion via unbounded bodies | Medium | Medium | Body size limit middleware | ✅ |

### 3.6 Elevation of Privilege

| # | Threat | Likelihood | Impact | Mitigation | Status |
|---|--------|-----------|--------|-----------|--------|
| E1 | Horizontal privilege escalation (IDOR) | High | Critical | Auth `/users/me` scoped to caller; AI routes use JWT sub; conversation history access by authenticated user | ✅ |
| E2 | Vertical privilege escalation (user → admin) | Medium | Critical | RBAC (`RBACService`, `Permission` enum) in shared kernel | ⚠️ RBAC model exists; enforcement on admin routes needs auditing |
| E3 | Container escape / privilege escalation | Low | Critical | Non-root user, read-only rootfs, drop ALL caps, no-new-privileges, seccomp RuntimeDefault | ✅ |
| E4 | Direct DB access from compromised app | Medium | High | Microservice DB isolation; credentials via secrets | ⚠️ Partially; see infra notes |

---

## 4. Attack Trees (Top 3)

### 4.1 Account takeover

```
Goal: Log in as victim
  ├─ Obtain password
  │   ├─ Phishing → (out of scope) 
  │   ├─ Credential stuffing → BLOCKED: rate limit + lockout + HIBP
  │   ├─ DB leak → BLOCKED: Argon2id hashes
  │   └─ Weak password → BLOCKED: password policy
  ├─ Forge JWT → BLOCKED: pinned alg + strong secret / RS256
  ├─ Replay refresh token → BLOCKED: rotation + reuse detection
  ├─ Steal access token via XSS → MITIGATED: in-memory only + CSP
  └─ OAuth flow abuse → BLOCKED: PKCE + state + redirect allowlist
```

### 4.2 AI service abuse / cost spiral

```
Goal: Exhaust AI credits or leak another user's context
  ├─ Fire unlimited requests → BLOCKED: per-user + per-IP rate limit
  ├─ Supply victim user_id → BLOCKED: user_id derived from JWT
  ├─ Exfiltrate RAG knowledge base → MITIGATED: auth required; data volume bounded
  └─ Probe other users' conversation history → BLOCKED: conversation scoped to authenticated user (verify)
```

### 4.3 Lateral movement in infrastructure

```
Goal: Move from one service to full cluster control
  ├─ Escape container → BLOCKED: non-root, read-only, seccomp
  ├─ Reach other services → BLOCKED: NetworkPolicy deny-all + allow-gateway
  ├─ Access k8s API → BLOCKED: private EKS endpoint, RBAC
  └─ Read DB creds → MITIGATED: k8s Secrets (restrict access via RBAC)
```

---

## 5. Open Action Items

| # | Action | Priority | Owner | Status |
|---|--------|----------|-------|--------|
| O1 | Wire audit-log persistence (DB/queue) so repudiation controls are complete | High | Auth/Platform | Done — `AuditLogModel` persisted in auth service |
| O2 | PII-stripping layer before outbound LLM calls | High | AI | Done — `sanitize_pii()` wired into coach/recommend |
| O3 | Audit RBAC enforcement across admin/mentor/employer routes | High | Auth/Platform | Done — roles in JWT + `require_permission` admin routes |
| O4 | Restrict k8s Secret read access via Role/RoleBinding | Medium | Platform | Done — `infra/k8s/base/rbac.yaml` |
| O5 | Add S3 policy to block public access on terraform state bucket (verify against live AWS) | Medium | Platform | Done (policy) — verify live via `aws s3api get-public-access-block` |
| O6 | Run `pip-audit` in CI against the full lockfile and fix found advisories | Medium | Backend | Done — CI exports poetry.lock → `pip-audit -r` |
| O7 | Enable fail2ban / WAF rules in front of the gateway | Medium | Platform | Guidance added (hardening guide §6b) — deploy managed WAF |
| O8 | Add pod-level NetworkPolicy for egress to Postgres/Redis only | Medium | Platform | Done — `infra/k8s/base/networkpolicy.yaml` |

---

## 6. Data Flow Notes

- Access tokens: **memory only** in the SPA; sent as `Authorization: Bearer`.
- Refresh tokens: **HttpOnly, Secure, SameSite=Strict** cookie set by auth service.
- AI service: receives JWT from gateway/browser, extracts `sub` for the user, never trusts a client-supplied `user_id`.
- All cross-service calls go through the gateway; services do not expose public ports in compose.
