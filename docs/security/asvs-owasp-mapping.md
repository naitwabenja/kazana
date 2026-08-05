# Kazana Security Verification — OWASP ASVS & Top 10 Mapping

**Version:** 1.0
**Last updated:** 2026-08-05

This document maps security controls implemented across Kazana to the
[OWASP Application Security Verification Standard (ASVS) 4.0](https://owasp.org/www-project-application-security-verification-standard/)
and the [OWASP Top 10](https://owasp.org/www-project-top-ten/).

Legend:
- ✅ **Implemented & tested**
- ⚠️ **Partially implemented** — follow-up needed
- ❌ **Not yet implemented**

---

## 1. OWASP Top 10 (2021) Coverage

| # | Category | Kazana control | Status |
|---|----------|----------------|--------|
| A01 | Broken Access Control | IDOR fixes (auth `/users/me`, AI routes use JWT `sub`); RBAC model; row/object-level checks | ✅ |
| A02 | Cryptographic Failures | Argon2id passwords; ≥32-char HS256 secret / RS256 in prod; TLS; AES at rest on terraform S3; jti/info in JWTs; secure refresh cookies | ✅ |
| A03 | Injection | SQLAlchemy ORM with bound params (no raw SQL in touched code); structured JSON APIs; no `eval`/shell use in service layers | ⚠️ Add SQL injection scan in CI (bandit flags) |
| A04 | Insecure Design | Threat model in place; STRIDE analysis; per-user rate limits on expensive AI endpoints; fail-fast prod config | ✅ |
| A05 | Security Misconfiguration | Hardened Dockerfiles (non-root, read-only, cap drop); private EKS endpoint; CORS/TrustedHost allowlists; prod validation reject wildcards/weak secrets; `ALLOWED_HOSTS`/origins restricted | ✅ |
| A06 | Vulnerable & Outdated Components | `pip-audit` (pre-commit + CI), `npm audit`-style checks; dependency pinning in `pyproject.toml` | ✅ |
| A07 | Identification & Authentication Failures | Argon2id; account lockout; MFA (RFC 6238 TOTP); email verification; password reset; OAuth PKCE + state; JWT subject verification; refresh rotation + reuse detection | ✅ |
| A08 | Software & Data Integrity | SBOM-friendly locked deps (Poetry lockfile); signed/verified dependencies via registry; integrity checks on secrets | ⚠️ Add SBOM generation to CI |
| A09 | Security Logging & Monitoring Failures | `X-Request-ID` correlation; structured JSON logging; audit-log architecture rule; `/metrics` (Prometheus) for rate-limit/anomaly observability | ⚠️ O1: persist audit logs at scale |
| A10 | Server-Side Request Forgery (SSRF) | Gateway only proxies to a fixed allowlist of internal service hostnames; no arbitrary URL fetch from user input; AI provider interface isolates outbound calls | ✅ |

---

## 2. OWASP ASVS 4.0 Mapping (Level 1 = essential)

### V2 — Authentication

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 2.1.1 | Verifies password ≥ 8 chars with no more-concentrating restrictions blocking strong passwords | ✅ `password_policy.py` |
| 2.1.7 | Password hashing with a memory-hard algorithm, per-user salt | ✅ Argon2id |
| 2.2.1 | Anti-automation / rate limiting on authentication endpoints | ✅ Redis + in-memory limiter |
| 2.2.3 | Account lockout throttles brute force | ✅ lockout counter |
| 2.5.1 | MFA available for all accounts (opt-in) | ✅ TOTP |
| 2.5.3 | MFA secret not retrievable post-enrollment; stored properly | ✅ (verify in `totp.py`) |
| 2.7.1 | Secrets not stored in code/config | ✅ `.env` / k8s Secrets placeholders |

### V3 — Session Management

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 3.1.1 | Framework-provided session manager | ✅ refresh token via cookie |
| 3.1.3 | Secure cookie attributes (Secure, HttpOnly, SameSite) | ✅ refresh cookie |
| 3.2.1 | Session tokens random (≥64-bit) with jti | ✅ jti claim |
| 3.4.1 | Logout invalidates server-side session | ✅ session family invalidation |
| 3.5.1 | Session fixed after login (regenerate id) | ✅ new family + jti on login |

### V4 — Access Control

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 4.1.3 | Deny by default | ✅ RBAC + deny-all NetworkPolicy |
| 4.1.4 | Object-level authorization (IDOR) | ✅ `/users/me`, AI `sub`-based |
| 4.2.1 | Function-level authorization | ⚠️ O3: audit admin/mentor/employer routes |

### V6 — Stored Cryptography

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 6.2.1 | Integrity algorithms / key management | ✅ RS256 in prod, rotated keys in key store |
| 6.3.1 | Secrets stored with keys in a key management system | ⚠️ Move JWT signing keys to KMS/vault |

### V7 — Error & Logging

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 7.1.1 | Consistent/disclosing error messages | ✅ generic 400/401/429 |
| 7.2.x | Log security events (auth, access control, failures) | ⚠️ O1: persist audit logs |
| 7.4.1 | Success/failure events distinguished | ✅ structured logger |

### V8 — Data Protection

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 8.1.1 | Sensitive data not in client-side storage | ✅ access token in memory |
| 8.3.1 | Sensitive data encrypted at rest | ✅ S3 SSE, DB at-rest (verify) |
| 8.3.x | Encrypt all PII-specific data | ⚠️ verify column-level encryption |

### V9 — Communications

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 9.1.1 | TLS enforced | ✅ HSTS + force https in `.htaccess` |
| 9.2.1 | Server-side certificate validation for outbound calls | ✅ provider SDKs; verify |

### V11 — Business Logic

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 11.1.1 | Business logic via trusted entities only (no client data for identity) | ✅ AI derives user identity from JWT |

### V14 — Configuration

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 14.1.1 | Separate environments with least privilege | ✅ fail-fast prod validation |
| 14.2.x | Container hardening (read-only, non-root, cap drop) | ✅ |

### V12 — Files & Resources

| ASVS Ref | Requirement | Status |
|----------|-------------|--------|
| 12.3.1 | File size limits (DoS) | ✅ `RequestSizeLimitMiddleware` (2 MB) |
| 12.4.1 | File uploads scanned | ⚠️ Not yet — flag for portfolio/assessment uploads |

---

## 3. Security Testing Checklist

```text
[ ] Secret scan (gitleaks) on every commit        ✅ pre-commit + CI
[ ] Dependency audit (pip-audit)                  ✅ pre-commit + CI
[ ] Python security lint (bandit)                 ✅ CI
[ ] Static analysis (ruff, mypy)                  ✅ CI
[ ] Unit/integration tests in CI                  ✅ CI
[ ] SAST on JS/TS (eslint security plugin)        ⚠️ add eslint-plugin-security
[ ] SBOM generation per release                  ❌ add to CI
[ ] Container image scan (Trivy/Snyk)            ❌ add to CI
[ ] Manual pentest of auth flows                  ⚠️ recommend
```

---

## 4. Recommended Next Steps (trace back to threat model O1–O8)

1. Factor this checklist into CI (SAST on JS, SBOM, Trivy) — covers O-unlabeled gaps.
2. Wire persistent audit logging (O1).
3. PII-stripping before LLM calls (O2).
4. Audit RBAC on privileged routes (O3).