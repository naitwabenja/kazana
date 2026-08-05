"""Password policy validation and breach detection.

- NIST 800-63B-aligned composition rules
- HIBP k-anonymity breach check (optional, outbound, none-sensitive)
- Deny-list of common/default passwords
"""

from __future__ import annotations

import re
from dataclasses import dataclass

COMMON_PASSWORDS: frozenset[str] = frozenset(
    {
        "password", "password1", "password123", "123456", "12345678",
        "123456789", "qwerty", "qwerty123", "abc123", "letmein",
        "welcome", "admin", "admin123", "root", "toor", "111111",
        "123123", "1234567890", "iloveyou", "monkey", "dragon",
        "shadow", "master", "sunshine", "princess", "football",
        "baseball", "charlie", "donald", "trustno1", "passw0rd",
        "password!", "p@ssw0rd", "kazana", "kazana123",
    }
)

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128


@dataclass
class PasswordPolicyResult:
    valid: bool
    reasons: list[str] = None  # type: ignore[assignment]


def _ensure_list(result: PasswordPolicyResult) -> None:
    if result.reasons is None:
        result.reasons = []


def validate_password_policy(password: str) -> PasswordPolicyResult:
    """Return composition check results. Does not query external services."""
    result = PasswordPolicyResult(valid=True, reasons=[])
    if not isinstance(password, str):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password must be a string")
        return result

    if len(password) < PASSWORD_MIN_LENGTH:
        result.valid = False
        _ensure_list(result)
        result.reasons.append(
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters"
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        result.valid = False
        _ensure_list(result)
        result.reasons.append(
            f"Password must be at most {PASSWORD_MAX_LENGTH} characters"
        )
    if password.lower() in COMMON_PASSWORDS:
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password is too common")
    if not any(c.isupper() for c in password):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password must contain an uppercase letter")
    if not any(c.islower() for c in password):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password must contain a lowercase letter")
    if not any(c.isdigit() for c in password):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password must contain a digit")
    if not any(c in "!@#$%^&*()-_=+[]{};:'\",.<>/?\\|`~" for c in password):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password must contain a special character")
    if re.search(r"(\w)\1{3,}", password):
        result.valid = False
        _ensure_list(result)
        result.reasons.append("Password contains repeated characters")
    return result


async def check_breached_password_hibp(
    password: str, http_client=None, timeout: float = 3.0
) -> bool:
    """Check the password against Have I Been Pwned using k-anonymity.

    Sends only the first 5 chars of SHA-1(password) - the full password never
    leaves this process. Returns True if the password appears in known
    breaches (i.e., should be rejected).
    """
    import hashlib

    if not password:
        return False
    sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]
    url = f"https://api.pwnedpasswords.com/range/{prefix}"

    import httpx

    client = http_client or httpx.AsyncClient(timeout=timeout)
    try:
        if http_client is None:
            await client.aclose()
        resp = await client.get(url)
        if resp.status_code != 200:
            return False
        for line in resp.text.splitlines():
            candidate, _, count = line.partition(":")
            if candidate == suffix:
                try:
                    return int(count) > 0
                except ValueError:
                    return True
        return False
    except Exception:  # noqa: BLE001 - network/parse failure: fail-open is intended
        # Fail-open: breach check is advisory; never block auth on it.
        return False
