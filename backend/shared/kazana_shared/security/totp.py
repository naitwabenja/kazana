"""TOTP (RFC 6238) MFA utilities using pyotp-compatible primitives.

Implemented with standard library HMAC + base32 to avoid an extra
dependency while remaining interoperable with Google Authenticator /
Authy (standard base32 secret + SHA1 TOTP).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret(byte_length: int = 20) -> str:
    """Generate a base32 secret for TOTP (160 bits = 32 base32 chars)."""
    return base64.b32encode(secrets.token_bytes(byte_length)).decode("ascii")


def _hotp(secret: str, counter: int, digits: int = 6) -> str:
    key = base64.b32decode(secret.upper())
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = (
        (digest[offset] & 0x7F) << 24
        | (digest[offset + 1] & 0xFF) << 16
        | (digest[offset + 2] & 0xFF) << 8
        | (digest[offset + 3] & 0xFF)
    )
    return str(binary % (10**digits)).zfill(digits)


def totp_at(secret: str, for_time: float | None = None, digits: int = 6) -> str:
    """Generate a TOTP code for the given time (default: now)."""
    t = for_time if for_time is not None else time.time()
    counter = int(t // 30)
    return _hotp(secret, counter, digits)


def verify_totp(
    secret: str,
    code: str,
    window: int = 1,
    digits: int = 6,
) -> bool:
    """Verify a TOTP code allowing a time-drift window on either side."""
    if not code or len(code) != digits or not code.isdigit():
        return False
    counter = int(time.time() // 30)
    for offset in range(-window, window + 1):
        if hmac.compare_digest(_hotp(secret, counter + offset, digits), code):
            return True
    return False


def otpauth_uri(secret: str, account_name: str, issuer: str = "Kazana") -> str:
    """Build an otpauth:// URI for QR-code provisioning."""
    label = quote(f"{issuer}:{account_name}")
    params = (
        f"secret={secret}&issuer={quote(issuer)}"
        f"&algorithm=SHA1&digits=6&period=30"
    )
    return f"otpauth://totp/{label}?{params}"
